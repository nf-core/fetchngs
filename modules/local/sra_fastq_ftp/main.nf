process SRA_FASTQ_FTP {
    tag "${meta.id}"
    label 'process_single'
    label 'process_low_memory'
    label 'error_retry'

    conda "${moduleDir}/environment.yml"
    container "${workflow.containerEngine in ['singularity', 'apptainer'] && !task.ext.singularity_pull_docker_container
        ? 'https://community-cr-prod.seqera.io/docker/registry/v2/blobs/sha256/29/2938c24ccc7875ffddf253ead323193a509f0061884a05f43224bb25d9d85b12/data'
        : 'community.wave.seqera.io/library/gzip_wget:041a8ba200c3fa3f'}"

    input:
    tuple val(meta), val(fastq)

    output:
    tuple val(meta), path("*fastq.gz"), emit: fastq
    tuple val(meta), path("*md5"), emit: md5
    tuple val("${task.process}"), val('wget'), eval('wget --version | head -n 1 | sed  "s/^GNU Wget //; s/ .*\$//"'), emit: versions_wget, topic: versions

    script:
    def args = task.ext.args ?: ''
    def prefix = task.ext.prefix ?: "${meta.id}"
    if (meta.single_end) {
        """
        wget \\
            ${args} \\
            -O ${prefix}.fastq.gz \\
            ${fastq[0]}

        echo "${meta.md5_1}  ${prefix}.fastq.gz" > ${prefix}.fastq.gz.md5
        md5sum -c ${prefix}.fastq.gz.md5
        """
    }
    else {
        """
        wget \\
            ${args} \\
            -O ${prefix}_1.fastq.gz \\
            ${fastq[0]}

        echo "${meta.md5_1}  ${prefix}_1.fastq.gz" > ${prefix}_1.fastq.gz.md5
        md5sum -c ${prefix}_1.fastq.gz.md5

        wget \\
            ${args} \\
            -O ${prefix}_2.fastq.gz \\
            ${fastq[1]}

        echo "${meta.md5_2}  ${prefix}_2.fastq.gz" > ${prefix}_2.fastq.gz.md5
        md5sum -c ${prefix}_2.fastq.gz.md5
"""
    }

    stub:
    def prefix = task.ext.prefix ?: "${meta.id}"
    if (meta.single_end) {
        """
        echo | gzip > ${prefix}.fastq.gz
        touch ${prefix}.fastq.gz.md5
        """
    }
    else {
        """
        echo | gzip > ${prefix}_1.fastq.gz
        echo | gzip > ${prefix}_2.fastq.gz
        touch ${prefix}_1.fastq.gz.md5
        touch ${prefix}_2.fastq.gz.md5
        """
    }
}
