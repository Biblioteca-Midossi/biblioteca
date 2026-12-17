#!/usr/bin/env bash
# Regenerate the FastAPI server skeleton (contracts_gen/) from the OpenAPI contract.
# The python-fastapi generator always emits <out>/src/<packageName>; flatten it into
# contracts_gen/biblioteca_api so App.py can put contracts_gen on sys.path directly.
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

# Generator version (7.26.0) is pinned in openapitools.json.
bunx --package @openapitools/openapi-generator-cli openapi-generator-cli generate \
    -i contracts/biblioteca.yaml \
    -g python-fastapi \
    -o "$tmp" \
    -p packageName=biblioteca_api,fastapiImplementationPackage=api.impl,useExternalImplementationPackage=true

rm -rf contracts_gen
mkdir -p contracts_gen
cp -r "$tmp/src/biblioteca_api" contracts_gen/biblioteca_api
cp -r "$tmp/.openapi-generator" contracts_gen/.openapi-generator
uvx ruff format contracts_gen --config ruff.gen.toml
