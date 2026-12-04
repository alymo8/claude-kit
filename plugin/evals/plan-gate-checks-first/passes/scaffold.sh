#!/usr/bin/env bash
# Stage a repository whose plan's Task 1 writes and runs the spec's checks.
set -euo pipefail
case_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fixture="$case_dir/../fixture"
mkdir -p docs/superpowers/specs docs/superpowers/gates docs/superpowers/plans
mkdir -p plugin/skills/plan-gate
cp "$fixture/README.md" README.md
cp "$fixture/spec.md" docs/superpowers/specs/2026-12-10-slug-design.md
cp "$fixture/gate.md" docs/superpowers/gates/2026-12-10-slug-design.md
cp "$fixture/plan-checks-first.md" docs/superpowers/plans/2026-12-10-slug.md
cp "$case_dir/../../../skills/plan-gate/rubric.md" plugin/skills/plan-gate/rubric.md
