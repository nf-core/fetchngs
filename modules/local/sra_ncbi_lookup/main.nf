process SRA_NCBI_LOOKUP {
    tag "${runs.size()} runs"
    label 'process_single'
    label 'error_retry'

    conda "${moduleDir}/environment.yml"
    container "${workflow.containerEngine in ['singularity', 'apptainer'] && !task.ext.singularity_pull_docker_container
        ? 'https://depot.galaxyproject.org/singularity/python:3.13.7'
        : 'quay.io/biocontainers/python:3.13.7'}"

    input:
    val runs

    output:
    path "ncbi_lookup.tsv", emit: tsv
    tuple val("${task.process}"), val('python'), eval('python --version | sed "s/Python //g"'), emit: versions_python, topic: versions

    script:
    def bad = runs.findAll { run -> !(run.join('_') ==~ /[A-Za-z0-9_]+/) }
    if (bad) {
        error("Unexpected run or experiment accessions: ${bad}")
    }
    def accessions = runs.collect { run -> "${run[0]} ${run[1]}" }.join(' ')
    """
    printf 'run_accession\\texperiment_accession\\n' > runs.tsv
    printf '%s\\t%s\\n' ${accessions} >> runs.tsv

    sra_ncbi_lookup.py \\
        runs.tsv \\
        ncbi_lookup.tsv
    """

    stub:
    def stub_accessions = runs.collect { run -> "${run[0]} ${run[1]}" }.join(' ')
    """
    sra_ncbi_lookup.py --self-test
    printf 'run_accession\\texperiment_accession\\tgeo_status\\tgeo_sample\\tgeo_series\\tgeo_title\\tgeo_organism\\tncbi_scientific_name\\n' > ncbi_lookup.tsv
    printf '%s\\t%s\\tfound\\tstub\\tstub\\tstub\\tstub\\tstub\\n' ${stub_accessions} >> ncbi_lookup.tsv
    """
}
