#!/usr/bin/env bash
set -euo pipefail
export RUSTUP_TOOLCHAIN=1.98.0 CARGO_HOME=/work/cargo-home CARGO_BUILD_JOBS=2 CARGO_INCREMENTAL=0
export RUSTFLAGS="-C debuginfo=0" RUST_LOG=info
cd /work/upstream
rustc --version --verbose > /work/output/rust-version.txt
cargo --version > /work/output/cargo-version.txt
rustup component add rust-src --toolchain 1.98.0
cp /work/research_export.rs src/bin/research_export.rs
cargo build --locked --bin research_export -j 2
sha256sum target/debug/research_export > /work/output/exporter-binary-sha256.txt
cp Cargo.lock /work/output/upstream-Cargo.lock
while IFS= read -r input; do
  name=$(basename "$input")
  mkdir -p "/work/output/$name"
  start=$(date +%s)
  set +e
  timeout --signal=TERM --kill-after=15s 600 target/debug/research_export "$input" > "/work/output/$name/scan.json" 2> "/work/output/$name/stderr.log"
  code=$?
  set -e
  end=$(date +%s)
  printf '%s\n' "$code" > "/work/output/$name/exit.txt"
  printf '%s\n' "$((end-start))" > "/work/output/$name/duration-seconds.txt"
  if [ -f "$input/Cargo.lock" ]; then cp "$input/Cargo.lock" "/work/output/$name/resolved-Cargo.lock"; fi
  printf 'Finished attempt: %s\n' "$name"
done < <(find /work/inputs -mindepth 1 -maxdepth 1 -type d | sort)
printf '%s\n' 'All sixteen first attempts terminal; outcomes not analyzed by runner.' > /work/output/TERMINAL.txt
