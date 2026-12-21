# Site starter (private toolkit file)

Infrastructure only: data loading with Retry, storage-safe preferences, finite playback with reduced motion and hidden-tab pause, provenance-bearing exports, the data projection and its check, a 404 page and the noindex and footer lines. Copy it into a package's `website/`, then write the package's own UI-SPEC, markup, styles and components. `src/base.css` holds only layout and accessibility defaults that survive 200% and 250% text (skip link, `.stack-grid`, `.pair-list`, `.scroll-region`, 44px controls, reduced motion); every site still writes its own design on top. Use `.pair-list` for label/value facts and `.stack-grid` for card rows so they stack instead of collapsing to a few characters.

Setup: `npm install` (writes package-lock.json), `npm run build`, `npm run check`, `node ../../toolkit/qa/qa.mjs <package>`.

## Rebuilding the saved-results website on another machine

Set `MEMORYAGENTBENCH_DATASET` to the pinned Test_Time_Learning parquet described in `DATA_AND_LICENSES.md` and `environment/README.md`. The website projector accepts a relocated copy only when its bytes match the historical validation hash. This setting changes neither the sealed research runner nor its original dataset-path records.

```sh
MEMORYAGENTBENCH_DATASET=/path/to/Test_Time_Learning-00000-of-00001.parquet npm --prefix website run build
MEMORYAGENTBENCH_DATASET=/path/to/Test_Time_Learning-00000-of-00001.parquet npm --prefix website run check
```

These commands rebuild and check the website from saved records. They do not make model calls or rerun the research experiment.
