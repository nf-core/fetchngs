//
// Subworkflow to fetch metadata and FastQ files for SRA / ENA / DDBJ / GEO ids
//

/*
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    IMPORT LOCAL MODULES/SUBWORKFLOWS/FUNCTIONS
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
*/

include { ASPERA_CLI                                   } from '../../../modules/local/aspera_cli'
include { SRA_FASTQ_FTP                                } from '../../../modules/local/sra_fastq_ftp'
include { SRA_IDS_TO_RUNINFO                           } from '../../../modules/local/sra_ids_to_runinfo'
include { SRA_NCBI_LOOKUP                              } from '../../../modules/local/sra_ncbi_lookup'
include { SRA_RUNINFO_TO_FTP                           } from '../../../modules/local/sra_runinfo_to_ftp'

/*
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    IMPORT NF-CORE MODULES/SUBWORKFLOWS/FUNCTIONS
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
*/

include { CUSTOM_SRATOOLSNCBISETTINGS                  } from '../../../modules/nf-core/custom/sratoolsncbisettings'
include { FASTQDL                                      } from '../../../modules/nf-core/fastqdl'
include { SRATOOLS_FASTERQDUMP                         } from '../../../modules/nf-core/sratools/fasterqdump'
include { FASTQ_DOWNLOAD_PREFETCH_FASTERQDUMP_SRATOOLS } from '../../nf-core/fastq_download_prefetch_fasterqdump_sratools'

/*
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    RUN SUBWORKFLOW
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
*/

workflow SRA_FETCH_FASTQ {
    take:
    ids // channel: [ ids ]
    outdir // val: output directory
    dbgap_key // path: dbGaP repository key, or []
    download_method // val: 'aspera', 'aws', 'ftp', 'sratools' or 'fastq-dl'
    ena_metadata_fields // val: comma-separated ENA metadata fields
    skip_fastq_download // val: boolean
    sample_names // val: rows of --sample_names as maps, or []

    main:

    //
    // MODULE: Get SRA run information for public database ids
    //
    SRA_IDS_TO_RUNINFO(ids, ena_metadata_fields)

    //
    // MODULE: Parse SRA run information, create file containing FTP links and read into workflow as [ meta, [reads] ]
    //
    SRA_RUNINFO_TO_FTP(SRA_IDS_TO_RUNINFO.out.tsv)

    ch_sra_metadata = SRA_RUNINFO_TO_FTP.out.tsv
        .filter { row -> row.size() > 0 }
        .splitCsv(header: true, sep: '\t')
        .map { meta -> meta + [single_end: meta.single_end.toBoolean()] }
        .unique()

    if (sample_names) {
        def ch_metas = ch_sra_metadata.toList().map { metas -> [metas] }

        def ch_lookup = channel.value([[]])
        if (sampleNamesNeedNcbi(sample_names)) {
            //
            // MODULE: Look up GEO samples and NCBI organisms for the runs
            //
            SRA_NCBI_LOOKUP(
                ch_metas.map { metas -> metas[0].collect { meta -> [meta.run_accession, meta.experiment_accession] }.unique().sort() }.filter { runs -> runs }
            )
            ch_lookup = SRA_NCBI_LOOKUP.out.tsv
                .splitCsv(header: true, sep: '\t')
                .toList()
                .map { rows -> [rows] }
        }

        def ch_resolved = ch_metas
            .combine(ch_lookup)
            .map { metas, lookup -> resolveSampleNames(metas, sample_names, lookup) }

        // The report is written before the run can stop on naming problems
        def ch_report = ch_resolved
            .map { resolved -> resolved[1] }
            .collectFile(name: 'sample_names_report.tsv', storeDir: "${outdir}/samplesheet")

        ch_sra_metadata = ch_report
            .combine(ch_resolved.map { resolved -> [resolved] })
            .flatMap { _report, resolved ->
                def problems = resolved[2]
                def warnings = resolved[3]
                warnings.take(20).each { warning -> log.warn("Sample names: ${warning}") }
                if (warnings.size() > 20) {
                    log.warn("Sample names: ${warnings.size() - 20} more warning(s) in ${outdir}/samplesheet/sample_names_report.tsv")
                }
                if (problems) {
                    problems.take(20).each { problem -> log.warn("Sample names: ${problem}") }
                    error("${problems.size()} sample name problem(s); see ${outdir}/samplesheet/sample_names_report.tsv. Fix --sample_names, or run without it to keep the default names.")
                }
                return resolved[0]
            }
    }

    // Download tasks get only a run's file name, so naming changes do not re-download other runs
    def ch_named_metadata = ch_sra_metadata
    def ch_download_metadata = sample_names ? ch_sra_metadata.map { meta -> sampleNamesDownloadMeta(meta) } : ch_sra_metadata

    if (!skip_fastq_download) {

        ch_sra_reads = ch_download_metadata.branch { meta ->
            def final_download_method = 'ftp'
            // meta.fastq_aspera is a metadata string with ENA fasp links supported by Aspera
            // For single-end: 'fasp.sra.ebi.ac.uk:/vol1/fastq/ERR116/006/ERR1160846/ERR1160846.fastq.gz'
            // For paired-end: 'fasp.sra.ebi.ac.uk:/vol1/fastq/SRR130/020/SRR13055520/SRR13055520_1.fastq.gz;fasp.sra.ebi.ac.uk:/vol1/fastq/SRR130/020/SRR13055520/SRR13055520_2.fastq.gz'
            if (meta.fastq_aspera && download_method == 'aspera') {
                final_download_method = 'aspera'
            }
            if (download_method == 'fastq-dl') {
                final_download_method = 'fastq-dl'
            }
            if ((!meta.fastq_aspera && !meta.fastq_1) || download_method == 'sratools') {
                final_download_method = 'sratools'
            }
            if (download_method == 'aws') {
                final_download_method = 'aws'
            }
            aspera: final_download_method == 'aspera'
            return [meta, meta.fastq_aspera.tokenize(';').take(2)]
            aws: final_download_method == 'aws'
            return [meta, meta.run_accession]
            fastqdl: final_download_method == 'fastq-dl'
            return [meta, meta.run_accession]
            ftp: final_download_method == 'ftp'
            return [meta, [meta.fastq_1, meta.fastq_2]]
            sratools: final_download_method == 'sratools'
            return [meta, meta.run_accession]
        }

        //
        // MODULE: If FTP link is provided in run information then download FastQ directly via FTP and validate with md5sums
        //
        SRA_FASTQ_FTP(ch_sra_reads.ftp)

        //
        // Stage runs from the SRA mirror on AWS. Runs that are not on the mirror fall back to sra-tools.
        //
        ch_sra_aws = ch_sra_reads.aws
            .map { meta, run -> [meta, file("s3://sra-pub-run-odp/sra/${run}/${run}")] }
            .branch { _meta, sra ->
                found: sra.exists()
                missing: true
            }

        //
        // SUBWORKFLOW: Download sequencing reads without FTP links using sra-tools.
        //
        FASTQ_DOWNLOAD_PREFETCH_FASTERQDUMP_SRATOOLS(
            ch_sra_reads.sratools.mix(ch_sra_aws.missing.map { meta, _sra -> [meta, meta.run_accession] }),
            dbgap_key
        )

        //
        // MODULE: If Aspera link is provided in run information then download FastQ directly via Aspera CLI and validate with md5sums
        //
        ASPERA_CLI(ch_sra_reads.aspera, 'era-fasp')

        FASTQDL(ch_sra_reads.fastqdl)

        //
        // MODULE: Convert runs staged from the SRA mirror on AWS to FastQ
        //
        CUSTOM_SRATOOLSNCBISETTINGS(ch_sra_aws.found.map { meta, _sra -> meta }.collect())
        SRATOOLS_FASTERQDUMP(ch_sra_aws.found, CUSTOM_SRATOOLSNCBISETTINGS.out.ncbi_settings, dbgap_key)

        // Isolate FASTQ channel which will be added to emit block
        ch_sra_metadata = SRA_FASTQ_FTP.out.fastq
            .mix(FASTQ_DOWNLOAD_PREFETCH_FASTERQDUMP_SRATOOLS.out.reads)
            .mix(ASPERA_CLI.out.fastq)
            .mix(FASTQDL.out.fastq)
            .mix(SRATOOLS_FASTERQDUMP.out.reads)
            .map { meta, fastq ->
                def reads = fastq instanceof List ? fastq.flatten() : [fastq]

                return meta + [fastq_1: reads[0] ? "${outdir}/fastq/${reads[0].getName()}" : '', fastq_2: reads[1] && !meta.single_end ? "${outdir}/fastq/${reads[1].getName()}" : '']
            }

        if (sample_names) {
            ch_sra_metadata = ch_sra_metadata
                .map { meta -> [meta.id, meta.subMap(['fastq_1', 'fastq_2'])] }
                .join(ch_named_metadata.map { meta -> [meta.id, meta] })
                .map { _id, fastq, meta -> meta + fastq }
        }
    }

    emit:
    metadata = ch_sra_metadata // channel: [ val(meta) ] metadata of each run
}

/*
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    FUNCTIONS
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
*/

// Columns of ncbi_lookup.tsv added to every meta, in this order (must match bin/sra_ncbi_lookup.py)
def ncbiLookupFields() {
    return ['geo_status', 'geo_sample', 'geo_series', 'geo_title', 'geo_organism', 'ncbi_scientific_name']
}

// Metadata fields named in a --sample_names template, with fallback chains split
def sampleNameTemplateFields(template) {
    if (!template) {
        return []
    }
    return (template =~ /\{([a-z0-9_|]+)\}/).collect { match -> match[1].tokenize('|') }.flatten().unique()
}

// Check --sample_names against the other parameters
def sraCheckSampleNames(rows, download_method, ena_metadata_fields) {
    if (!rows) {
        return null
    }
    if (download_method == 'fastq-dl') {
        error("'--sample_names' is not available with '--download_method fastq-dl'; use 'ftp', 'aspera' or 'sratools'.")
    }
    if (ena_metadata_fields) {
        def fields = ena_metadata_fields.split(',').collect { field -> field.trim().toLowerCase() }
        def unknown = rows
            .collectMany { row -> sampleNameTemplateFields(row.name) + sampleNameTemplateFields(row.sample) }
            .unique()
            .findAll { field -> !(field in fields) && !(field in ncbiLookupFields()) }
        if (unknown) {
            error("'--sample_names' uses fields that are not in '--ena_metadata_fields': ${unknown.join(', ')}")
        }
    }
}

// Key levels of --sample_names; a lower rank is more specific
def sampleNameKeyLevels() {
    return [
        [pattern: /^[SED]RR\d+$/, level: 'run', rank: 1, column: 'run_accession'],
        [pattern: /^[SED]RX\d+$/, level: 'experiment', rank: 2, column: 'experiment_accession'],
        [pattern: /^SAM(N|EA|D)\d+$/, level: 'sample', rank: 3, column: 'sample_accession'],
        [pattern: /^[SED]RS\d+$/, level: 'sample', rank: 3, column: 'secondary_sample_accession'],
        [pattern: /^GSM\d+$/, level: 'sample', rank: 3, column: 'geo_sample'],
        [pattern: /^PRJ(NA|EB|DB)\d+$/, level: 'study', rank: 4, column: 'study_accession'],
        [pattern: /^[SED]RP\d+$/, level: 'study', rank: 4, column: 'secondary_study_accession'],
    ]
}

// True when --sample_names needs SRA_NCBI_LOOKUP
def sampleNamesNeedNcbi(rows) {
    return rows.any { row ->
        row.accession.startsWith('GSM') || (sampleNameTemplateFields(row.name) + sampleNameTemplateFields(row.sample)).any { field -> field in ncbiLookupFields() }
    }
}

// INSDC null terms count as empty values
def sampleNameNullTerms() {
    return ['not applicable', 'not collected', 'not provided', 'missing', 'restricted access']
}

// Cleans one metadata value for use in a name
def sampleNameValue(value) {
    def text = value == null ? '' : value.toString().trim()
    if (text.toLowerCase() in sampleNameNullTerms()) {
        return ''
    }
    return text.replaceAll(/[^A-Za-z0-9_-]+/, '_').replaceAll(/_+/, '_').replaceAll(/^[_-]+|[_-]+$/, '')
}

// Fills a template for one run: [text, errors, fields that had several values]
def sampleNameFill(meta, template) {
    def errors = []
    def multi = []
    def text = template.replaceAll(/\{([a-z0-9_|]+)\}/) { _all, chain ->
        def fields = chain.tokenize('|')
        def hit = fields.find { field -> sampleNameValue(meta[field]) }
        if (hit == null) {
            errors << (fields.size() > 1 ? "{${chain}} are all empty" : "{${chain}} is empty")
            return ''
        }
        if (meta[hit].toString().contains(';')) {
            multi << hit
        }
        return sampleNameValue(meta[hit])
    }
    return [text, errors, multi.unique()]
}

// The sample of a run without a sample template: its experiment accession
def sampleNameDefaultSample(meta) {
    return meta.id.toString().split('_')[0..-2].join('_')
}

// The meta a download task gets: no naming or lookup keys, plus the file name of a named run
def sampleNamesDownloadMeta(meta) {
    def base = meta.subMap(meta.keySet() - (['sample_name', 'sample_label'] + ncbiLookupFields()))
    return meta.sample_name ? base + [sample_name: meta.sample_name] : base
}

// Problems with the rows that do not depend on a single run
def sampleNameRowProblems(keyed, enriched, available) {
    def problems = []
    def forbidden = ['id', 'fastq_1', 'fastq_2', 'md5_1', 'md5_2', 'single_end', 'sample_name', 'sample_label']
    keyed.collectMany { row -> sampleNameTemplateFields(row.name) + sampleNameTemplateFields(row.sample) }.unique().each { field ->
        if (field in forbidden) {
            problems << "{${field}} cannot be used in a name"
        }
        else if (enriched && !(field in available)) {
            problems << "{${field}} is not in the metadata; add it to --ena_metadata_fields"
        }
    }
    keyed.collect { row -> row.key.column }.unique().each { column ->
        if (enriched && !(column in available)) {
            def accessions = keyed.findAll { row -> row.key.column == column }.collect { row -> row.accession }
            problems << "${accessions.join(', ')}: needs ${column} in --ena_metadata_fields"
        }
    }
    return problems
}

// GEO problems of one run whose name depends on GEO
def sampleNameGeoProblems(meta) {
    if (meta.geo_status == 'multiple_gsm') {
        return ["GEO links ${meta.experiment_accession} to ${meta.geo_sample.replace(';', ' and ')}"]
    }
    if (meta.geo_status == 'link_mismatch') {
        return ["the GEO record of ${meta.geo_sample} does not list ${meta.experiment_accession}"]
    }
    if (meta.geo_status == 'gsm_not_found') {
        return ["NCBI names ${meta.geo_sample} for this run but GEO returned no record"]
    }
    if (meta.geo_status == 'not_in_ncbi') {
        return ["NCBI returned no record for this run"]
    }
    if (meta.geo_status == 'not_in_geo' && (meta.experiment_title ?: '') =~ /\bGSM\d+\b/) {
        return ["experiment_title names a GSM but GEO returned none"]
    }
    return []
}

// Runs that would write the same file, case-insensitive: [run: message]
def sampleNameCollisions(named) {
    def files = [:]
    named.each { meta ->
        def stem = meta.sample_name ?: meta.id
        def suffixes = meta.single_end ? ['.fastq.gz'] : ['_1.fastq.gz', '_2.fastq.gz', '_3.fastq.gz', '_4.fastq.gz']
        suffixes.each { suffix ->
            def file_name = "${stem}${suffix}".toLowerCase()
            files[file_name] = ((files[file_name] ?: []) + [meta.run_accession]).unique()
        }
    }
    def colliding = [:]
    files
        .findAll { _file_name, runs -> runs.size() > 1 }
        .each { file_name, runs ->
            runs.findAll { run -> !colliding[run] }.each { run -> colliding[run] = "${runs.join(', ')} would all write ${file_name}" }
        }
    return colliding
}

// Checks of runs that share a sample: [problems, warnings]
def sampleNameGroupChecks(named, custom) {
    def problems = []
    def warnings = []
    named.groupBy { meta -> meta.sample_label ?: sampleNameDefaultSample(meta) }.each { sample, group ->
        if (group.any { meta -> meta.run_accession in custom }) {
            def strategies = group.collect { meta -> meta.library_strategy }.findAll { value -> value }.unique()
            if (strategies.size() > 1) {
                problems << "sample ${sample} has ${strategies.join(' and ')} runs"
            }
            if (group.collect { meta -> meta.single_end }.unique().size() > 1) {
                problems << "sample ${sample} mixes single-end and paired-end runs"
            }
            def biosamples = group.collect { meta -> meta.sample_accession }.findAll { value -> value }.unique()
            if (biosamples.size() > 1) {
                warnings << "sample ${sample} groups ${biosamples.join(', ')}"
            }
        }
    }
    named.groupBy { meta -> meta.experiment_accession }.each { experiment, group ->
        def samples = group.collect { meta -> meta.sample_label ?: sampleNameDefaultSample(meta) }.unique()
        if (samples.size() > 1) {
            warnings << "${experiment}: ${group.size()} runs in ${samples.size()} samples"
        }
    }
    return [problems, warnings]
}

// Names the runs from --sample_names: [metas, report TSV text, problems, warnings]
def resolveSampleNames(metas, rows, lookup_rows) {
    def problems = []
    def warnings = []
    def run_entries = []
    def extra_entries = []

    def lookup = lookup_rows.collectEntries { row -> [(row.run_accession): row] }
    def lookup_fields = lookup_rows ? ncbiLookupFields() : []
    def enriched = metas
        .sort(false) { meta -> meta.run_accession }
        .collect { meta -> meta + lookup_fields.collectEntries { field -> [(field): lookup[meta.run_accession]?.get(field) ?: ''] } }
    def available = enriched.collectMany { meta -> meta.keySet() }.toSet()

    def keyed = rows.collect { row -> row + [key: sampleNameKeyLevels().find { level -> row.accession ==~ level.pattern }] }
    def global_problems = sampleNameRowProblems(keyed, enriched, available)
    def has_gsm_keys = keyed.any { row -> row.key.column == 'geo_sample' }

    def indexes = keyed.collect { row -> row.key.column }.unique().collectEntries { column ->
        [(column): enriched.groupBy { meta -> meta[column]?.toString() ?: '' }]
    }
    def matches = keyed.collectEntries { row -> [(row.accession): indexes[row.key.column][row.accession] ?: []] }
    keyed.findAll { row -> !matches[row.accession] }.each { row ->
        global_problems << "${row.accession} matched no run"
        extra_entries << [key: row.accession, level: row.key.level, name_template: row.name, status: 'problem', message: 'matched no run']
    }

    def candidates = [:]
    keyed.each { row ->
        matches[row.accession].each { meta -> candidates[meta.run_accession] = (candidates[meta.run_accession] ?: []) + [row] }
    }

    def used = []
    def custom = []
    def named = enriched.collect { meta ->
        def run = meta.run_accession
        def options = candidates[run] ?: []
        def entry = [run_accession: run, experiment_accession: meta.experiment_accession, status: 'default']
        def run_problems = []
        def winner = null
        def name = ''
        def sample = sampleNameDefaultSample(meta)
        if (options) {
            def best = options.collect { row -> row.key.rank }.min()
            def winners = options.findAll { row -> row.key.rank == best }
            if (winners.size() > 1) {
                run_problems << "matched by ${winners.collect { row -> row.accession }.join(' and ')} (both ${winners[0].key.level} level)"
            }
            else {
                winner = winners[0]
                used << winner.accession
                entry += [key: winner.accession, level: winner.key.level, name_template: winner.name]
                def filled = sampleNameFill(meta, winner.name)
                name = filled[0]
                run_problems += filled[1]
                filled[2].each { field -> warnings << "${run}: ${field} has several values" }
                if (winner.sample) {
                    custom << run
                    def filled_sample = sampleNameFill(meta, winner.sample)
                    sample = filled_sample[0]
                    run_problems += filled_sample[1]
                    filled_sample[2].each { field -> warnings << "${run}: ${field} has several values" }
                }
                if (name.length() > 200) {
                    run_problems << "name is ${name.length()} characters (max 200)"
                }
                if (sample.length() > 200) {
                    run_problems << "sample is ${sample.length()} characters (max 200)"
                }
            }
        }
        // Runs named through GEO, or left unnamed while GSM rows exist, need a consistent GEO link
        def uses_geo = winner
            ? (winner.key.column == 'geo_sample' || (sampleNameTemplateFields(winner.name) + sampleNameTemplateFields(winner.sample)).any { field -> field.startsWith('geo_') })
            : has_gsm_keys
        if (lookup_fields && uses_geo) {
            run_problems += sampleNameGeoProblems(meta)
        }
        entry += [name: name ?: meta.id, sample: sample]
        if (run_problems) {
            entry += [status: 'problem', message: run_problems.join('; ')]
            run_problems.each { problem -> problems << "${run}: ${problem}" }
        }
        else if (name) {
            entry += [status: 'named']
        }
        run_entries << entry
        return meta + [sample_name: run_problems ? '' : name, sample_label: run_problems ? '' : sample]
    }

    def colliding = sampleNameCollisions(named)
    colliding.values().toList().unique().each { message -> problems << message }
    run_entries = run_entries.collect { entry ->
        colliding[entry.run_accession] ? entry + [status: 'problem', message: [entry.message, colliding[entry.run_accession]].findAll { text -> text }.join('; ')] : entry
    }

    def checks = sampleNameGroupChecks(named, custom)
    global_problems += checks[0]
    warnings += checks[1]

    keyed.findAll { row -> matches[row.accession] && !(row.accession in used) }.each { row ->
        warnings << "${row.accession} matched runs but more specific rows named all of them"
        extra_entries << [key: row.accession, level: row.key.level, name_template: row.name, status: 'unused', message: 'more specific rows named all its runs']
    }

    problems = global_problems + problems
    global_problems.findAll { problem -> !problem.endsWith('matched no run') }.each { problem -> extra_entries << [status: 'problem', message: problem] }
    warnings = warnings.unique()
    warnings.each { warning -> extra_entries << [status: 'warning', message: warning] }

    def columns = ['run_accession', 'experiment_accession', 'key', 'level', 'name_template', 'name', 'sample', 'status', 'message']
    def lines = (run_entries + extra_entries).collect { entry -> columns.collect { column -> (entry[column] ?: '').toString().replaceAll(/[\t\r\n]+/, ' ') }.join('\t') }
    def report = ([columns.join('\t')] + lines).join('\n') + '\n'

    return [named, report, problems.unique(), warnings]
}
