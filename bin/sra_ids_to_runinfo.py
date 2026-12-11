#!/usr/bin/env python


import argparse
import csv
import gzip
import http.client
import io
import logging
import os
import re
import sys
import tempfile
import zlib
from functools import partial
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlencode, urlparse
from urllib.request import urlopen
import json
import time

logger = logging.getLogger()


# Example ids supported by this script
SRA_IDS = (
    "PRJNA63463",
    "SAMN00765663",
    "SRA023522",
    "SRP003255",
    "SRR390278",
    "SRS282569",
    "SRX111814",
)
ENA_IDS = (
    "PRJEB7743",
    "SAMEA3121481",
    "ERA2421642",
    "ERP120836",
    "ERR674736",
    "ERS4399631",
    "ERX629702",
)
DDBJ_IDS = (
    "PRJDB4176",
    "SAMD00114846",
    "DRA008156",
    "DRP004793",
    "DRR171822",
    "DRS090921",
    "DRX162434",
)
GEO_IDS = ("GSE18729", "GSM465244")
ID_REGEX = re.compile(r"^([A-Z]+)([0-9]+)$")
PREFIX_LIST = sorted({ID_REGEX.match(id).group(1) for id in SRA_IDS + ENA_IDS + DDBJ_IDS + GEO_IDS})


# List of metadata fields fetched from the ENA API - can be overriden by options
# `-ef` or `--ena_metadata_fields`.
# Full list of accepted fields can be obtained here:
# https://www.ebi.ac.uk/ena/portal/api/returnFields?dataPortal=ena&format=tsv&result=read_run
ENA_METADATA_FIELDS = (
    "run_accession",
    "experiment_accession",
    "sample_accession",
    "secondary_sample_accession",
    "study_accession",
    "secondary_study_accession",
    "submission_accession",
    "run_alias",
    "experiment_alias",
    "sample_alias",
    "study_alias",
    "library_layout",
    "library_selection",
    "library_source",
    "library_strategy",
    "library_name",
    "instrument_model",
    "instrument_platform",
    "base_count",
    "read_count",
    "tax_id",
    "scientific_name",
    "sample_title",
    "experiment_title",
    "study_title",
    "sample_description",
    "fastq_md5",
    "fastq_bytes",
    "fastq_ftp",
    "fastq_galaxy",
    "fastq_aspera",
)

MAX_ATTEMPTS = 4
NO_RUNS_ATTEMPTS = 2
SLEEP_SECONDS = 5
MAX_RETRY_SECONDS = 300
TIMEOUT = 60
RUN_REGEX = re.compile(r"^[SED]RR\d+$")
NO_RUNS_HINT = (
    "ENA may not have them yet (not mirrored from SRA) or they may be suppressed, withdrawn or controlled access; "
    "give the input as the accessions ENA lists"
)


class FetchError(Exception):
    """A request that failed for good; main() reports it and exits 1. reason is the failure without the retry count."""

    def __init__(self, message, reason=None):
        super().__init__(message)
        self.reason = message if reason is None else reason


class BadReply(Exception):
    """A reply with a damaged body; fetch_url requests it again, up to limit replies of this kind in all."""

    def __init__(self, message, limit=None):
        super().__init__(message)
        self.limit = limit


class Response:
    """
    Define an HTTP response class.

    This class should not have to be instantiated directly.

    Attributes:
        status (int): The numeric HTTP status code of the response.
        reason (str): The response's reason phrase.
        body (bytes): The response's decompressed body content as bytes.

    Methods:
        text: The response's body as a decoded string.

    """

    def __init__(self, *, response, **kwargs):
        """
        Initialize an HTTP response object.

        Args:
            response (http.client.HTTPResponse): A standard library response object
                that is wrapped by this class.
            **kwargs: Passed to parent classes.

        """
        super().__init__(**kwargs)
        self._response = response
        # Immediately read the body while the response context is still available.
        self._raw = self._response.read()
        self._content = None

    def _decompress(self):
        """Decompress the response body if necessary."""
        method = self._response.getheader("Content-Encoding", "")
        if not method:
            self._content = self._raw
            return
        if method == "gzip":
            self._content = gzip.decompress(self._raw)
        elif method == "deflate":
            self._content = zlib.decompress(self._raw)
        else:
            raise ValueError(f"Unsupported compression: {method}")

    @property
    def status(self):
        """Get the response's HTTP status code."""
        return self._response.status

    @property
    def reason(self):
        """Get the response's reason phrase."""
        return self._response.reason

    @property
    def body(self):
        """Get the response's decompressed body content as bytes."""
        if self._content is None:
            self._decompress()
        return self._content

    def text(self, encoding=None):
        """Return the response's body as a decoded string."""
        if encoding is None:
            encoding = self._response.headers.get_content_charset("utf-8")
        return self.body.decode(encoding)


class DatabaseIdentifierChecker:
    """Define a service class for validating database identifiers."""

    _VALID_PREFIXES = frozenset(PREFIX_LIST)

    @classmethod
    def is_valid(cls, identifier):
        """
        Check the validity of the given database identifier.

        Args:
            identifier (str): A short identifier presumably belonging to one of the
                supported databases.

        Returns:
            bool: Whether or not the identifier is valid.

        """
        match = ID_REGEX.match(identifier)
        if match is None:
            return False
        return match.group(1) in cls._VALID_PREFIXES


class DatabaseResolver:
    """Define a service class for resolving various identifiers to experiments."""

    _GEO_GSM_PREFIXES = {"GSM"}
    _GEO_GSE_PREFIXES = {"GDS", "GSE"}
    _SRA_PREFIXES = {
        "DRA",
        "DRP",
        "DRS",
        "DRX",
        "PRJDB",
        "SAMD",
    }
    _ENA_PREFIXES = {"ERR", "SRR", "SAMN", "DRR"}

    @classmethod
    def expand_identifier(cls, identifier):
        """
        Expand the given identifier to potentially multiple experiment identifiers.

        Args:
            identifier (str): A short identifier presumably belonging to one of the
                supported databases.

        Returns:
            list: A list of one or more SRA/ENA experiment identifiers.

        """
        prefix = ID_REGEX.match(identifier).group(1)
        if prefix in cls._GEO_GSM_PREFIXES:
            return cls._gsm_to_srx(identifier)
        elif prefix in cls._GEO_GSE_PREFIXES:
            return cls._gse_to_srx(identifier)
        elif prefix in cls._SRA_PREFIXES:
            return cls._id_to_srx(identifier)
        elif prefix in cls._ENA_PREFIXES:
            return cls._id_to_erx(identifier)
        else:
            return [identifier]

    @classmethod
    def _content_check(cls, response, identifier):
        """Check that the response has content or terminate."""
        if response.status == 204:
            logger.error(f"There is no content for id {identifier}. Maybe you lack the right " f"permissions?")
            sys.exit(1)

    @classmethod
    def _id_to_srx(cls, identifier):
        """Resolve the identifier to SRA experiments."""
        params = {"id": identifier, "db": "sra", "rettype": "runinfo", "retmode": "text"}
        response = fetch_url(f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?{urlencode(params)}")
        cls._content_check(response, identifier)
        return [row["Experiment"] for row in open_table(response, delimiter=",")]

    @classmethod
    def _gsm_to_srx(cls, identifier):
        """Resolve the GEO identifier to SRA experiments."""
        ids = []
        params = {"term": identifier, "db": "sra", "retmode": "json"}
        response = fetch_url(f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?{urlencode(params)}")
        cls._content_check(response, identifier)
        r_json = json.loads(response.text())
        gsm_ids = r_json["esearchresult"]["idlist"]
        for gsm_id in gsm_ids:
            ids += cls._id_to_srx(gsm_id)
        return ids

    @classmethod
    def _gds_to_gsm(cls, identifier):
        """Resolve the GEO UIDs to GSM IDs to then resolve to SRA IDs."""
        ids = []
        params = {"id": identifier, "db": "gds", "retmode": "json", "retmax": 10}
        response = fetch_url(f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?{urlencode(params)}")
        cls._content_check(response, identifier)
        r_json = json.loads(response.text())

        for each in r_json["result"][identifier]["samples"][0:]:
            ids += cls._gsm_to_srx(each["accession"])
        return ids

    @classmethod
    def _gse_to_srx(cls, identifier):
        """Resolve the GSE identifier to GEO UIDs."""
        ids = []
        params = {"term": identifier, "db": "gds", "retmode": "json"}
        response = fetch_url(f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?{urlencode(params)}")
        cls._content_check(response, identifier)
        r_json = json.loads(response.text())
        gds_uids = r_json["esearchresult"]["idlist"]
        for gds_uid in gds_uids:
            ids += cls._gds_to_gsm(gds_uid)
        return ids

    @classmethod
    def _id_to_erx(cls, identifier):
        """Resolve the identifier to ENA experiments."""
        fields = ["run_accession", "experiment_accession"]
        params = {
            "accession": identifier,
            "result": "read_run",
            "fields": ",".join(fields),
        }
        rows = fetch_url(
            f"https://www.ebi.ac.uk/ena/portal/api/filereport?{urlencode(params)}",
            check=partial(read_ena_table, accession=identifier, fields=fields),
        )
        return [row["experiment_accession"] for row in rows]


class ENAMetadataFetcher:
    """Define a service class for fetching metadata from ENA."""

    def __init__(self, ena_metadata_fields, **kwargs):
        """
        Initialize the service with the desired metadata fields.

        Args:
            ena_metadata_fields (iterable): An iterable of the desired fields.
            **kwargs: Passed to parent constructor.
        """
        super().__init__(**kwargs)
        self._fields = list(ena_metadata_fields)
        self._params = {"result": "read_run", "fields": ",".join(self._fields)}

    def open_experiment_table(self, accession):
        """
        Open the metadata table belonging to the given experiment accession.

        Args:
            accession (str): An ENA experiment accession.

        Returns:
            list: The checked rows of the metadata table, one dict per run.

        """
        params = {**self._params, "accession": accession}
        return fetch_url(
            f"https://www.ebi.ac.uk/ena/portal/api/filereport?{urlencode(params)}",
            check=partial(read_ena_table, accession=accession, fields=self._fields),
        )


def open_table(response, delimiter=","):
    """
    Return a CSV reader instance from the given response.

    Args:
        response (Response): An instance of the local HTTP response class.
        delimiter (str): The delimiter separating the table fields.

    Returns:
            csv.DictReader: A CSV reader instance of the response body.

    """
    return csv.DictReader(response.text().splitlines(), delimiter=delimiter)


def decode_reply(response, accession):
    """Return the body of a reply as text; raise BadReply when it cannot be decoded."""
    try:
        return response.text()
    except (zlib.error, EOFError, gzip.BadGzipFile, LookupError, ValueError) as e:
        raise BadReply(f"{accession}: reply cannot be decoded: {e}")


def quote_line(line):
    """Return the start of a reply line for an error message."""
    return repr(line[:80])


def read_tsv(response, accession, ragged=False):
    """Return the header and the (line number, line, row) of an ENA TSV reply; raise BadReply when it is damaged.

    ragged allows rows with fewer cells than the header, as in returnFields replies.
    """
    text = decode_reply(response, accession).replace("\r\n", "\n")
    if not text.strip():
        raise BadReply(f"{accession}: empty reply")
    if not text.endswith("\n"):
        last = text.rsplit("\n", 1)[-1]
        raise BadReply(f"{accession}: reply does not end in a newline: {quote_line(last)}")
    # ENA TSV has no quoting and ends each line with a newline, so values may hold any other character
    lines = text.split("\n")
    header = lines[0].split("\t")
    rows = []
    for number, line in enumerate(lines[1:], start=2):
        if not line:
            continue
        cells = line.split("\t")
        if len(cells) > len(header) or (len(cells) < len(header) and not ragged):
            raise BadReply(
                f"{accession}: reply line {number} has {len(cells)} fields, the header {len(header)}: "
                f"{quote_line(line)}"
            )
        rows.append((number, line, dict(zip(header, cells))))
    return header, rows


def read_ena_table(response, accession, fields):
    """Return the rows of an ENA filereport reply; raise BadReply when the table is damaged or empty."""
    if response.status == 204:
        raise FetchError(f"{accession}: no content; maybe you lack the right permissions")
    header, rows = read_tsv(response, accession)
    missing = [field for field in fields if field not in header]
    if missing:
        raise BadReply(f"{accession}: reply lacks the columns {', '.join(missing)}")
    for number, line, row in rows:
        if not RUN_REGEX.fullmatch(row["run_accession"]):
            raise BadReply(f"{accession}: reply line {number} is not a run: {quote_line(line)}")
    if not rows:
        raise BadReply(f"{accession}: ENA returned no runs. {NO_RUNS_HINT}", limit=NO_RUNS_ATTEMPTS)
    return [row for _, _, row in rows]


def read_ena_fields(response):
    """Return the field names of an ENA returnFields reply; raise BadReply when the table is damaged or incomplete."""
    header, rows = read_tsv(response, "returnFields", ragged=True)
    names = [row.get("columnId", "") for _, _, row in rows]
    if "columnId" not in header or not all(names) or "run_accession" not in names:
        raise BadReply(f"returnFields: reply has no complete columnId table: {quote_line(' '.join(header))}")
    return names


def parse_args(args=None):
    parser = argparse.ArgumentParser(
        description="Download and create a run information metadata file from SRA / " "ENA / DDBJ / GEO identifiers.",
        epilog="Example usage: python fetch_sra_runinfo.py <FILE_IN> <FILE_OUT>",
    )
    parser.add_argument(
        "file_in",
        metavar="FILE_IN",
        type=Path,
        nargs="?",
        help="File containing database identifiers, one per line.",
    )
    parser.add_argument(
        "file_out",
        metavar="FILE_OUT",
        type=Path,
        nargs="?",
        help="Output file in tab-delimited format.",
    )
    parser.add_argument(
        "-ef",
        "--ena_metadata_fields",
        type=str,
        default=",".join(ENA_METADATA_FIELDS),
        help=f"Comma-separated list of ENA metadata fields to fetch " f"(default: {','.join(ENA_METADATA_FIELDS)}).",
    )
    parser.add_argument(
        "-l",
        "--log-level",
        help="The desired log level (default WARNING).",
        choices=("CRITICAL", "ERROR", "WARNING", "INFO", "DEBUG"),
        default="WARNING",
    )
    parser.add_argument("--self-test", action="store_true", help="Run offline checks of the reply handling and exit.")
    parsed = parser.parse_args(args)
    if not parsed.self_test and (parsed.file_in is None or parsed.file_out is None):
        parser.error("FILE_IN and FILE_OUT are required unless --self-test is given")
    return parsed


def validate_fields_parameter(param, valid_vals, param_desc):
    if not param:
        return []
    user_vals = param.split(",")
    if len(set(user_vals) & set(valid_vals)) == len(user_vals):
        return user_vals
    else:
        invalid_vals = [x for x in user_vals if x not in valid_vals]
        logger.error(
            f"Please provide a valid value for {param_desc}!\n"
            f"Provided values = {param}\n"
            f"Accepted values = {','.join(valid_vals)}\n"
            f"The following values are invalid: {','.join(invalid_vals)}\n"
        )
        sys.exit(1)


def fetch_url(url, check=None):
    """Return the response for url, or check(response) when check is given.

    Retries network errors, HTTP 429/5xx and replies that check rejects with BadReply.
    """
    started = time.monotonic()
    limited = 0
    for attempt in range(1, MAX_ATTEMPTS + 1):
        wait = SLEEP_SECONDS * 2 ** (attempt - 1)
        exhausted = False
        try:
            with urlopen(url, timeout=TIMEOUT) as raw:
                response = Response(response=raw)
        except HTTPError as e:
            e.close()
            if e.code != 429 and e.code < 500:
                raise FetchError(f"{url}: HTTP {e.code} {e.reason}")
            retry_after = e.headers.get("Retry-After", "") if e.headers else ""
            if retry_after.isdigit():
                wait = int(retry_after)
            reason = f"{url}: HTTP {e.code}"
        except (URLError, OSError, http.client.HTTPException) as e:
            reason = f"{url}: {getattr(e, 'reason', e)}"
        else:
            if check is None:
                return response
            try:
                return check(response)
            except BadReply as e:
                reason = str(e)
                if e.limit is not None:
                    limited += 1
                    exhausted = limited >= e.limit
        if exhausted or attempt == MAX_ATTEMPTS or time.monotonic() - started + wait > MAX_RETRY_SECONDS:
            raise FetchError(f"giving up after {attempt} attempt(s): {reason}", reason=reason)
        logger.warning(f"{reason}; retrying in {wait} s")
        time.sleep(wait)


def get_ena_fields():
    params = {"dataPortal": "ena", "format": "tsv", "result": "read_run"}
    return fetch_url(f"https://www.ebi.ac.uk/ena/portal/api/returnFields?{urlencode(params)}", check=read_ena_fields)


def fetch_sra_runinfo(file_in, file_out, ena_metadata_fields):
    seen_ids = set()
    run_ids = set()
    ena_fetcher = ENAMetadataFetcher(ena_metadata_fields)
    with open(file_in, "r") as fin, open(file_out, "w") as fout:
        writer = csv.DictWriter(fout, fieldnames=ena_metadata_fields, delimiter="\t")
        writer.writeheader()
        for line in fin:
            db_id = line.strip()
            if db_id in seen_ids:
                continue
            seen_ids.add(db_id)
            if not DatabaseIdentifierChecker.is_valid(db_id):
                id_str = ", ".join([x + "*" for x in PREFIX_LIST])
                logger.error(f"Please provide a valid database id starting with {id_str}!\n" f"Line: '{line.strip()}'")
                sys.exit(1)
            try:
                ids = DatabaseResolver.expand_identifier(db_id)
                if not ids:
                    logger.error(f"No matches found for database id {db_id}!\nLine: '{line.strip()}'")
                    sys.exit(1)
                for accession in ids:
                    for row in ena_fetcher.open_experiment_table(accession):
                        run_accession = row["run_accession"]
                        if run_accession not in run_ids:
                            writer.writerow(row)
                            run_ids.add(run_accession)
            except FetchError as e:
                if e.reason.startswith(f"{db_id}: "):
                    raise
                raise FetchError(f"{db_id}: {e}") from e


class _FakeReply:
    """An HTTP reply shaped like http.client.HTTPResponse, for the self-test."""

    def __init__(self, body, status=200, headers=None):
        self._body = body.encode() if isinstance(body, str) else body
        self.status = status
        self.reason = "OK"
        self.headers = http.client.HTTPMessage()
        for name, value in (headers or {}).items():
            self.headers[name] = value

    def read(self):
        return self._body

    def getheader(self, name, default=None):
        return self.headers.get(name, default)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class _FakeServer:
    """Answers requests from queues of replies keyed by accession or endpoint; the last reply repeats."""

    def __init__(self, routes):
        self.routes = {key: list(replies) for key, replies in routes.items()}
        self.calls = []
        self.sleeps = []

    def urlopen(self, url, timeout=None):
        parsed = urlparse(url)
        key = parse_qs(parsed.query).get("accession", [parsed.path.rsplit("/", 1)[-1]])[0]
        self.calls.append(key)
        replies = self.routes[key]
        reply = replies.pop(0) if len(replies) > 1 else replies[0]
        if isinstance(reply, Exception):
            raise reply
        return reply

    def __enter__(self):
        global urlopen
        self._saved = (urlopen, time.sleep)
        urlopen, time.sleep = self.urlopen, self.sleeps.append
        return self

    def __exit__(self, *exc):
        global urlopen
        urlopen, time.sleep = self._saved
        return False


def _http_error(code, headers=None):
    hdrs = None
    if headers is not None:
        hdrs = http.client.HTTPMessage()
        for name, value in headers.items():
            hdrs[name] = value
    return HTTPError("https://example.org", code, "test", hdrs, io.BytesIO())


def _expect(error, function, *args, **kwargs):
    try:
        function(*args, **kwargs)
    except error as e:
        return str(e)
    raise AssertionError(f"{function.__name__} did not raise {error.__name__}")


def self_test():
    """Offline checks with replies shaped like ENA output."""
    saved_handlers, saved_level = logger.handlers[:], logger.level
    saved_expand = DatabaseResolver.__dict__["expand_identifier"]
    messages = []
    capture = logging.Handler()
    capture.emit = lambda record: messages.append(record.getMessage())
    logger.handlers, logger.level = [capture], logging.WARNING
    try:
        _self_test_cases(messages)
    finally:
        DatabaseResolver.expand_identifier = saved_expand
        logger.handlers, logger.level = saved_handlers, saved_level
    print("self-test passed")


def _self_test_cases(messages):
    fields = ["run_accession", "experiment_accession", "sample_title", "fastq_ftp"]
    header = "\t".join(fields)
    good = f"{header}\nSRR1\tSRX1\tcortex\tftp.sra.ebi.ac.uk/SRR1_1.fastq.gz\nSRR2\tSRX1\tcortex\t\n"
    # returnFields replies leave out an empty description, as for "aligned"
    returnfields = "columnId\tdescription\ttype\n" + "".join(f"{field}\tx\ttext\n" for field in fields[:-1])
    returnfields += f"{fields[-1]}\ttext\n"
    read = partial(read_ena_table, accession="SRX1", fields=fields)

    def _reply(*args, **kwargs):
        return Response(response=_FakeReply(*args, **kwargs))

    assert [row["run_accession"] for row in read(_reply(good))] == ["SRR1", "SRR2"]
    assert read(_reply(good))[1]["fastq_ftp"] == ""
    for body in (
        good + "_Premature EOF\n",
        good + "_Premature EOF\t\t\t\n",
        f"{header}\n",
        "",
        good + "SRR3\tSRX1\n",
        good + "SRR3\tSRX1\tcortex\t\textra\n",
        "run_accession\tsample_title\nSRR1\tcortex\n",
        good[:-1],
        good[:-30],
    ):
        _expect(BadReply, read, _reply(body))
    for value in ("Brain\u2028cortex", "Brain\x0ccortex", "Brain\x85cortex", "Brain\rcortex", "x" * 200_000):
        rows = read(_reply(f"{header}\nSRR1\tSRX1\t{value}\t\n"))
        assert [row["sample_title"] for row in rows] == [value]
    assert len(read(_reply(good.replace("\n", "\r\n")))) == 2
    assert "ENA may not have them" in _expect(BadReply, read, _reply(f"{header}\n"))
    quoted = read(_reply(f'{header}\nSRR1\tSRX1\t"Brain cortex\t\nSRR2\tSRX1\tx\t\n'))
    assert [row["sample_title"] for row in quoted] == ['"Brain cortex', "x"]
    _expect(FetchError, read, _reply("", status=204))
    _expect(BadReply, read, _reply(b"not gzip", headers={"Content-Encoding": "gzip"}))

    url = "https://www.ebi.ac.uk/ena/portal/api/filereport?accession=SRX1"
    with _FakeServer({"SRX1": [_FakeReply(f"{header}\n"), _FakeReply(good)]}) as server:
        assert len(fetch_url(url, check=read)) == 2 and server.sleeps == [5]
    empty, stray = _FakeReply(f"{header}\n"), _FakeReply(good + "_Premature EOF\n")
    sequences = (
        ([empty, empty], FetchError, 2, [5]),
        ([stray, stray, stray, stray], FetchError, 4, [5, 10, 20]),
        ([_http_error(503, {}), empty, empty], FetchError, 3, [5, 10]),
        ([stray, empty, _FakeReply(good)], 2, 3, [5, 10]),
        ([empty, stray, empty], FetchError, 3, [5, 10]),
    )
    for case, (replies, outcome, calls, sleeps) in enumerate(sequences, start=1):
        with _FakeServer({"SRX1": replies}) as server:
            if outcome is FetchError:
                _expect(FetchError, fetch_url, url, check=read)
            else:
                assert len(fetch_url(url, check=read)) == outcome
            assert (len(server.calls), server.sleeps) == (calls, sleeps), f"retry sequence {case}"
    with _FakeServer({"SRX1": [_FakeReply("", status=204)]}) as server:
        _expect(FetchError, fetch_url, url, check=read)
        assert server.sleeps == [] and len(server.calls) == 1
    fields_url = "https://www.ebi.ac.uk/ena/portal/api/returnFields?result=read_run"
    with _FakeServer({"returnFields": [_FakeReply(returnfields[:-5]), _FakeReply(returnfields)]}) as server:
        assert fetch_url(fields_url, check=read_ena_fields) == fields and server.sleeps == [5]
    _expect(BadReply, read_ena_fields, _reply("columnId\tdescription\nexperiment_accession\tx\n"))
    _expect(BadReply, read_ena_fields, _reply(returnfields + "extra\tx\ttext\tmore\n"))
    not_found, unavailable = _http_error(404, {}), _http_error(503, {})
    with _FakeServer({"SRX1": [not_found]}) as server:
        assert "HTTP 404" in _expect(FetchError, fetch_url, url)
        assert server.sleeps == [] and len(server.calls) == 1 and not_found.fp.closed
    with _FakeServer({"SRX1": [unavailable, _FakeReply(good)]}) as server:
        assert len(fetch_url(url, check=read)) == 2 and server.sleeps == [5] and unavailable.fp.closed
    with _FakeServer({"SRX1": [_http_error(429, {"Retry-After": "7"}), _FakeReply(good)]}) as server:
        assert len(fetch_url(url, check=read)) == 2 and server.sleeps == [7]
    with _FakeServer({"SRX1": [_http_error(503), _FakeReply(good)]}) as server:
        assert len(fetch_url(url, check=read)) == 2 and server.sleeps == [5]
    with _FakeServer({"SRX1": [URLError("connection reset"), _FakeReply(good)]}) as server:
        assert len(fetch_url(url, check=read)) == 2 and server.sleeps == [5]
    with _FakeServer({"SRX1": [_http_error(429, {"Retry-After": "400"})]}) as server:
        _expect(FetchError, fetch_url, url)
        assert server.sleeps == []

    erx = "run_accession\texperiment_accession\nSRR1\tSRX1\nSRR2\tSRX1\n"
    with tempfile.TemporaryDirectory() as tmp:
        ids, out = Path(tmp, "id.txt"), Path(tmp, "out.tsv")
        ids.write_text("SRX1\n")
        with _FakeServer({"SRX1": [_FakeReply(good + "_Premature EOF\n"), _FakeReply(good)]}) as server:
            fetch_sra_runinfo(ids, out, fields)
            assert server.sleeps == [5]
        lines = out.read_text().splitlines()
        assert lines[0] == header and [line.split("\t")[0] for line in lines[1:]] == ["SRR1", "SRR2"]

        ids.write_text("SRR1\n")
        with _FakeServer({"SRR1": [_FakeReply(erx)], "SRX1": [_FakeReply(good)]}) as server:
            fetch_sra_runinfo(ids, out, fields)
            assert server.calls == ["SRR1", "SRX1", "SRX1"]
        assert len(out.read_text().splitlines()) == 3

        ids.write_text("SRX1\n")
        with _FakeServer({"SRX1": [empty]}):
            message = _expect(FetchError, fetch_sra_runinfo, ids, out, fields)
        assert message.startswith("giving up after 2 attempt(s): SRX1: ENA returned no runs")
        assert message.count("SRX1: ") == 1
        with _FakeServer({"SRX1": [_http_error(503, {})]}):
            message = _expect(FetchError, fetch_sra_runinfo, ids, out, fields)
        assert message.startswith("SRX1: giving up after 4 attempt(s): https://") and "SRX1: HTTP 503" in message
        with _FakeServer({"SRX1": [_FakeReply("", status=204)]}):
            message = _expect(FetchError, fetch_sra_runinfo, ids, out, fields)
        assert message == "SRX1: no content; maybe you lack the right permissions"
        ids.write_text("SRR1\n")
        with _FakeServer({"SRR1": [_FakeReply("run_accession\texperiment_accession\n")]}):
            message = _expect(FetchError, fetch_sra_runinfo, ids, out, fields)
        assert message.startswith("giving up after 2 attempt(s): SRR1: ENA returned no runs")
        assert message.count("SRR1: ") == 1

        ids.write_text("GSE1\n")
        DatabaseResolver.expand_identifier = staticmethod(lambda identifier: ["SRX1"])
        routes = {"returnFields": [_FakeReply(returnfields)], "SRX1": [_FakeReply(f"{header}\n")]}
        with _FakeServer(routes) as server:
            assert main([str(ids), str(out), "-ef", ",".join(fields)]) == 1
            assert server.sleeps == [5]
        assert messages[-1].startswith("GSE1: giving up after 2 attempt(s): SRX1: ENA returned no runs")

        with _FakeServer({}) as server:
            assert _expect(SystemExit, main, [str(ids), str(out), "-ef", "experiment_accession"]) == "1"
            assert server.calls == []


def main(args=None):
    args = parse_args(args)
    logging.basicConfig(level=args.log_level, format="[%(levelname)s] %(message)s")
    if args.self_test:
        self_test()
        return 0
    if not args.file_in.is_file():
        logger.error(f"The given input file {args.file_in} was not found!")
        sys.exit(1)
    if "run_accession" not in args.ena_metadata_fields.split(","):
        logger.error("--ena_metadata_fields must include run_accession")
        sys.exit(1)
    args.file_out.parent.mkdir(parents=True, exist_ok=True)
    try:
        ena_metadata_fields = validate_fields_parameter(
            args.ena_metadata_fields,
            valid_vals=get_ena_fields(),
            param_desc="--ena_metadata_fields",
        )
        fetch_sra_runinfo(args.file_in, args.file_out, ena_metadata_fields)
    except FetchError as e:
        logger.critical(str(e))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
