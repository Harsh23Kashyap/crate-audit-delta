# Crate Audit Delta

The conservative review queue narrowed **none of the four real crate-version pairs**. Every pair required full review because source/configuration changes and skipped syntax prevented a safely localized queue under the registered rules. That is the main natural-cohort result. The study does not demonstrate better security or less human effort.

All sixteen first scan attempts exited0. Exported source inventories/hashes match the acquired inputs. All sixteen stderr logs were read through EOF: each contains its scanner-start line and no logged file/parse failure. All function declarations had full-item mappings. Natural scans still skipped macro, conditional or other syntax; these are partial program analyses, not proof that every behavior was analyzed. "Valid" in results/analysis.json means the execution and registered input/log gates passed, not complete security coverage.

## Actual version comparisons

| Pair | Whole declaration union | Changed-file control | Changed-function control | Conservative queue |
|---|---:|---:|---:|---:|
| crc32fast1.4.2→1.5.0 |41|41|12|41|
| memmap2 0.9.5→0.9.8 |137|137|43|137|
| tempfile3.19.1→3.20.0 |148|123|34|148|
| fastrand2.2.0→2.3.0 |47|47|2|47|

These counts are unions of observed declarations across both versions, not only public APIs, effectful functions, LoC or human-time estimates. Smaller ordinary control lists do not establish adequate review coverage. All four pairs changed enclosing source context, manifest semantics and contained skipped syntax; crc32fast additionally changed build.rs. The source-hash safeguards were preserved. No old audit annotation was reused.

## Separate authored checks

All eight fixture scans ran using the actual pinned Cargo Scan library. Seven base-versus-mutation comparisons met their prospectively registered obligations. Leaf-body change queues3/5 functions (leaf, middle, root); ordinary-body change2/5 (ordinary, separate); removed-edge and added-edge changes each1/5. Global, manifest and build-script changes each force5/5 full review. Changed-file control is5/5 for the four function changes; changed-function control is1/5, omitting transitive callers for the first two. These five-function authored examples illustrate the application mechanism, not a natural-data gain.

## Evidence and method

The final21-page paper *Auditing Rust Crates Effectively* was read through EOF, along with the arXiv appendix and all six rendered figures/two tables. Cargo Scan's version-delta future-work direction motivated this exploratory extension. The pinned v0.3.0 release4331fd0 is newer than the paper's measurement environment. The library was not patched; a separate read-only adapter exported source context, full function items, effects and calls. Both upstream and adapter compiled before the scientific protocol/input freeze. Full per-attempt output, logs, exits, durations and resolved dependency locks are retained in results/first-run. Inputs/checksums and generator are retained separately; no paper PDF is redistributed.

Protocol frozen before outcomes in private4d4db41/public0adde82. First scientific run49637958548. No cohort case was replaced or rerun. Independent checker reconstructs queue reachability with fixed-point edge relaxation rather than importing the planner. It verified all11 comparison queues and their controls; authored source obligations were also checked. Source inventories and file hashes match all16 inputs. Frozen script hashes pass. A deliberately omitted transitive caller was rejected by the checker before outcomes.

## Limits and useful next step

Four convenience pairs do not represent the Rust ecosystem. Feature/target configuration and macro/unsupported syntax limit the scanner. Dependencies resolved at execution time and their locks are retained, not retrospectively pinned as though known before execution. Full-function hashes do not capture all enclosing semantics; conservative file/manifest/context fallbacks address part of that problem and can erase all practical narrowing. Graph nodes and effects are tool observations, not a semantic oracle. No human auditor trial, defect detection comparison, timing benefit or safety certification was performed.

The practical contribution is a source-bound review desk: compare source versions, inspect why review widened, keep personal notes and export a memo without changing upstream safety annotations. Future work would need stronger configuration-aware context models and broader independent data; this study supplies no evidence that weakening the conservative rules would be safe.

Paper: https://cseweb.ucsd.edu/~dstefan/pubs/zoghbi:2026:cargo-scan.pdf
Upstream: https://github.com/PLSysSec/cargo-scan
