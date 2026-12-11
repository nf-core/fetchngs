#!/usr/bin/env python


import argparse
import csv
import http.client
import json
import logging
import re
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


logger = logging.getLogger()

EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
TOOL = "nf-core-fetchngs"
BATCH_SIZE = 200
MIN_INTERVAL = 0.34  # NCBI allows 3 requests per second without an API key
MAX_ATTEMPTS = 5
MAX_RETRY_SECONDS = 300
TIMEOUT = 60

# Column order of the output; the pipeline appends these keys to every meta in this order
OUTPUT_COLUMNS = [
    "run_accession",
    "experiment_accession",
    "geo_status",
    "geo_sample",
    "geo_series",
    "geo_title",
    "geo_organism",
    "ncbi_scientific_name",
]

GSM_REGEX = re.compile(r"^GSM\d+$")
EXPERIMENT_REGEX = re.compile(r'<Experiment\s+acc="([^"]+)"')


class NcbiError(Exception):
    pass


def parse_args(args=None):
    parser = argparse.ArgumentParser(
        description="Look up the GEO sample and the NCBI organism of SRA / ENA / DDBJ runs.",
        epilog="Example usage: python sra_ncbi_lookup.py runs.tsv ncbi_lookup.tsv",
    )
    parser.add_argument("file_in", metavar="FILE_IN", type=Path, nargs="?", help="TSV with run_accession and experiment_accession columns.")
    parser.add_argument("file_out", metavar="FILE_OUT", type=Path, nargs="?", help="Output TSV, one row per run.")
    parser.add_argument("--self-test", action="store_true", help="Run offline checks of the response parsing and exit.")
    parser.add_argument(
        "-l",
        "--log-level",
        help="The desired log level (default WARNING).",
        choices=("CRITICAL", "ERROR", "WARNING", "INFO", "DEBUG"),
        default="WARNING",
    )
    parsed = parser.parse_args(args)
    if not parsed.self_test and (parsed.file_in is None or parsed.file_out is None):
        parser.error("FILE_IN and FILE_OUT are required unless --self-test is given")
    return parsed


class Eutils:
    """POSTs E-utilities requests at most 3 per second, with bounded retries."""

    def __init__(self):
        self._last = 0.0

    def post(self, endpoint, params):
        data = urlencode({**params, "tool": TOOL}, doseq=True).encode()
        started = time.monotonic()
        for attempt in range(1, MAX_ATTEMPTS + 1):
            wait = MIN_INTERVAL - (time.monotonic() - self._last)
            if wait > 0:
                time.sleep(wait)
            self._last = time.monotonic()
            try:
                with urlopen(Request(f"{EUTILS}/{endpoint}", data=data), timeout=TIMEOUT) as response:
                    text = response.read().decode("utf-8")
                if not is_rate_limited(text):
                    return text
                delay = 2**attempt
                reason = "rate limit reported in the response"
            except HTTPError as e:
                if e.code != 429 and e.code < 500:
                    raise NcbiError(f"{endpoint}: HTTP {e.code} {e.reason}")
                retry_after = e.headers.get("Retry-After", "") if e.headers else ""
                delay = int(retry_after) if retry_after.isdigit() else 2**attempt
                reason = f"HTTP {e.code}"
            except (URLError, OSError, http.client.HTTPException) as e:
                delay = 2**attempt
                reason = str(getattr(e, "reason", e))
            if attempt == MAX_ATTEMPTS or time.monotonic() - started + delay > MAX_RETRY_SECONDS:
                raise NcbiError(f"{endpoint}: giving up after {attempt} attempt(s): {reason}")
            logger.warning(f"{endpoint}: {reason}, retrying in {delay} s")
            time.sleep(delay)


def is_rate_limited(text):
    """True when E-utilities reports a rate limit inside an HTTP 200 response."""
    return "API rate limit exceeded" in text[:500]


def load_json(text, endpoint):
    try:
        # GEO titles can hold raw control characters
        data = json.loads(text, strict=False)
    except json.JSONDecodeError:
        raise NcbiError(f"{endpoint}: response is not JSON: {text[:200]!r}")
    if "error" in data:
        raise NcbiError(f"{endpoint}: {data['error']}")
    return data


def parse_esearch(text):
    """Returns (webenv, query_key, count); fails when not every hit was returned."""
    result = load_json(text, "esearch").get("esearchresult", {})
    if "ERROR" in result:
        raise NcbiError(f"esearch: {result['ERROR']}")
    count = int(result.get("count", 0))
    ids = result.get("idlist", [])
    if count != len(ids):
        raise NcbiError(f"esearch: {count} hits but {len(ids)} ids returned")
    return result.get("webenv"), result.get("querykey"), ids


def parse_esummary_sra(text):
    """Returns {sra uid: experiment accession}."""
    result = load_json(text, "esummary sra").get("result", {})
    uid_to_experiment = {}
    for uid in result.get("uids", []):
        doc = result[uid]
        if "error" in doc:
            raise NcbiError(f"esummary sra {uid}: {doc['error']}")
        match = EXPERIMENT_REGEX.search(doc.get("expxml", ""))
        if not match:
            raise NcbiError(f"esummary sra {uid}: no experiment accession")
        uid_to_experiment[uid] = match.group(1)
    return uid_to_experiment


def parse_elink(text):
    """Returns {sra uid: [gds uids]}; expects one linkset per uid."""
    data = load_json(text, "elink")
    links = {}
    for linkset in data.get("linksets", []):
        if "ERROR" in linkset:
            raise NcbiError(f"elink: {linkset['ERROR']}")
        uids = linkset.get("ids", [])
        if len(uids) != 1:
            raise NcbiError(f"elink: expected one id per linkset, got {uids}")
        gds = [link for db in linkset.get("linksetdbs", []) if db.get("linkname") == "sra_gds" for link in db.get("links", [])]
        links[str(uids[0])] = gds
    return links


def parse_esummary_gds(text):
    """Returns {gds uid: record} for GSM records only."""
    result = load_json(text, "esummary gds").get("result", {})
    records = {}
    for uid in result.get("uids", []):
        doc = result[uid]
        if "error" in doc:
            raise NcbiError(f"esummary gds {uid}: {doc['error']}")
        if doc.get("entrytype") != "GSM":
            continue
        records[uid] = {
            "accession": doc.get("accession", ""),
            "title": doc.get("title", ""),
            "series": ";".join(f"GSE{gse.strip()}" for gse in doc.get("gse", "").split(";") if gse.strip()),
            "organism": ";".join(taxon.strip() for taxon in doc.get("taxon", "").split(";") if taxon.strip()),
            "experiments": {rel.get("targetobject") for rel in doc.get("extrelations", []) if rel.get("relationtype") == "SRA"},
        }
    return records


def parse_runinfo(text):
    """Returns {run accession: {experiment, scientific_name, sample_name}}."""
    try:
        root = ET.fromstring(text)
    except ET.ParseError:
        raise NcbiError(f"efetch runinfo: response is not XML: {text[:200]!r}")
    if root.tag != "SraRunInfo":
        raise NcbiError(f"efetch runinfo: unexpected response: {text[:200]!r}")
    runs = {}
    for row in root.findall("Row"):
        run = (row.findtext("Run") or "").strip()
        if run:
            runs[run] = {
                "experiment": (row.findtext("Experiment") or "").strip(),
                "scientific_name": (row.findtext("ScientificName") or "").strip(),
                "sample_name": (row.findtext("SampleName") or "").strip(),
            }
    return runs


def clean(value):
    """Removes characters that would break the TSV or the samplesheet."""
    return " ".join(re.sub(r"[\t\r\n\"]", " ", value).split())


def build_rows(runs, experiment_to_gsms, gsm_records, runinfo):
    """Returns one output row per (run, experiment) pair."""
    rows = []
    for run, experiment in runs:
        gsms = sorted({gsm_records[uid]["accession"] for uid in experiment_to_gsms.get(experiment, []) if uid in gsm_records})
        records = [gsm_records[uid] for uid in experiment_to_gsms.get(experiment, []) if uid in gsm_records]
        info = runinfo.get(run, {})
        row = dict.fromkeys(OUTPUT_COLUMNS, "")
        row.update(run_accession=run, experiment_accession=experiment, ncbi_scientific_name=clean(info.get("scientific_name", "")))
        if len(gsms) > 1:
            row.update(geo_status="multiple_gsm", geo_sample=";".join(gsms))
        elif len(gsms) == 1:
            record = records[0]
            status = "found" if experiment in record["experiments"] else "link_mismatch"
            row.update(
                geo_status=status,
                geo_sample=record["accession"],
                geo_series=record["series"],
                geo_title=clean(record["title"]),
                geo_organism=clean(record["organism"]),
            )
        elif not info:
            row["geo_status"] = "not_in_ncbi"
        elif GSM_REGEX.match(info.get("sample_name", "")):
            row.update(geo_status="gsm_not_found", geo_sample=info["sample_name"])
        else:
            row["geo_status"] = "not_in_geo"
        rows.append(row)
    return rows


def lookup(runs):
    """Queries NCBI for every (run, experiment) pair."""
    eutils = Eutils()
    experiments = sorted({experiment for _, experiment in runs})
    experiment_to_gsms = {}
    gsm_records = {}
    runinfo = {}
    for start in range(0, len(experiments), BATCH_SIZE):
        batch = experiments[start : start + BATCH_SIZE]
        term = " OR ".join(f"{experiment}[accn]" for experiment in batch)
        webenv, query_key, sra_uids = parse_esearch(
            eutils.post("esearch.fcgi", {"db": "sra", "term": term, "retmax": len(batch) * 2 + 10, "usehistory": "y", "retmode": "json"})
        )
        if not sra_uids:
            continue
        history = {"WebEnv": webenv, "query_key": query_key}
        uid_to_experiment = parse_esummary_sra(
            eutils.post("esummary.fcgi", {"db": "sra", **history, "retmax": len(sra_uids), "retmode": "json"})
        )
        runinfo.update(
            parse_runinfo(eutils.post("efetch.fcgi", {"db": "sra", **history, "rettype": "runinfo", "retmode": "xml", "retmax": len(sra_uids)}))
        )
        links = parse_elink(eutils.post("elink.fcgi", {"dbfrom": "sra", "db": "gds", "id": sra_uids, "retmode": "json"}))
        gds_uids = sorted({uid for uids in links.values() for uid in uids})
        for gds_start in range(0, len(gds_uids), BATCH_SIZE):
            gsm_records.update(
                parse_esummary_gds(
                    eutils.post("esummary.fcgi", {"db": "gds", "id": ",".join(gds_uids[gds_start : gds_start + BATCH_SIZE]), "retmode": "json"})
                )
            )
        for uid, gds in links.items():
            experiment = uid_to_experiment.get(uid)
            if experiment is None:
                raise NcbiError(f"elink returned uid {uid}, which esummary did not")
            experiment_to_gsms.setdefault(experiment, []).extend(gds)
    return build_rows(runs, experiment_to_gsms, gsm_records, runinfo)


def read_runs(file_in):
    with file_in.open(newline="", encoding="utf-8") as fin:
        reader = csv.DictReader(fin, delimiter="\t")
        missing = {"run_accession", "experiment_accession"} - set(reader.fieldnames or [])
        if missing:
            logger.critical(f"{file_in} is missing the columns: {', '.join(sorted(missing))}")
            sys.exit(1)
        return sorted({(row["run_accession"].strip(), row["experiment_accession"].strip()) for row in reader if row["run_accession"].strip()})


def write_rows(file_out, rows):
    file_out.parent.mkdir(parents=True, exist_ok=True)
    with file_out.open("w", newline="", encoding="utf-8") as fout:
        writer = csv.DictWriter(fout, fieldnames=OUTPUT_COLUMNS, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def expect_error(function, *args):
    try:
        function(*args)
    except NcbiError:
        return
    raise AssertionError(f"{function.__name__} accepted a bad response")


def self_test():
    """Offline checks with responses shaped like real E-utilities output."""
    many = [str(uid) for uid in range(30)]
    assert parse_esearch(json.dumps({"esearchresult": {"count": "30", "idlist": many, "webenv": "W", "querykey": "1"}}))[2] == many
    expect_error(parse_esearch, json.dumps({"esearchresult": {"count": "30", "idlist": many[:20]}}))
    expect_error(parse_esearch, json.dumps({"esearchresult": {"ERROR": "Invalid query"}}))
    expect_error(parse_esearch, json.dumps({"error": "API rate limit exceeded"}))
    expect_error(parse_esearch, "<html>Bad gateway</html>")
    assert is_rate_limited('{"error":"API rate limit exceeded","api-key":"1.2.3.4"}')
    assert not is_rate_limited(json.dumps({"esearchresult": {"count": "0", "idlist": []}}))
    assert load_json('{"title": "tab\there"}', "test")["title"] == "tab\there"

    sra = {"result": {"uids": ["38086221"], "38086221": {"expxml": '<Summary/><Experiment acc="SRX28330712" ver="1"/>'}}}
    assert parse_esummary_sra(json.dumps(sra)) == {"38086221": "SRX28330712"}
    expect_error(parse_esummary_sra, json.dumps({"result": {"uids": ["1"], "1": {"error": "cannot get document summary"}}}))

    linksets = {
        "linksets": [
            {"ids": ["38086221"], "linksetdbs": [{"linkname": "sra_gds", "links": ["308901026", "200294253"]}]},
            {"ids": ["12420761"]},
        ]
    }
    assert parse_elink(json.dumps(linksets)) == {"38086221": ["308901026", "200294253"], "12420761": []}
    expect_error(parse_elink, json.dumps({"linksets": [{"ids": ["1", "2"]}]}))

    gds = {
        "result": {
            "uids": ["304907283", "200159787"],
            "304907283": {
                "accession": "GSM4907283",
                "entrytype": "GSM",
                "title": 'A20-35 "A11"\tROI009',
                "gse": "159787;159788",
                "taxon": "Homo sapiens; Severe acute respiratory syndrome coronavirus 2",
                "extrelations": [{"relationtype": "SRA", "targetobject": "SRX9504942"}],
            },
            "200159787": {"accession": "GSE159787", "entrytype": "GSE"},
        }
    }
    records = parse_esummary_gds(json.dumps(gds))
    assert list(records) == ["304907283"]
    assert records["304907283"]["series"] == "GSE159787;GSE159788"
    assert records["304907283"]["organism"] == "Homo sapiens;Severe acute respiratory syndrome coronavirus 2"

    runinfo_xml = "<SraRunInfo><Row><Run>SRR13055517</Run><Experiment>SRX9504942</Experiment><ScientificName>Homo sapiens</ScientificName><SampleName>GSM4907283</SampleName></Row><Row><Run>SRR1</Run><Experiment>SRX1</Experiment><ScientificName>Mus musculus</ScientificName><SampleName>GSM9</SampleName></Row></SraRunInfo>"
    runinfo = parse_runinfo(runinfo_xml)
    expect_error(parse_runinfo, "<eFetchResult><ERROR>Empty result</ERROR></eFetchResult>")

    runinfo["SRR2"] = {"experiment": "SRX2", "scientific_name": "Mus musculus", "sample_name": "liver_1"}
    rows = build_rows(
        [("SRR13055517", "SRX9504942"), ("SRR1", "SRX1"), ("SRR2", "SRX2"), ("SRR3", "SRX3"), ("SRR4", "SRX4"), ("SRR5", "SRX5")],
        {"SRX9504942": ["304907283", "200159787"], "SRX3": ["304907283"], "SRX4": ["304907283", "309999999"]},
        {**records, "309999999": {**records["304907283"], "accession": "GSM9999999"}},
        runinfo,
    )
    status = {row["run_accession"]: row["geo_status"] for row in rows}
    expected = {"SRR13055517": "found", "SRR1": "gsm_not_found", "SRR2": "not_in_geo", "SRR3": "link_mismatch", "SRR4": "multiple_gsm", "SRR5": "not_in_ncbi"}
    assert status == expected, status
    assert rows[0]["geo_title"] == "A20-35 A11 ROI009" and rows[0]["ncbi_scientific_name"] == "Homo sapiens"
    assert all(list(row) == OUTPUT_COLUMNS for row in rows)
    print("self-test passed")


def main(args=None):
    args = parse_args(args)
    logging.basicConfig(level=args.log_level, format="[%(levelname)s] %(message)s")
    if args.self_test:
        self_test()
        return 0
    runs = read_runs(args.file_in)
    try:
        rows = lookup(runs)
    except NcbiError as e:
        logger.critical(f"NCBI lookup failed: {e}")
        return 1
    write_rows(args.file_out, rows)
    return 0


if __name__ == "__main__":
    sys.exit(main())
