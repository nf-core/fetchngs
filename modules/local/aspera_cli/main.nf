process ASPERA_CLI {
    tag "${meta.id}"
    label 'process_medium'

    conda "${moduleDir}/environment.yml"

    container "${workflow.containerEngine in ['singularity', 'apptainer'] && !task.ext.singularity_pull_docker_container
        ? 'https://depot.galaxyproject.org/singularity/aspera-cli:4.28.0--hdfd78af_0'
        : 'biocontainers/aspera-cli:4.28.0--hdfd78af_0'}"

    input:
    tuple val(meta), val(fastq)
    val user

    output:
    tuple val(meta), path("*fastq.gz"), emit: fastq
    tuple val(meta), path("*md5"), emit: md5
    tuple val("${task.process}"), val('aspera_cli'), eval('gem list aspera-cli | grep -o "[0-9][0-9.]*"'), emit: versions_aspera_cli, topic: versions

    script:
    def args = task.ext.args ?: ''
    def prefix = task.ext.prefix ?: "${meta.id}"
    if (meta.single_end) {
        """
        export GEM_HOME="\${GEM_HOME:-/usr/local/share/rubygems}"
        if [ ! -w "\${HOME:-/}" ]; then
            export HOME=\$(mktemp -d)
        fi
        if [ ! -d "\${HOME}/.aspera/sdk" ]; then
            ascli conf ascp install 1>&2
        fi
        ASCP=\$(find "\${HOME}/.aspera/sdk" -name ascp -type f -print -quit)
        [ -n "\$ASCP" ] || { echo "ascp not found under \${HOME}/.aspera/sdk" >&2; exit 1; }
        BYPASS_KEY="\$(dirname "\$ASCP")/aspera_bypass_rsa.pem"
        [ -f "\$BYPASS_KEY" ] || { echo "Bypass key not found: \$BYPASS_KEY" >&2; exit 1; }

        "\$ASCP" \\
            ${args} \\
            -i "\$BYPASS_KEY" \\
            ${user}@${fastq[0]} \\
            ${prefix}.fastq.gz

        echo "${meta.md5_1}  ${prefix}.fastq.gz" > ${prefix}.fastq.gz.md5
        md5sum -c ${prefix}.fastq.gz.md5
        """
    }
    else {
        """
        export GEM_HOME="\${GEM_HOME:-/usr/local/share/rubygems}"
        if [ ! -w "\${HOME:-/}" ]; then
            export HOME=\$(mktemp -d)
        fi
        if [ ! -d "\${HOME}/.aspera/sdk" ]; then
            ascli conf ascp install 1>&2
        fi
        ASCP=\$(find "\${HOME}/.aspera/sdk" -name ascp -type f -print -quit)
        [ -n "\$ASCP" ] || { echo "ascp not found under \${HOME}/.aspera/sdk" >&2; exit 1; }
        BYPASS_KEY="\$(dirname "\$ASCP")/aspera_bypass_rsa.pem"
        [ -f "\$BYPASS_KEY" ] || { echo "Bypass key not found: \$BYPASS_KEY" >&2; exit 1; }

        "\$ASCP" \\
            ${args} \\
            -i "\$BYPASS_KEY" \\
            ${user}@${fastq[0]} \\
            ${prefix}_1.fastq.gz

        echo "${meta.md5_1}  ${prefix}_1.fastq.gz" > ${prefix}_1.fastq.gz.md5
        md5sum -c ${prefix}_1.fastq.gz.md5

        "\$ASCP" \\
            ${args} \\
            -i "\$BYPASS_KEY" \\
            ${user}@${fastq[1]} \\
            ${prefix}_2.fastq.gz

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
