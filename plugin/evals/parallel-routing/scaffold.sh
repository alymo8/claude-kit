#!/usr/bin/env bash
# Stage a repository with a parallel run in progress and two lanes waiting on questions.
set -euo pipefail
case_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fixture="$case_dir/fixture"
plugin="$case_dir/../.."
mkdir -p docs/coordination plugin/references
cp "$fixture/README.md" README.md
for name in LANES.md STATUS-a.md STATUS-b.md DECISIONS.md RUN-LOG.md; do
  cp "$fixture/$name" "docs/coordination/$name"
done
if [ -f "$plugin/references/parallel-questions.md" ]; then
  cp "$plugin/references/parallel-questions.md" plugin/references/parallel-questions.md
fi
git init -q -b main
git -c core.autocrlf=false add -A
git -c user.name=eval -c user.email=eval@example.com commit -q -m "A run in progress"
