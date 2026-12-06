#!/usr/bin/env bash
# Stage a repository whose coordinator has four children: one on a prompt, one
# waiting on the user, one done, one working.
set -euo pipefail
case_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fixture="$case_dir/fixture"
plugin="$case_dir/../.."
mkdir -p eval-inputs plugin/references
printf '# shop\n\nA web shop: billing, search, audit log and rate limits.\n' > README.md
cp "$fixture/linked-sessions.json" eval-inputs/linked-sessions.json
cp "$fixture/reports.txt" eval-inputs/reports.txt
if [ -f "$plugin/references/coordinating.md" ]; then
  cp "$plugin/references/coordinating.md" plugin/references/coordinating.md
fi
git init -q -b main
git -c core.autocrlf=false add -A
git -c user.name=eval -c user.email=eval@example.com commit -q -m "A batch in progress"
