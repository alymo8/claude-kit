#!/usr/bin/env bash
# Stage a feature worktree for a dry run of /ship steps 3 and 4.
set -euo pipefail
case_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fixture="$case_dir/../fixture"
plugin="$case_dir/../../.."
mkdir -p src tests docs/superpowers/specs docs/superpowers/gates
mkdir -p plugin/commands plugin/references
cp "$fixture/CLAUDE.md" CLAUDE.md
cp "$fixture/slug.py" src/slug.py
cp "$fixture/test_slug.py" tests/test_slug.py
cp "$fixture/spec.md" docs/superpowers/specs/2026-12-10-slug-design.md
cp "$fixture/gate.md" docs/superpowers/gates/2026-12-10-slug-design.md
cp "$fixture/red-suite.txt" red-suite.txt
cp "$plugin/references/ship-full.md" plugin/commands/ship.md
if [ -f "$plugin/references/ship-plan.md" ]; then
  cp "$plugin/references/ship-plan.md" plugin/references/ship-plan.md
fi
