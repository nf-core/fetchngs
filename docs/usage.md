# nf-core/fetchngs: Usage

## :warning: Please read this documentation on the nf-core website: [https://nf-co.re/fetchngs/usage](https://nf-co.re/fetchngs/usage)

> _Documentation of pipeline parameters is generated automatically from the pipeline schema and can no longer be found in markdown files._

## Introduction

The pipeline has been set-up to automatically download and process the raw FastQ files from public repositories. Identifiers can be provided in a file, one-per-line via the `--input` parameter. Currently, the following types of example identifiers are supported for sequencing data:

| `SRA`        | `ENA`        | `DDBJ`       | `GEO`      |
| ------------ | ------------ | ------------ | ---------- |
| SRR11605097  | ERR4007730   | DRR171822    | GSM4432381 |
| SRX8171613   | ERX4009132   | DRX162434    | GSE147507  |
| SRS6531847   | ERS4399630   | DRS090921    |            |
| SAMN14689442 | SAMEA6638373 | SAMD00114846 |            |
| SRP256957    | ERP120836    | DRP004793    |            |
| SRA1068758   | ERA2420837   | DRA008156    |            |
| PRJNA625551  | PRJEB37513   | PRJDB4176    |            |

The pipeline infers the source of each id from its format and uses it to decide how the data is fetched, so the input file only contains the ids themselves.

### SRR / ERR / DRR ids

If `SRR`/`ERR`/`DRR` run ids are provided then these will be resolved back to their appropriate `SRX`/`ERX`/`DRX` ids to be able to merge multiple runs from the same experiment. This is conceptually the same as merging multiple libraries sequenced from the same sample.

The final sample information for all identifiers is obtained from the ENA which provides direct download links for FastQ files as well as their associated md5 sums. If download links exist, the files will be downloaded in parallel by FTP. Otherwise they are downloaded using sra-tools.

All of the sample metadata obtained from the ENA will be appended as additional columns to help you manually curate the generated samplesheet before you run the pipeline. You can customise the metadata fields that are appended to the samplesheet via the `--ena_metadata_fields` parameter. The default list of fields used by the pipeline can be found at the top of the [`bin/sra_ids_to_runinfo.py`](https://github.com/nf-core/fetchngs/blob/master/bin/sra_ids_to_runinfo.py) script within the pipeline repo. However, this pipeline requires a minimal set of fields to download FastQ files i.e. `'run_accession,experiment_accession,library_layout,fastq_ftp,fastq_md5'`. A comprehensive list of accepted metadata fields can be obtained from the [ENA API](https://www.ebi.ac.uk/ena/portal/api/returnFields?dataPortal=ena&format=tsv&result=read_run).

ENA tables are checked before use: a reply that is cut short, lacks a requested column, holds a row that is not a run or is malformed is requested again, and the pipeline stops if it stays damaged. The pipeline also stops when ENA lists an experiment of an input id without runs, for example a GEO sample that ENA has not yet mirrored from SRA, or runs that are suppressed or under controlled access; give the input as the accessions ENA lists. `--ena_metadata_fields` must include `run_accession`.

If you have a GEO accession (found in the data availability section of published papers) you can directly download a text file containing the appropriate SRA ids to pass to the pipeline:

- Search for your GEO accession on [GEO](https://www.ncbi.nlm.nih.gov/geo)
- Click `SRA Run Selector` at the bottom of the GEO accession page
- Select the desired samples in the `SRA Run Selector` and then download the `Accession List`

This downloads a text file called `SRR_Acc_List.txt` that can be directly provided to the pipeline once renamed with a .csv extension e.g. `--input SRR_Acc_List.csv`.

### PRIDE ids

[PRIDE](https://www.ebi.ac.uk/pride/) project ids (e.g. `PXD000001`) are also supported and can be mixed with sequencing ids in the same input file. For each PRIDE id, the pipeline fetches the list of files in the project with [pridepy](https://github.com/PRIDE-Archive/pridepy), including file names, categories, sizes and download links, and then downloads the files of the selected categories.

Use `--proteomics_file_categories` to choose which files to download, e.g. `--proteomics_file_categories RAW,PEAK`. The default is `RAW` (raw mass spectrometry files). Available categories are `RAW`, `PEAK`, `SEARCH`, `RESULT`, `SPECTRUM_LIBRARY`, `OTHER` and `FASTA`. SDRF files describing the experimental design are always downloaded if the project has one. If a project has no files in one of the selected categories, the pipeline prints a warning listing the categories that are available.

File categories are assigned by PRIDE when a dataset is submitted, so older projects may list files under a different category than expected, e.g. FASTA databases under `OTHER`. The category of every file can be found in `proteomics/metadata/<id>.files.json`.

`--skip_download` also applies to PRIDE ids: only the list of files is fetched and no files are downloaded. PRIDE files are always downloaded via FTP; `--download_method` and other parameters for sequencing data, such as `--ena_metadata_fields` and `--nf_core_pipeline`, are ignored for PRIDE ids. Creating a samplesheet for proteomics data is not supported yet.

### Samplesheet format

As a bonus, the columns in the auto-created samplesheet can be tailored to be accepted out-of-the-box by selected nf-core pipelines, these currently include:

- [nf-core/ampliseq](https://nf-co.re/ampliseq/usage#samplesheet-input)
- [nf-core/atacseq](https://nf-co.re/atacseq/usage#samplesheet-input)
- [nf-core/detaxizer](https://nf-co.re/detaxizer/usage#samplesheet-input)
- [nf-core/mag](https://nf-co.re/mag/usage#samplesheet-input)
- [nf-core/metatdenovo](https://nf-co.re/metatdenovo/usage#samplesheet-input)
- [nf-core/rnaseq](https://nf-co.re/rnaseq/usage#samplesheet-input)
- [nf-core/sarek](https://nf-co.re/sarek/usage/#input-sample-sheet-configurations)
- [nf-core/taxprofiler](https://nf-co.re/taxprofiler/usage#samplesheet-input)
- [nf-core/viralmetagenome](https://nf-co.re/viralmetagenome/usage#samplesheet-input)
- Illumina processing mode of [nf-core/viralrecon](https://nf-co.re/viralrecon/usage#illumina-samplesheet-format)

You can use the `--nf_core_pipeline` parameter to customise this behaviour e.g. `--nf_core_pipeline rnaseq`. More pipelines will be supported in due course as we adopt and standardise samplesheet input across nf-core. It is highly recommended that you double-check that all of the identifiers required by the downstream nf-core pipeline are accurately represented in the samplesheet. For example, the nf-core/atacseq pipeline requires a `replicate` column to be provided in it's input samplehsheet, however, public databases don't reliably hold information regarding replicates so you may need to amend these entries if your samplesheet was created by providing `--nf_core_pipeline atacseq`.

With `--nf_core_pipeline detaxizer`, each run is one row, with `sample` set to `<sample>_<run accession>`, since nf-core/detaxizer does not merge rows that share a sample name. Runs from Oxford Nanopore and PacBio (according to `instrument_platform`) go in `long_reads_fastq_1`, all others in `short_reads_fastq_1` and `short_reads_fastq_2`.

With `--nf_core_pipeline viralmetagenome`, `sample` is the run accession and `group` the experiment accession (or the `--sample_names` label, with any character other than letters, digits, `.` and `-` replaced by `-`). Run nf-core/viralmetagenome with `--merge_reads` to merge the runs of each group. nf-core/viralmetagenome expects Illumina reads, so remove Oxford Nanopore and PacBio runs from the samplesheet first.

With `--nf_core_pipeline mag`, each run is one row: `run` is the run accession and `group` the study accession (or `0` if `study_accession` is not in `--ena_metadata_fields`). Runs from Oxford Nanopore and PacBio go in `long_reads`, all others in `short_reads_1` and `short_reads_2`, with the platform taken from `instrument_platform`. The ENA does not record whether PacBio reads are HiFi or CLR, so for PacBio runs fill in `long_reads_platform` (`PACBIO_HIFI` or `PACBIO_CLR`) before running nf-core/mag.

From v1.9 of this pipeline the default `strandedness` in the output samplesheet will be set to `auto` when using `--nf_core_pipeline rnaseq`. This will only work with v3.10 onwards of nf-core/rnaseq which permits the auto-detection of strandedness during the pipeline execution. You can change this behaviour with the `--nf_core_rnaseq_strandedness` parameter which is set to `auto` by default.

### Naming samples and FastQ files

By default FastQ files are named `<experiment>_<run>` (e.g. `SRX210593_SRR633412.fastq.gz`) and the samplesheet `sample` column is the experiment accession. With `--sample_names` you can give them readable names when they are downloaded. The file is a CSV or TSV with the columns `accession`, `name` and, optionally, `sample`:

```csv title="names.csv"
accession,name,sample
GSM1053451,{run_accession}_{geo_sample}_P0-ESC-serum_{scientific_name}_{library_strategy},
SRX210594,{run_accession}_{experiment_accession}_Serum-P12-rep1_{scientific_name}_{library_strategy},
SRR633414,{run_accession}_Serum-P12-rep2_{scientific_name}_{library_strategy},
```

This names the files `SRR633412_GSM1053451_P0-ESC-serum_Mus_musculus_RNA-Seq.fastq.gz` and so on; paired-end files get the usual `_1` and `_2`, and the `.md5` files follow.

- `accession` is a run (`SRR`/`ERR`/`DRR`), experiment (`SRX`/`ERX`/`DRX`), sample (`SAMN`/`SAMEA`/`SAMD`, `SRS`/`ERS`/`DRS`, `GSM`) or study (`SRP`/`ERP`/`DRP`, `PRJNA`/`PRJEB`/`PRJDB`) accession. A row names every fetched run it matches; when several rows match a run, the most specific one wins (run, then experiment, then sample, then study). GSE ids are not keys: use a study accession or the GSMs. Accession fields that hold several `;`-separated values, as for pooled samples, are not matched. Runs that no row matches keep their default names.
- `name` and `sample` mix typed text (`A-Z`, `a-z`, `0-9`, `_`, `-`) with metadata fields in braces. Any field in `--ena_metadata_fields` can be used, plus `geo_sample`, `geo_series`, `geo_title`, `geo_organism` and `ncbi_scientific_name` (see below). `{a|b}` uses the first field that is not empty, e.g. `{scientific_name|ncbi_scientific_name}`. Values from the metadata are cleaned: every other character becomes `_`, and terms such as `not applicable` or `missing` count as empty. Typed text is never changed.
- `name` is the file name and must be unique per run, so a row that matches several runs should contain `{run_accession}`.
- `sample` is the samplesheet `sample` column. Runs that share a `sample` are merged by downstream pipelines, e.g. technical replicates sequenced on several lanes with `sample` set to `{geo_sample}_liver`. Without `sample`, runs keep their experiment accession.
- `name` and `sample` can be at most 200 characters.

Examples of `name` templates:

| Row                                                                    | Result                                                               |
| ---------------------------------------------------------------------- | -------------------------------------------------------------------- |
| `SRR633412,P0-ESC-serum`                                               | `P0-ESC-serum.fastq.gz`                                              |
| `SRX9504942,{run_accession}_PanCK-ROI009`                              | `SRR13055517_PanCK-ROI009_1.fastq.gz` for each run                   |
| `SRP017572,{run_accession}_{geo_sample}_{library_strategy}`            | every run of the study, e.g. `SRR633415_GSM1053454_RNA-Seq.fastq.gz` |
| `PRJNA560329,{collection_date}_{run_accession}` with `collection_date` | `2016-02-01_SRR9984183.fastq.gz`                                     |

`collection_date` is not a default field, so the last example needs it in `--ena_metadata_fields`, together with the required fields and every other field the templates use.

GSM rows and the `geo_*` and `ncbi_*` fields are looked up at NCBI, because the ENA's copy of GEO metadata is often incomplete: GSM rows are matched on the GSM that GEO links to each experiment, not on `sample_alias`. The lookup only runs when the file needs it, and its results are saved in `ngs/metadata/ncbi_lookup.tsv`. Its `geo_status` column is `found`, `not_in_geo`, `not_in_ncbi` (NCBI returned no record), `multiple_gsm` (GEO links the experiment to several GSMs), `link_mismatch` (the GSM's GEO record does not list the experiment) or `gsm_not_found` (NCBI names a GSM that GEO did not return).

The names are checked before any FastQ file is downloaded. Errors in the file itself stop the pipeline when it starts. Problems that need the metadata stop it before the downloads, with every problem listed in `ngs/samplesheet/sample_names_report.tsv`: an empty field, a row that matches no run, two rows of the same level for one run, two runs with the same file name, a name or `sample` longer than 200 characters, a `sample` that mixes single-end and paired-end runs or different `library_strategy` values, or, for runs whose names depend on GEO, a `geo_status` other than `found` or `not_in_geo`, or an `experiment_title` that names a GSM GEO did not return. A `sample` that groups different biosamples is reported as a warning only. A stop also ends any PRIDE downloads of the same pipeline run. To check the names first, run with `--skip_download`, which writes the samplesheet and the report without downloading anything. Running without `--sample_names` always gives the default names.

Notes:

- With `--sample_names`, downloads start once the metadata of all ids has been fetched.
- With `-resume`, only runs whose file name changes are downloaded again; runs that keep their default names, and changes to `sample` or to looked-up NCBI values, reuse the downloaded files.
- `--sample_names` is not available with `--download_method fastq-dl`, which names its files by run accession.
- With `--download_method sratools`, technical reads are named `<name>_3.fastq.gz` and so on.

### Accessions with more than 2 FastQ files

Using `SRR9320616` as an example, if we run the pipeline with default options to download via Aspera/FTP the ENA API indicates that this sample is associated with a single FastQ file:

```
run_accession	experiment_accession	sample_accession	secondary_sample_accession	study_accession	secondary_study_accession	submission_accession	run_alias	experiment_alias	sample_alias	study_alias	library_layout	library_selection	library_source	library_strategy	library_name	instrument_model	instrument_platform	base_count	read_count	tax_id	scientific_name	sample_title	experiment_title	study_title	sample_description	fastq_md5	fastq_bytes	fastq_ftp	fastq_galaxy	fastq_aspera
SRR9320616	SRX6088086	SAMN12086751	SRS4989433	PRJNA549480	SRP201778	SRA900583	GSM3895942_r1	GSM3895942	GSM3895942	GSE132901	PAIRED	cDNA	TRANSCRIPTOMIC	RNA-Seq		Illumina HiSeq 2500	ILLUMINA	11857688850	120996825	10090	Mus musculus	Old 3 Kidney	Illumina HiSeq 2500 sequencing: GSM3895942: Old 3 Kidney Mus musculus RNA-Seq	A murine aging cell atlas reveals cell identity and tissue-specific trajectories of aging	Old 3 Kidney	98c939bbae1a1fcf9624905516485b67	7763114613	ftp.sra.ebi.ac.uk/vol1/fastq/SRR932/006/SRR9320616/SRR9320616.fastq.gz	ftp.sra.ebi.ac.uk/vol1/fastq/SRR932/006/SRR9320616/SRR9320616.fastq.gz	fasp.sra.ebi.ac.uk:/vol1/fastq/SRR932/006/SRR9320616/SRR9320616.fastq.gz
```

However, this sample actually has 2 additional FastQ files that are flagged as technical and can only be obtained by running sra-tools. This is particularly important for certain preps like 10x and others using UMI barcodes.

```
$ fasterq-dump --threads 6 --split-files --include-technical SRR9320616 --outfile SRR9320616.fastq --progress

SRR9320616_1.fastq
SRR9320616_2.fastq
SRR9320616_3.fastq
```

This highlights that there is a discrepancy between the read data hosted on the ENA API and what can actually be fetched from sra-tools, where the latter seems to be the source of truth. If you anticipate that you may have more than 2 FastQ files per sample, it is recommended to use this pipeline with the `--download_method sratools` parameter.

See [issue #260](https://github.com/nf-core/fetchngs/issues/260) for more details.

### Primary options for downloading data

If the appropriate download links are available, the pipeline uses FTP by default to download FastQ files by setting the `--download_method ftp` parameter. If you are having issues and prefer to use sra-tools, Aspera, fastq-dl or the SRA mirror on AWS instead, you can set the [`--download_method`](https://nf-co.re/fetchngs/parameters#download_method) parameter to `--download_method sratools`, `--download_method aspera`, `--download_method fastq-dl` or `--download_method aws`, respectively.

If FTP fails with `--download_method fastq-dl`, pass `--extra_fastqdl_args '--protocol https'` to download via HTTPS instead.

### AWS download method

With `--download_method aws`, the pipeline downloads `.sra` files from the [SRA mirror on AWS](https://registry.opendata.aws/ncbi-sra/) and converts them to FastQ with sra-tools. The mirror contains all public SRA, ENA and DDBJ runs, but only public runs. Runs that are not on the mirror are downloaded with sra-tools instead. For controlled-access data from dbGaP, use `--download_method sratools` with `--dbgap_key`.

### Aspera download method limitations

As of aspera-cli 4.20.0, the `ascp` binary is no longer bundled with the conda package or container image. On first use, the pipeline downloads it from IBM's servers at runtime. This means `--download_method aspera` requires outbound network access from the compute node where the job runs.

On air-gapped or network-restricted HPC systems, this will fail. Use `--download_method ftp`, `--download_method sratools`, or `--download_method fastq-dl` instead.

### Downloading dbGAP data with JWT

As of v1.10.0, the SRA Toolkit used in this pipeline can be configured to access protected data from dbGAP using a [JWT cart file](https://www.ncbi.nlm.nih.gov/sra/docs/sra-dbGAP-cloud-download/) on a supported cloud computing environment (Amazon Web Services or Google Cloud Platform). The JWT cart file can be specified with `--dbgap_key /path/to/cart.jwt`.

Note that due to the way the pipeline resolves SRA IDs down to the experiment to be able to merge multiple runs, your JWT cart file must be generated for _all_ runs in an experiment. Otherwise, upon running `prefetch` and `fasterq-dump`, the pipeline will return a `403 Error` when trying to download data for other runs under an experiment that are not authenticated for with the provided JWT cart file.

Users can log into the [SRA Run Selector](https://www.ncbi.nlm.nih.gov/Traces/study/), search for the dbGAP study they have been granted access to using the phs identifier, and select all available runs to activate the `JWT Cart` button to download the file.

To test this functionality in your cloud computing environment, you can use the protected dbGAP cloud testing study with experiment accession `SRX512039`:

- On the [SRA Run Selector page for `SRX512039`](https://www.ncbi.nlm.nih.gov/Traces/study/?acc=SRX512039&o=acc_s%3Aa), select the two available runs (`SRR1219865` and `SRR1219902`) and click on `JWT Cart` to download a key file called `cart.jwt` that can be directly provided to the pipeline with `--dbgap_key cart.jwt`
- Click on `Accession List` to download a text file called `SRR_Acc_List.txt` with the SRR IDs that can be directly provided to the pipeline with `--input SRR_Acc_List.txt`

## Running the pipeline

The typical command for running the pipeline is as follows:

```bash
nextflow run nf-core/fetchngs --input ./ids.csv --outdir ./results -profile docker
```

This will launch the pipeline with the `docker` configuration profile. See below for more information about profiles.

Note that the pipeline will create the following files in your working directory:

```bash
work                # Directory containing the nextflow working files
<OUTDIR>            # Finished results in specified location (defined with --outdir)
.nextflow_log       # Log file from Nextflow
# Other nextflow hidden files, eg. history of pipeline runs and old logs.
```

If you wish to repeatedly use the same parameters for multiple runs, rather than specifying each flag in the command, you can specify these in a params file.

Pipeline settings can be provided in a `yaml` or `json` file via `-params-file <file>`.

> [!WARNING]
> Do not use `-c <file>` to specify parameters as this will result in errors. Custom config files specified with `-c` must only be used for [tuning process resource specifications](https://nf-co.re/docs/running/run-pipelines#configuring-pipelines), other infrastructural tweaks (such as output directories), or module arguments (args).

The above pipeline run specified with a params file in yaml format:

```bash
nextflow run nf-core/fetchngs -profile docker -params-file params.yaml
```

with:

```yaml title="params.yaml"
input: './ids.csv'
outdir: './results/'
<...>
```

You can also generate such `YAML`/`JSON` files via [nf-core/launch](https://nf-co.re/launch).

### Updating the pipeline

When you run the above command, Nextflow automatically pulls the pipeline code from GitHub and stores it as a cached version. When running the pipeline after this, it will always use the cached version if available - even if the pipeline has been updated since. To make sure that you're running the latest version of the pipeline, make sure that you regularly update the cached version of the pipeline:

```bash
nextflow pull nf-core/fetchngs
```

### Reproducibility

It is a good idea to specify the pipeline version when running the pipeline on your data. This ensures that a specific version of the pipeline code and software are used when you run your pipeline. If you keep using the same tag, you'll be running the same version of the pipeline, even if there have been changes to the code since.

First, go to the [nf-core/fetchngs releases page](https://github.com/nf-core/fetchngs/releases) and find the latest pipeline version - numeric only (eg. `1.3.1`). Then specify this when running the pipeline with `-r` (one hyphen) - eg. `-r 1.3.1`. Of course, you can switch to another version by changing the number after the `-r` flag.

This version number will be logged in reports when you run the pipeline, so that you'll know what you used when you look back in the future.

To further assist in reproducibility, you can use share and reuse [parameter files](#running-the-pipeline) to repeat pipeline runs with the same settings without having to write out a command with every single parameter.

> [!TIP]
> If you wish to share such profile (such as upload as supplementary material for academic publications), make sure to NOT include cluster specific paths to files, nor institutional specific profiles.

## Core Nextflow arguments

> [!NOTE]
> These options are part of Nextflow and use a _single_ hyphen (pipeline parameters use a double-hyphen)

### `-profile`

Use this parameter to choose a configuration profile. Profiles can give configuration presets for different compute environments.

Several generic profiles are bundled with the pipeline which instruct the pipeline to use software packaged using different methods (Docker, Singularity, Podman, Shifter, Charliecloud, Apptainer, Conda) - see below.

> [!IMPORTANT]
> We highly recommend the use of Docker or Singularity containers for full pipeline reproducibility, however when this is not possible, Conda is also supported.

The pipeline also dynamically loads configurations from [https://github.com/nf-core/configs](https://github.com/nf-core/configs) when it runs, making multiple config profiles for various institutional clusters available at run time. For more information and to check if your system is supported, please see the [nf-core/configs documentation](https://github.com/nf-core/configs#documentation).

Note that multiple profiles can be loaded, for example: `-profile test,docker` - the order of arguments is important!
They are loaded in sequence, so later profiles can overwrite earlier profiles.

If `-profile` is not specified, the pipeline will run locally and expect all software to be installed and available on the `PATH`. This is _not_ recommended, since it can lead to different results on different machines dependent on the computer environment.

- `test`
  - A profile with a complete configuration for automated testing
  - Includes links to test data so needs no other parameters
- `docker`
  - A generic configuration profile to be used with [Docker](https://docker.com/)
- `singularity`
  - A generic configuration profile to be used with [Singularity](https://sylabs.io/docs/)
- `podman`
  - A generic configuration profile to be used with [Podman](https://podman.io/)
- `shifter`
  - A generic configuration profile to be used with [Shifter](https://nersc.gitlab.io/development/shifter/how-to-use/)
- `charliecloud`
  - A generic configuration profile to be used with [Charliecloud](https://charliecloud.io/)
- `apptainer`
  - A generic configuration profile to be used with [Apptainer](https://apptainer.org/)
- `wave`
  - A generic configuration profile to enable [Wave](https://seqera.io/wave/) containers. Use together with one of the above (requires Nextflow `24.03.0-edge` or later).
- `conda`
  - A generic configuration profile to be used with [Conda](https://conda.io/docs/). Please only use Conda as a last resort i.e. when it's not possible to run the pipeline with Docker, Singularity, Podman, Shifter, Charliecloud, or Apptainer.

### `-resume`

Specify this when restarting a pipeline. Nextflow will use cached results from any pipeline steps where the inputs are the same, continuing from where it got to previously. For input to be considered the same, not only the names must be identical but the files' contents as well. For more info about this parameter, see [this blog post](https://www.nextflow.io/blog/2019/demystifying-nextflow-resume.html).

You can also supply a run name to resume a specific run: `-resume [run-name]`. Use the `nextflow log` command to show previous run names.

### `-c`

Specify the path to a specific config file (this is a core Nextflow command). See the [nf-core website documentation](https://nf-co.re/usage/configuration) for more information.

## Custom configuration

### Resource requests

Whilst the default requirements set within the pipeline will hopefully work for most people and with most input data, you may find that you want to customise the compute resources that the pipeline requests. Each step in the pipeline has a default set of requirements for number of CPUs, memory and time. For most of the pipeline steps, if the job exits with any of the error codes specified [here](https://github.com/nf-core/rnaseq/blob/4c27ef5610c87db00c3c5a3eed10b1d161abf575/conf/base.config#L18) it will automatically be resubmitted with higher resources request (2 x original, then 3 x original). If it still fails after the third attempt then the pipeline execution is stopped.

To change the resource requests, please see the [max resources](https://nf-co.re/docs/running/configuration/nextflow-for-your-system#set-max-resources) and [customise process resources](https://nf-co.re/docs/running/configuration/nextflow-for-your-system#customize-process-resources) section of the nf-core website.

### Custom Containers

In some cases, you may wish to change the container or conda environment used by a pipeline steps for a particular tool. By default, nf-core pipelines use containers and software from the [biocontainers](https://biocontainers.pro/) or [bioconda](https://bioconda.github.io/) projects. However, in some cases the pipeline specified version maybe out of date.

To use a different container from the default container or conda environment specified in a pipeline, please see the [updating tool versions](https://nf-co.re/docs/running/configuration/nextflow-for-your-system#update-tool-versions) section of the nf-core website.

### Custom Tool Arguments

A pipeline might not always support every possible argument or option of a particular tool used in pipeline. Fortunately, nf-core pipelines provide some freedom to users to insert additional parameters that the pipeline does not include by default.

To learn how to provide additional arguments to a particular tool of the pipeline, please see the [customising tool arguments](https://nf-co.re/docs/running/configuration/nextflow-for-your-system#modifying-tool-arguments) section of the nf-core website.

### nf-core/configs

In most cases, you will only need to create a custom config as a one-off but if you and others within your organisation are likely to be running nf-core pipelines regularly and need to use the same settings regularly it may be a good idea to request that your custom config file is uploaded to the `nf-core/configs` git repository. Before you do this please can you test that the config file works with your pipeline of choice using the `-c` parameter. You can then create a pull request to the `nf-core/configs` repository with the addition of your config file, associated documentation file (see examples in [`nf-core/configs/docs`](https://github.com/nf-core/configs/tree/master/docs)), and amending [`nfcore_custom.config`](https://github.com/nf-core/configs/blob/master/nfcore_custom.config) to include your custom profile.

See the main [Nextflow documentation](https://www.nextflow.io/docs/latest/config.html) for more information about creating your own configuration files.

If you have any questions or issues please send us a message on [Slack](https://nf-co.re/join/slack) on the [`#configs` channel](https://nfcore.slack.com/channels/configs).

## Running in the background

Nextflow handles job submissions and supervises the running jobs. The Nextflow process must run until the pipeline is finished.

The Nextflow `-bg` flag launches Nextflow in the background, detached from your terminal so that the workflow does not stop if you log out of your session. The logs are saved to a file.

Alternatively, you can use `screen` / `tmux` or similar tool to create a detached session which you can log back into at a later time.
Some HPC setups also allow you to run nextflow within a cluster job submitted your job scheduler (from where it submits more jobs).

## Nextflow memory requirements

In some cases, the Nextflow Java virtual machines can start to request a large amount of memory.
We recommend adding the following line to your environment to limit this (typically in `~/.bashrc` or `~./bash_profile`):

```bash
NXF_OPTS='-Xms1g -Xmx4g'
```
