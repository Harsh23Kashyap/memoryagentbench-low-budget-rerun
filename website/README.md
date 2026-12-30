# MemoryAgentBench saved-results website

This site compares the saved BM25 and long-context runs on a local 7B model. It shows the study’s gaps and intervals, the later label-edit comparison, and an explorer for the 180 BANKING77 and CLINC150 cohort questions. The explorer exposes both agents’ five answers, visible-example summaries and downloadable comparison records. The paper’s paid-model accuracy numbers were not reproduced.

## Build from the repository root

Install the JavaScript dependencies from website/package-lock.json with `npm --prefix website ci`. The build scripts also need the Python dependencies listed in environment/pyproject.toml available to `python3`; environment/README.md describes the pinned research environment. A model server is not needed to build this website from the saved records.

Set MEMORYAGENTBENCH_DATASET to the exact Test_Time_Learning parquet described in DATA_AND_LICENSES.md. The projector accepts a relocated copy only when its bytes match the historical validation hash. It also checks the saved validation inputs before projecting the page data. This setting does not change the sealed research runner or its original path records.

```sh
MEMORYAGENTBENCH_DATASET=/path/to/Test_Time_Learning-00000-of-00001.parquet \
SITE_URL=https://harsh-memoryagentbench-replay.dhruv249983.chatgpt.site/ \
npm --prefix website run build

MEMORYAGENTBENCH_DATASET=/path/to/Test_Time_Learning-00000-of-00001.parquet \
npm --prefix website run check

npm --prefix website run preview
```

SITE_URL supplies the published canonical and social-preview address. The build writes website/dist. These commands rebuild or check saved records; they do not call a model or rerun the experiment.

## Check a downloaded comparison

```sh
python3 website/tools/check_export.py /path/to/comparison.json
```

The checker compares the record’s provenance, question, saved answers, scores and winner with data.json. It checks that an export matches the saved evidence; it does not establish accuracy on new questions.

## Source map

- website/index.html holds the study explanation and static tables.
- website/src/charts.ts draws intervals and visible-example strips.
- website/src/explorer.ts handles question selection, filters, repeat playback and export.
- website/build/project_data.py projects validated saved records into website/public/data.json.
- website/build/check_projection.py checks every projected field against its sources.

Numerical findings and caveats are in FINDINGS.md. Read its Errata section alongside historical planning files. Source-download bundles and publication-copy hash qualifications are described in SOURCE_RELEASE_NOTES.md. Full manual accessibility, performance and usability review remains separate from these build and data checks.

## Public viewer build

See [PUBLIC_BUILD.md](PUBLIC_BUILD.md) for the saved-viewer build and the separate research regeneration commands.
