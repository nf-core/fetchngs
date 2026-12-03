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

    if (!skip_fastq_download) {

        ch_sra_reads = ch_sra_metadata.branch { meta ->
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
    }

    emit:
    metadata = ch_sra_metadata // channel: [ val(meta) ] metadata of each run
}
