#!/bin/bash
# Test: the pipeline's unit tests in pipeline/tests pass. They sat outside
# ./build.sh check and went stale unnoticed when period labels changed.
set -uo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
if uv run --project "$root/pipeline" --with pytest pytest -q "$root/pipeline/tests"; then
  echo "✓ pipeline: unit tests pass"
else
  echo "✗ pipeline: a unit test in pipeline/tests failed (above). Fix the code, or the test if the behaviour changed on purpose."
  exit 1
fi
