#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
repo_root="$(cd -- "$script_dir/../.." && pwd)"

printf '\nBuilding locked AI test image\n'
image_id="$(docker build --quiet \
    --file "$repo_root/ai/Dockerfile.test" \
    "$repo_root/ai")"

printf '\nTest image\n%s\n' "$image_id"

printf '\nContainer Python\n'
docker run --rm --network none "$image_id" python --version

printf '\nDependency consistency\n'
docker run --rm --network none "$image_id" python -m pip check

printf '\nFull Linux test suite\n'
docker run --rm --network none "$image_id"

printf '\nOffline failure-detection checks\n'
docker run --rm --network none "$image_id" \
    python -B scripts/verify_ci_failures.py

printf '\nShared DE/DS PII integration\n'
docker run --rm --network none \
    --volume "$repo_root/data-engineering:/de:ro" \
    --env PYTHONPATH=/app:/de \
    "$image_id" \
    python -B scripts/verify_shared_pii.py \
    --contracts /de/contracts/pii

printf '\nAI test runner passed.\n'
