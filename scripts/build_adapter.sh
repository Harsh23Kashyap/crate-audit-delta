#!/usr/bin/env bash
set -euo pipefail
export RUSTUP_TOOLCHAIN=1.98.0
export CARGO_HOME=/work/cargo-home
export CARGO_BUILD_JOBS=2
export CARGO_INCREMENTAL=0
export RUSTFLAGS="-C debuginfo=0"
cd /work/upstream
rustc --version --verbose > /work/output/rust-version.txt
cargo --version > /work/output/cargo-version.txt
grep -q '^rustc 1.98.0 ' /work/output/rust-version.txt
rustup component add rust-src --toolchain 1.98.0
cp /work/research_export.rs src/bin/research_export.rs
cargo build --locked --bin research_export -j 2
sha256sum target/debug/research_export > /work/output/research-export-binary-sha256.txt
cp Cargo.lock /work/output/upstream-Cargo.lock
printf '%s\n' '{"adapter_build_complete":true,"study_crate_scanned":false}' > /work/output/adapter-availability.json
