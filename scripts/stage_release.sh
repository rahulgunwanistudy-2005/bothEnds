#!/bin/sh
set -eu

root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
release=$(mktemp -d "${TMPDIR:-/tmp}/both-ends-release.XXXXXXXX")
git clone --quiet --no-tags -- "$root" "$release/checkout"

# Snapshot only project inputs, including the working changes awaiting a first commit.
# Keep clone metadata, untracked credentials and build caches out of the upload.
mkdir "$release/source"
cd "$root"
tar -cf - \
    .dockerignore .gitignore Dockerfile Makefile README.md main.py requirements.txt requirements-build.txt validate.py \
    engine/*.py scripts/*.py scripts/stage_release.sh tests/*.py \
    data/epa_2021_id_corrections.csv data/ri_nh_de_2023.csv.gz data/published/*.json data/published/*.parquet data/published/planted.csv \
    frontend/package.json frontend/package-lock.json frontend/svelte.config.js frontend/vite.config.js frontend/src frontend/scripts \
    | tar -xf - -C "$release/source"
cp -R "$release/source/." "$release/checkout/"
printf '%s\n' "$release"
