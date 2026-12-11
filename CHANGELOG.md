# nf-core/fetchngs: Changelog

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/)
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## dev

### Enhancements & fixes

- [PR #440](https://github.com/nf-core/fetchngs/pull/440) - Back to dev (by @vagkaratzas)

## [[2.0.0](https://github.com/nf-core/fetchngs/releases/tag/2.0.0)] - 2026-12-11

### Credits

Special thanks to the following for their contributions to the release:

- [Alexander Peltzer](https://github.com/apeltzer)
- [Cameron Lloyd](https://github.com/camlloyd)
- [Daniel Lundin](https://github.com/erikrikarddaniel)
- [Daniel Straub](https://github.com/d4straub)
- [Evangelos Karatzas](https://github.com/vagkaratzas)
- [Famke Bäuerle](https://github.com/famosab)
- [Felix Krueger](https://github.com/FelixKrueger)
- [Filipe Tessaro](https://github.com/filipetessaro)
- [Marvin B.](https://github.com/bymarvin)
- [Matthias Hörtenhuber](https://github.com/mashehu)
- [Maxime Ulysse Garcia](https://github.com/maxulysse)
- [Moray Smith](https://github.com/SwiftSeal)
- [Tabea Attig](https://github.com/Tabea01)

Thank you to everyone else that has contributed by reporting bugs, enhancements or in any other way, shape or form.

### :warning: Major enhancements

- Proteomics data: PRIDE project ids (`PXD...`) are now accepted as input. fetchngs fetches their file metadata and downloads their files, published under `proteomics/`.
- SRA outputs have moved under `ngs/`: `fastq/`, `metadata/`, `samplesheet/` and `custom/` are now `ngs/fastq/`, `ngs/metadata/`, `ngs/samplesheet/` and `ngs/custom/`. Update any downstream step that reads these paths, e.g. `ngs/samplesheet/samplesheet.csv`.
- `--skip_fastq_download` has been renamed to `--skip_download`, because it also skips the download of PRIDE files.
- `--nf_core_pipeline mag` now writes the columns nf-core/mag 5.x reads: `sample,run,group,short_reads_1,short_reads_2,short_reads_platform,long_reads,long_reads_platform`, instead of `fastq_1` and `fastq_2`.
- `--ena_metadata_fields` must include `run_accession`, and an id with an experiment that ENA lists without runs now stops the pipeline instead of being dropped.

### Enhancements & fixes

- [PR #400](https://github.com/nf-core/fetchngs/pull/400) - Back to dev (by @maxulysse)
- [PR #402](https://github.com/nf-core/fetchngs/pull/402) - Render metro map with nf-metro 2.1.0 (by @camlloyd)
- [PR #403](https://github.com/nf-core/fetchngs/pull/403) - Replace removed `cgi` module in `sra_ids_to_runinfo.py` and update `SRA_IDS_TO_RUNINFO` to Python 3.13.7 (by @bymarvin)
- [PR #408](https://github.com/nf-core/fetchngs/pull/408) - Move module configs into `conf/modules.config` and respect `publish_dir_mode` for `FASTQDL` outputs (by @Tabea01)
- [PR #409](https://github.com/nf-core/fetchngs/pull/409) - Move SRA download steps into a `SRA_FETCH_FASTQ` subworkflow (by @Tabea01)
- [PR #410](https://github.com/nf-core/fetchngs/pull/410) - Route input ids to a subworkflow by their source, defined in `assets/schema_input.json` (by @Tabea01)
- [PR #411](https://github.com/nf-core/fetchngs/pull/411) - Request 1 CPU and 1 GB for `SRA_FASTQ_FTP` instead of 2 CPUs and 12 GB, so the pipeline runs on machines with less than 12 GB of memory ([#407](https://github.com/nf-core/fetchngs/issues/407)) (by @filipetessaro)
- [PR #412](https://github.com/nf-core/fetchngs/pull/412) - Template update for nf-core/tools v4.2.1 (by @maxulysse)
- [PR #415](https://github.com/nf-core/fetchngs/pull/415) - Add option to pass extra arguments to fastq-dl via `extra_fastqdl_args` (by @SwiftSeal)
- [PR #417](https://github.com/nf-core/fetchngs/pull/417) - Publish SRA outputs under `ngs/`: `fastq/`, `metadata/`, `samplesheet/` and `custom/` have moved to `ngs/fastq/`, `ngs/metadata/`, `ngs/samplesheet/` and `ngs/custom/`. (by @Tabea01)
- [PR #418](https://github.com/nf-core/fetchngs/pull/418) - Update aspera-cli to 4.28.0 (by @Tabea01)
- [PR #419](https://github.com/nf-core/fetchngs/pull/419) - Template update for nf-core/tools v4.2.2 (by @maxulysse)
- [PR #421](https://github.com/nf-core/fetchngs/pull/421) - Fetch file metadata for PRIDE ids, published under `proteomics/metadata/` (by @Tabea01)
- [PR #422](https://github.com/nf-core/fetchngs/pull/422) - Download files of PRIDE projects (by @Tabea01)
- [PR #426](https://github.com/nf-core/fetchngs/pull/426) - `--nf_core_pipeline mag` writes the columns nf-core/mag 5.x reads: `run`, `group` (the study accession), `short_reads_1/2` and `short_reads_platform` from `instrument_platform`; Oxford Nanopore and PacBio runs go in `long_reads` ([#401](https://github.com/nf-core/fetchngs/issues/401)) (by @vagkaratzas)
- [PR #427](https://github.com/nf-core/fetchngs/pull/427) - Add `--download_method aws` to download SRA runs from the SRA mirror on AWS ([#354](https://github.com/nf-core/fetchngs/issues/354)) (by @Tabea01)
- [PR #428](https://github.com/nf-core/fetchngs/pull/428) - The `--input` error message says the file holds one identifier per line, with no header or other columns ([#420](https://github.com/nf-core/fetchngs/issues/420)) (by @vagkaratzas)
- [PR #430](https://github.com/nf-core/fetchngs/pull/430) - Add `--sample_names` to name downloaded FastQ files and samplesheet samples from a CSV of accessions and name templates, looking up GSMs in NCBI GEO ([#425](https://github.com/nf-core/fetchngs/issues/425)) (by @FelixKrueger)
- [PR #431](https://github.com/nf-core/fetchngs/pull/431) - `SRA_IDS_TO_RUNINFO` retries truncated or empty ENA replies and then fails, so an id with an experiment that ENA lists without runs now stops the pipeline instead of losing it, and `--ena_metadata_fields` must include `run_accession` (by @FelixKrueger)
- [PR #432](https://github.com/nf-core/fetchngs/pull/432) - Add `detaxizer` and `viralmetagenome` to `--nf_core_pipeline`: `detaxizer` writes one row per run (`sample` is `<sample>_<run>`) with `short_reads_fastq_1/2` and `long_reads_fastq_1` (Oxford Nanopore and PacBio runs), `viralmetagenome` the run accession as `sample` and the experiment (or `--sample_names` label) as `group`, so `--merge_reads` merges the runs ([#424](https://github.com/nf-core/fetchngs/issues/424)) (by @vagkaratzas)
- [PR #433](https://github.com/nf-core/fetchngs/pull/433) - Update nf-core modules and subworkflows: `fastqdl`, `pridepy/downloadfile`, `sratools/prefetch`, `custom/sratoolsncbisettings` and `fastq_download_prefetch_fasterqdump_sratools` (by @Tabea01)
- [PR #434](https://github.com/nf-core/fetchngs/pull/434) - `SRA_IDS_TO_RUNINFO` requests an ENA reply without runs at most twice, and `docs/usage.md` describes its reply checks (by @FelixKrueger)
- [PR #436](https://github.com/nf-core/fetchngs/pull/436) - Rename `--skip_fastq_download` to `--skip_download`, because it also skips the download of PRIDE files ([#423](https://github.com/nf-core/fetchngs/issues/423)) (by @Tabea01)
- [PR #437](https://github.com/nf-core/fetchngs/pull/437) - Update nf-core module `custom/sratoolsncbisettings`: its template no longer runs the unreachable `prefetch` and `fasterq-dump` settings checks (by @vagkaratzas)

### Software dependencies

| Dependency                      | Old version | New version |
| ------------------------------- | ----------- | ----------- |
| `aspera-cli`                    | 4.20.0      | 4.28.0      |
| `pridepy`                       |             | 0.0.16      |
| `python` (`SRA_IDS_TO_RUNINFO`) | 3.9.5       | 3.13.7      |

> **NB:** Dependency has been **updated** if both old and new version information is present.
>
> **NB:** Dependency has been **added** if just the new version information is present.
>
> **NB:** Dependency has been **removed** if new version information isn't present.

### Plugins

| Dependency | Old version | New version |
| ---------- | ----------- | ----------- |
| nft-utils  | 1.0.0       | 1.2.1       |

### Modules / Subworkflows

| Dependency | Old name | New name               |
| ---------- | -------- | ---------------------- |
| Modules    |          | `pridepy/downloadfile` |

### Parameters

| Old parameter           | New parameter                  |
| ----------------------- | ------------------------------ |
| `--skip_fastq_download` | `--skip_download`              |
|                         | `--extra_fastqdl_args`         |
|                         | `--proteomics_file_categories` |
|                         | `--sample_names`               |

> **NB:** Parameter has been **updated** if both old and new parameter information is present.
> **NB:** Parameter has been **added** if just the new parameter information is present.
> **NB:** Parameter has been **removed** if new parameter information isn't present.

## [[1.13.0](https://github.com/nf-core/fetchngs/releases/tag/1.13.0)] - 2026-09-15

### Credits

Special thanks to the following for their contributions to the release:

- [Adam Talbot](https://github.com/adamrtalbot)
- [Adrian Janucik](https://github.com/ajandria)
- [Cameron Lloyd](https://github.com/camlloyd)
- [Harshil Patel](https://github.com/drpatelh)
- [Maxime Borry](https://github.com/maxibor)
- [Maxime Ulysse Garcia](https://github.com/maxulysse)
- [Sebastian Uhrig](https://github.com/suhrig)
- [Tabea Attig](https://github.com/Tabea01)
- [Venkat Malladi](https://github.com/vsmalladi)

Thank you to everyone else that has contributed by reporting bugs, enhancements or in any other way, shape or form.

### Enhancements & fixes

- [PR #299](https://github.com/nf-core/fetchngs/pull/299) - Template update for nf-core/tools v2.13.1
- [PR #300](https://github.com/nf-core/fetchngs/pull/300) - Use file paths instead of tags for testing matrix, should make matrices more efficient
- [PR #303](https://github.com/nf-core/fetchngs/pull/303) - Update wget container for SRA_FASTQ_FTP from 1.20.1 to 1.21.4
- [PR #305](https://github.com/nf-core/fetchngs/pull/305) - Update module sratools/prefetch for reliable download integrity check
- [PR #316](https://github.com/nf-core/fetchngs/pull/316) - Use nf-core/setup-nf-test to install nf-test from cache during CI/CD
- [PR #320](https://github.com/nf-core/fetchngs/pull/320) - Refactor workflow tests
- [PR #320](https://github.com/nf-core/fetchngs/pull/320) - Update module multiqc_mappings_config and sratools/prefetch for TES compliance
- [PR #323](https://github.com/nf-core/fetchngs/pull/323) - Template update for nf-core/tools v3.0.2
- [PR #325](https://github.com/nf-core/fetchngs/pull/325) - Add wget wait time for retries
- [PR #333](https://github.com/nf-core/fetchngs/pull/333) - Add logo
- [PR #353](https://github.com/nf-core/fetchngs/pull/353) - Add fastq-dl as download method
- [PR #365](https://github.com/nf-core/fetchngs/pull/365) - Template update for nf-core/tools v3.5.2, including topic channels for version reporting
- [PR #366](https://github.com/nf-core/fetchngs/pull/366) - Template update for nf-core/tools v4.0.2
- [PR #368](https://github.com/nf-core/fetchngs/pull/368) - Add stub blocks to all local modules
- [PR #370](https://github.com/nf-core/fetchngs/pull/370) - Template update for nf-core/tools v4.0.3
- [PR #378](https://github.com/nf-core/fetchngs/pull/378) - Add AGENTS.md for nf-core agent instructions
- [PR #378](https://github.com/nf-core/fetchngs/pull/378) - Add meta.yml and environment.yml for local modules
- [PR #378](https://github.com/nf-core/fetchngs/pull/378) - Follow Nextflow strict syntax conventions
- [PR #378](https://github.com/nf-core/fetchngs/pull/378) - Remove unused untar module
- [PR #378](https://github.com/nf-core/fetchngs/pull/378) - Update nf-core modules and subworkflows
- [PR #379](https://github.com/nf-core/fetchngs/pull/379) - Replace SRA_TO_SAMPLESHEET process with CHANNEL_SRA_CREATE_CSV subworkflow using channel manipulation
- [PR #379](https://github.com/nf-core/fetchngs/pull/379) - Strict syntax improvements
- [PR #380](https://github.com/nf-core/fetchngs/pull/380) - Use Seqera Wave container for wget to fix DNS resolution issues (#373)
- [PR #381](https://github.com/nf-core/fetchngs/pull/381) - Quote ena_metadata_fields and strip spaces to prevent word-splitting (#374)
- [PR #382](https://github.com/nf-core/fetchngs/pull/382) - Use csv.reader to fix stray quote and comma handling in multiqc_mappings_config (#375)
- [PR #383](https://github.com/nf-core/fetchngs/pull/383) - Add ampliseq pipeline support
- [PR #384](https://github.com/nf-core/fetchngs/pull/384) - Add mag pipeline support
- [PR #385](https://github.com/nf-core/fetchngs/pull/385) - Add nf-core-utils plugin, replacing utils subworkflows
- [PR #385](https://github.com/nf-core/fetchngs/pull/385) - Update nf-schema and nf-test plugins
- [PR #385](https://github.com/nf-core/fetchngs/pull/385) - Simplify topic version handling
- [PR #386](https://github.com/nf-core/fetchngs/pull/386) - Template update for nf-core/tools v4.1.0
- [PR #387](https://github.com/nf-core/fetchngs/pull/387) - Add metatdenovo pipeline support
- [PR #388](https://github.com/nf-core/fetchngs/pull/388) - Render metro map with nf-metro 2.0.0
- [PR #389](https://github.com/nf-core/fetchngs/pull/389) - Update CHANGELOG
- [PR #391](https://github.com/nf-core/fetchngs/pull/391) - Update supported nf-core pipelines
- [PR #392](https://github.com/nf-core/fetchngs/pull/392) - Add sarek pipeline support
- [PR #393](https://github.com/nf-core/fetchngs/pull/393) - Use transparent background for metro map
- [PR #394](https://github.com/nf-core/fetchngs/pull/394) - Prepare release 1.13.0
- [PR #395](https://github.com/nf-core/fetchngs/pull/395) - Update fastqdl module to 4.0.1
- [PR #397](https://github.com/nf-core/fetchngs/pull/397) - Fix aspera_cli GEM_HOME for Singularity containers
- [PR #397](https://github.com/nf-core/fetchngs/pull/397) - Fix sra_fastq_ftp missing gzip dependency for stub tests
- [PR #398](https://github.com/nf-core/fetchngs/pull/398) - Remove cloudtest.yml workflow
- [PR #398](https://github.com/nf-core/fetchngs/pull/398) - Document aspera-cli 4.20.0 network access requirement
- [PR #399](https://github.com/nf-core/fetchngs/pull/399) - Add `manifest.diagram` to `nextflow.config`

### Software dependencies

| Dependency | Old version | New version |
| ---------- | ----------- | ----------- |
| `fastq-dl` |             | 4.0.1       |
| `pigz`     | 2.6         | 2.8         |
| `sratools` | 2.11.0      | 3.2.1       |
| `wget`     | 1.20.1      | 1.25.0      |

### Plugins

| Dependency    | Old version | New version |
| ------------- | ----------- | ----------- |
| nf-core-utils |             | 0.5.0       |
| nf-schema     | 2.5.1       | 2.7.3       |
| nft-bam       | 0.4.0       |             |
| nft-utils     | 0.0.9       | 1.0.0       |

### Modules / Subworkflows

| Dependency   | Old name                | New name |
| ------------ | ----------------------- | -------- |
| Subworkflows | utils_nextflow_pipeline |          |
| Subworkflows | utils_nfcore_pipeline   |          |
| Subworkflows | utils_nfschema_plugin   |          |

## [[1.12.0](https://github.com/nf-core/fetchngs/releases/tag/1.12.0)] - 2024-02-29

### :warning: Major enhancements

- The Aspera CLI was recently added to [Bioconda](https://anaconda.org/bioconda/aspera-cli) and we have added it as another way of downloading FastQ files in addition to the existing FTP and sra-tools support. In our limited benchmarks on all public Clouds we found ~50% speed-up in download times compared to FTP! FTP downloads will still be the default download method (i.e. `--download_method ftp`) but you can choose to use sra-tools or Aspera using `--download_method sratools` or `--download_method aspera`, respectively. We would love to have your feedback!
- The `--force_sratools_download` parameter has been deprecated in favour of using `--download_method <method>` to explicitly specify the download method; available options are `ftp`, `sratools` or `aspera`.
- Support for Synapse ids has been dropped in this release. We haven't had any feedback from users whether it is being used or not. Users can run earlier versions of the pipeline if required.
- We have significantly refactored and standardised the way we are using nf-test within this pipeline. This pipeline is now the current, best-practice implementation for nf-test usage on nf-core. We required a number of features to be added to nf-test and a huge shoutout to [Lukas Forer](https://github.com/lukfor) for entertaining our requests and implementing them within upstream :heart:!

### Credits

Special thanks to the following for their contributions to the release:

- [Adam Talbot](https://github.com/adamrtalbot)
- [Alexandru Mizeranschi](https://github.com/nicolae06)
- [Alexander Blaessle](https://github.com/alexblaessle)
- [Lukas Forer](https://github.com/lukfor)
- [Matt Niederhuber](https://github.com/mniederhuber)
- [Maxime Garcia](https://github.com/maxulysse)
- [Sateesh Peri](https://github.com/sateeshperi)
- [Sebastian Uhrig](https://github.com/suhrig)
- [Venkat Malladi](https://github.com/vsmalladi)

Thank you to everyone else that has contributed by reporting bugs, enhancements or in any other way, shape or form.

### Enhancements & fixes

- [PR #238](https://github.com/nf-core/fetchngs/pull/238) - Resolved bug when prefetching large studies ([#236](https://github.com/nf-core/fetchngs/issues/236))
- [PR #241](https://github.com/nf-core/fetchngs/pull/241) - Use wget instead of curl to download files from FTP ([#169](https://github.com/nf-core/fetchngs/issues/169), [#194](https://github.com/nf-core/fetchngs/issues/194))
- [PR #242](https://github.com/nf-core/fetchngs/pull/242) - Template update for nf-core/tools v2.11
- [PR #243](https://github.com/nf-core/fetchngs/pull/243) - Fixes for [PR #238](https://github.com/nf-core/fetchngs/pull/238)
- [PR #245](https://github.com/nf-core/fetchngs/pull/246) - Refactor nf-test CI and test and other pre-release fixes ([#233](https://github.com/nf-core/fetchngs/issues/233))
- [PR #246](https://github.com/nf-core/fetchngs/pull/246) - Handle dark/light mode for logo in GitHub README properly
- [PR #248](https://github.com/nf-core/fetchngs/pull/248) - Update pipeline level test data path to use mirror on s3
- [PR #249](https://github.com/nf-core/fetchngs/pull/249) - Update modules which includes absolute paths for test data, making module level test compatible within the pipeline.
- [PR #253](https://github.com/nf-core/fetchngs/pull/253) - Add implicit tags in nf-test files for simpler testing strategy
- [PR #257](https://github.com/nf-core/fetchngs/pull/257) - Template update for nf-core/tools v2.12
- [PR #258](https://github.com/nf-core/fetchngs/pull/258) - Fixes for [PR #253](https://github.com/nf-core/fetchngs/pull/253)
- [PR #259](https://github.com/nf-core/fetchngs/pull/259) - Add Aspera CLI download support to pipeline ([#68](https://github.com/nf-core/fetchngs/issues/68))
- [PR #261](https://github.com/nf-core/fetchngs/pull/261) - Revert sratools fasterqdump version ([#221](https://github.com/nf-core/fetchngs/issues/221))
- [PR #262](https://github.com/nf-core/fetchngs/pull/262) - Use nf-test version v0.8.4 and remove implicit tags
- [PR #263](https://github.com/nf-core/fetchngs/pull/263) - Refine tags used for workflows
- [PR #264](https://github.com/nf-core/fetchngs/pull/264) - Remove synapse workflow from pipeline
- [PR #265](https://github.com/nf-core/fetchngs/pull/265) - Use "+" syntax for profiles to accumulate profiles in nf-test
- [PR #266](https://github.com/nf-core/fetchngs/pull/266) - Make .gitignore match template
- [PR #268](https://github.com/nf-core/fetchngs/pull/268) - Add mermaid diagram
- [PR #273](https://github.com/nf-core/fetchngs/pull/273) - Update utility subworkflows
- [PR #283](https://github.com/nf-core/fetchngs/pull/283) - Template update for nf-core/tools v2.13
- [PR #288](https://github.com/nf-core/fetchngs/pull/288) - Update Github Action to run full-sized test for all 3 download methods
- [PR #290](https://github.com/nf-core/fetchngs/pull/290) - Remove mentions of deprecated Synapse functionality in pipeline
- [PR #294](https://github.com/nf-core/fetchngs/pull/294) - Replace mermaid diagram with subway map
- [PR #295](https://github.com/nf-core/fetchngs/pull/295) - Be less stringent with test expectations for CI
- [PR #296](https://github.com/nf-core/fetchngs/pull/296) - Remove params.outdir from tests where required and update snapshots
- [PR #298](https://github.com/nf-core/fetchngs/pull/298) - `export CONDA_PREFIX` into container when using Singularity and Apptainer

### Software dependencies

| Dependency | Old version | New version |
| ---------- | ----------- | ----------- |
| `wget`     |             | 1.20.1      |

> **NB:** Dependency has been **updated** if both old and new version information is present.
>
> **NB:** Dependency has been **added** if just the new version information is present.
>
> **NB:** Dependency has been **removed** if new version information isn't present.

### Parameters

| Old parameter               | New parameter       |
| --------------------------- | ------------------- |
|                             | `--download_method` |
| `--input_type`              |                     |
| `--force_sratools_download` |                     |
| `--synapse_config`          |                     |

> **NB:** Parameter has been **updated** if both old and new parameter information is present.
> **NB:** Parameter has been **added** if just the new parameter information is present.
> **NB:** Parameter has been **removed** if new parameter information isn't present.

## [[1.11.0](https://github.com/nf-core/fetchngs/releases/tag/1.11.0)] - 2023-10-18

### Credits

Special thanks to the following for their contributions to the release:

- [Adam Talbot](https://github.com/adamrtalbot)
- [Edmund Miller](https://github.com/edmundmiller)
- [Esha Joshi](https://github.com/ejseqera)
- [Harshil Patel](https://github.com/drpatelh)
- [Lukas Forer](https://github.com/lukfor)
- [James Fellows Yates](https://github.com/jfy133)
- [Maxime Garcia](https://github.com/maxulysse)
- [Rob Syme](https://github.com/robsyme)
- [Sateesh Peri](https://github.com/sateeshperi)
- [Sebastian Schönherr](https://github.com/seppinho)

Thank you to everyone else that has contributed by reporting bugs, enhancements or in any other way, shape or form.

### Enhancements & fixes

- [PR #188](https://github.com/nf-core/fetchngs/pull/188) - Use nf-test for all pipeline testing

## [[1.10.1](https://github.com/nf-core/fetchngs/releases/tag/1.10.1)] - 2023-10-08

### Credits

Special thanks to the following for their contributions to the release:

- [Adam Talbot](https://github.com/adamrtalbot)
- [Davide Carlson](https://github.com/davidecarlson)
- [Harshil Patel](https://github.com/drpatelh)
- [Maxime Garcia](https://github.com/maxulysse)
- [MCMandR](https://github.com/MCMandR)
- [Rob Syme](https://github.com/robsyme)

Thank you to everyone else that has contributed by reporting bugs, enhancements or in any other way, shape or form.

### Enhancements & fixes

- [#173](https://github.com/nf-core/fetchngs/issues/173) - Add compatibility for sralite files
- [PR #205](https://github.com/nf-core/fetchngs/pull/205) - Rename all local modules, workflows and remove `public_aws_ecr profile`
- [PR #206](https://github.com/nf-core/fetchngs/pull/206) - CI improvments and code cleanup
- [PR #208](https://github.com/nf-core/fetchngs/pull/208) - Template update with nf-core/tools 2.10

### Software dependencies

| Dependency  | Old version | New version |
| ----------- | ----------- | ----------- |
| `sra-tools` | 2.11.0      | 3.0.8       |

> **NB:** Dependency has been **updated** if both old and new version information is present.
>
> **NB:** Dependency has been **added** if just the new version information is present.
>
> **NB:** Dependency has been **removed** if new version information isn't present.

## [[1.10.0](https://github.com/nf-core/fetchngs/releases/tag/1.10.0)] - 2023-05-16

### Credits

Special thanks to the following for their contributions to the release:

- [Adam Talbot](https://github.com/adamrtalbot)
- [Esha Joshi](https://github.com/ejseqera)
- [Maxime Garcia](https://github.com/maxulysse)
- [Moritz E. Beber](https://github.com/Midnighter)
- [Rob Syme](https://github.com/robsyme)
- [sirclockalot](https://github.com/sirclockalot)

Thank you to everyone else that has contributed by reporting bugs, enhancements or in any other way, shape or form.

### Enhancements & fixes

- [#85](https://github.com/nf-core/fetchngs/issues/85) - Not able to fetch metadata for ERR ids associated with ArrayExpress
- [#104](https://github.com/nf-core/fetchngs/issues/104) - Add support back in for [GEO IDs](https://www.ncbi.nlm.nih.gov/geo) (removed in v1.7)
- [#129](https://github.com/nf-core/fetchngs/issues/129) - Pipeline is working with SRA run ids but failing with corresponding Biosample ids
- [#138](https://github.com/nf-core/fetchngs/issues/138) - Add support for downloading protected dbGAP data using a JWT file
- [#144](https://github.com/nf-core/fetchngs/issues/144) - Add support to download 10X Genomics data
- [PR #140](https://github.com/nf-core/fetchngs/pull/140) - Bumped modules version to allow for sratools download of sralite format files
- [PR #147](https://github.com/nf-core/fetchngs/pull/147) - Updated pipeline template to [nf-core/tools 2.8](https://github.com/nf-core/tools/releases/tag/2.8)
- [PR #148](https://github.com/nf-core/fetchngs/pull/148) - Fix default metadata fields for ENA API v2.0
- [PR #150](https://github.com/nf-core/fetchngs/pull/150) - Add infrastructure and CI for multi-cloud full-sized tests run via Nextflow Tower
- [PR #157](https://github.com/nf-core/fetchngs/pull/157) - Add `public_aws_ecr.config` to source mulled containers when using `public.ecr.aws` Docker Biocontainer registry

### Software dependencies

| Dependency      | Old version | New version |
| --------------- | ----------- | ----------- |
| `synapseclient` | 2.6.0       | 2.7.1       |

> **NB:** Dependency has been **updated** if both old and new version information is present.
>
> **NB:** Dependency has been **added** if just the new version information is present.
>
> **NB:** Dependency has been **removed** if new version information isn't present.

## [[1.9](https://github.com/nf-core/fetchngs/releases/tag/1.9)] - 2022-12-21

### Enhancements & fixes

- Bumped minimum Nextflow version from `21.10.3` -> `22.10.1`
- Updated pipeline template to [nf-core/tools 2.7.2](https://github.com/nf-core/tools/releases/tag/2.7.2)
- Added support for generating nf-core/atacseq compatible samplesheets
- Added `--nf_core_rnaseq_strandedness` parameter to specify value for `strandedness` entry added to samplesheet created when using `--nf_core_pipeline rnaseq`. The default is `auto` which can be used with nf-core/rnaseq v3.10 onwards to auto-detect strandedness during the pipeline execution.

## [[1.8](https://github.com/nf-core/fetchngs/releases/tag/1.8)] - 2022-11-08

### Enhancements & fixes

- [#111](https://github.com/nf-core/fetchngs/issues/111) - Change input mimetype to csv
- [#114](https://github.com/nf-core/fetchngs/issues/114) - Final samplesheet is not created when `--skip_fastq_download` is provided
- [#118](https://github.com/nf-core/fetchngs/issues/118) - Allow input pattern validation for csv/tsv/txt
- [#119](https://github.com/nf-core/fetchngs/issues/119) - `--force_sratools_download` results in different fastq names compared to FTP download
- [#121](https://github.com/nf-core/fetchngs/issues/121) - Add `tower.yml` to render samplesheet as Report in Tower
- Fetch `SRR` and `DRR` metadata from ENA API instead of NCBI API to bypass frequent breaking changes
- Updated pipeline template to [nf-core/tools 2.6](https://github.com/nf-core/tools/releases/tag/2.6)

## [[1.7](https://github.com/nf-core/fetchngs/releases/tag/1.7)] - 2022-07-01

### :warning: Major enhancements

Support for GEO ids has been dropped in this release due to breaking changes introduced in the NCBI API. For more detailed information please see [this PR](https://github.com/nf-core/fetchngs/pull/102).

As a workaround, if you have a GEO accession you can directly download a text file containing the appropriate SRA ids to pass to the pipeline:

- Search for your GEO accession on [GEO](https://www.ncbi.nlm.nih.gov/geo)
- Click `SRA Run Selector` at the bottom of the GEO accession page
- Select the desired samples in the `SRA Run Selector` and then download the `Accession List`

This downloads a text file called `SRR_Acc_List.txt` that can be directly provided to the pipeline e.g. `--input SRR_Acc_List.txt`.

### Enhancements & fixes

- [#97](https://github.com/nf-core/fetchngs/pull/97) - Add support for generating nf-core/taxprofiler compatible samplesheets.
- [#99](https://github.com/nf-core/fetchngs/issues/99) - SRA_IDS_TO_RUNINFO fails due to bad request
- Add `enum` field for `--nf_core_pipeline` to parameter schema so only accept supported pipelines are accepted

## [[1.6](https://github.com/nf-core/fetchngs/releases/tag/1.6)] - 2022-05-17

- [#57](https://github.com/nf-core/fetchngs/pull/57) - fetchngs fails if FTP is blocked
- [#89](https://github.com/nf-core/fetchngs/pull/89) - Improve detection and usage of the NCBI user settings by using the standardized sra-tools modules from nf-core.
- [#93](https://github.com/nf-core/fetchngs/pull/93) - Adjust modules configuration to respect the `publish_dir_mode` parameter.
- [[nf-core/rnaseq#764](https://github.com/nf-core/rnaseq/issues/764)] - Test fails when using GCP due to missing tools in the basic biocontainer
- Updated pipeline template to [nf-core/tools 2.4.1](https://github.com/nf-core/tools/releases/tag/2.4.1)

### Software dependencies

| Dependency      | Old version | New version |
| --------------- | ----------- | ----------- |
| `synapseclient` | 2.4.0       | 2.6.0       |

## [[1.5](https://github.com/nf-core/fetchngs/releases/tag/1.5)] - 2021-12-01

- Finish porting the pipeline to the updated Nextflow DSL2 syntax adopted on nf-core/modules
  - Bump minimum Nextflow version from `21.04.0` -> `21.10.3`
  - Removed `--publish_dir_mode` as it is no longer required for the new syntax

### Enhancements & fixes

## [[1.4](https://github.com/nf-core/fetchngs/releases/tag/1.4)] - 2021-11-09

### Enhancements & fixes

- Convert pipeline to updated Nextflow DSL2 syntax for future adoption across nf-core
- Added a workflow to download FastQ files and to create samplesheets for ids from the [Synapse platform](https://www.synapse.org/) hosted by [Sage Bionetworks](https://sagebionetworks.org/).
- SRA identifiers not available for direct download via the ENA FTP will now be downloaded via [`sra-tools`](https://github.com/ncbi/sra-tools).
- Added `--force_sratools_download` parameter to preferentially download all FastQ files via `sra-tools` instead of ENA FTP.
- Correctly handle errors from SRA identifiers that do **not** return metadata, for example, due to being private.
- Retry an error in prefetch via bash script in order to allow it to resume interrupted downloads.
- Name output FastQ files by `{EXP_ACC}_{RUN_ACC}*fastq.gz` instead of `{EXP_ACC}_{T*}*fastq.gz` for run id provenance
- [[#46](https://github.com/nf-core/fetchngs/issues/46)] - Bug in sra_ids_to_runinfo.py
- Added support for [DDBJ ids](https://www.ddbj.nig.ac.jp/index-e.html). See examples below:

| `DDBJ`       |
| ------------ |
| PRJDB4176    |
| SAMD00114846 |
| DRA008156    |
| DRP004793    |
| DRR171822    |
| DRS090921    |
| DRX162434    |

## [[1.3](https://github.com/nf-core/fetchngs/releases/tag/1.3)] - 2021-09-15

### Enhancements & fixes

- Replaced Python `requests` with `urllib` to fetch ENA metadata

### Software dependencies

| Dependency | Old version | New version |
| ---------- | ----------- | ----------- |
| `python`   | 3.8.3       | 3.9.5       |

## [[1.2](https://github.com/nf-core/fetchngs/releases/tag/1.2)] - 2021-07-28

### Enhancements & fixes

- Updated pipeline template to [nf-core/tools 2.1](https://github.com/nf-core/tools/releases/tag/2.1)
- [[#26](https://github.com/nf-core/fetchngs/pull/26)] - Update broken EBI API URL

## [[1.1](https://github.com/nf-core/fetchngs/releases/tag/1.1)] - 2021-06-22

### Enhancements & fixes

- [[#12](https://github.com/nf-core/fetchngs/issues/12)] - Error when using singularity - /etc/resolv.conf doesn't exist in container
- Added `--sample_mapping_fields` parameter to create a separate `id_mappings.csv` and `multiqc_config.yml` with selected fields that can be used to rename samples in general and in [MultiQC](https://multiqc.info/docs/#bulk-sample-renaming)

## [[1.0](https://github.com/nf-core/fetchngs/releases/tag/1.0)] - 2021-06-08

Initial release of nf-core/fetchngs, created with the [nf-core](https://nf-co.re/) template.

## Pipeline summary

Via a single file of ids, provided one-per-line the pipeline performs the following steps:

1. Resolve database ids back to appropriate experiment-level ids and to be compatible with the [ENA API](https://ena-docs.readthedocs.io/en/latest/retrieval/programmatic-access.html)
2. Fetch extensive id metadata including direct download links to FastQ files via ENA API
3. Download FastQ files in parallel via `curl` and perform `md5sum` check
4. Collate id metadata and paths to FastQ files in a single samplesheet

## Supported database ids

Currently, the following types of example identifiers are supported:

| `SRA`        | `ENA`        | `GEO`      |
| ------------ | ------------ | ---------- |
| SRR11605097  | ERR4007730   | GSM4432381 |
| SRX8171613   | ERX4009132   | GSE147507  |
| SRS6531847   | ERS4399630   |            |
| SAMN14689442 | SAMEA6638373 |            |
| SRP256957    | ERP120836    |            |
| SRA1068758   | ERA2420837   |            |
| PRJNA625551  | PRJEB37513   |            |
