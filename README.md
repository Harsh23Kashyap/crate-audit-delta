# Crate Audit Delta

Research in progress on reviewing crate-version changes using Cargo Scan’s recorded effects and call graph. Related to **Auditing Rust Crates Effectively**, by Zoghbi, Thien, Jhala, Stefan and Stanford ([ESOP2026paper](https://doi.org/10.1007/978-3-032-22723-2_15)).

## Current state

The final21-page paper text and the additional effect-model appendix have been read. Native figure inspection and deeper tool-source review remain in progress. This repository first checks whether the pinned tool builds. **No crate study, improvement result or live website is available yet.** No outreach has been sent.

The source configuration is Cargo Scan v0.3.0, commit4331fd0cb3f6dc267f376630e19039e332f6a343, dated2026-10-29. It is newer than the paper’s October2025/Rust1.90 measurements. This is a version-specific extension configuration, not an exact historical reproduction.

## Availability build

The workflow uses an immutable official Rust1.98.0 linux/amd64 image. Registry metadata confirms the minimum Rust requirement of the pinned rust-analyzer dependency is1.98. It fetches the exact public Cargo Scan revision, builds the scan CLI with its lockfile, and runs only `--help`/`--version`. It does not scan a study crate or infer that a failed scan means zero effects.

The disposable container receives only public tool source and build/cache directories, without mounted host credentials or personal files. Network access is needed for official registry/compiler acquisition. Build status, diagnostics, compiler version and binary hash are saved; a successful build is tool availability only.

## Proposed research boundary

The direction under review is a source- and effect-aware review plan for version changes, compared with full rescanning and straightforward changed-function controls. Existing update APIs, caller validation and directory-hash guards need to be understood before freezing an experiment. Code observations are not executed defect findings or claims about published results. Any eventual reuse recommendation must preserve analyzer coverage gaps and human contextual judgments.
