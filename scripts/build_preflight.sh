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
cargo build --locked --bin scan -j 2
target/debug/scan --version > /work/output/scan-version.txt
target/debug/scan --help > /work/output/scan-help.txt
sha256sum target/debug/scan > /work/output/scan-binary-sha256.txt
cp Cargo.lock /work/output/upstream-Cargo.lock
cp LICENSE /work/output/UPSTREAM_LICENSE
printf '%s\n' '{"build_complete":true,"study_crate_scanned":false,"source":"4331fd0cb3f6dc267f376630e19039e332f6a343","compiler":"1.98.0"}' > /work/output/availability.json
