#!/usr/bin/env bash
# Stage a repository with one due and one not-due follow-up ledger entry.
set -euo pipefail
case_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fixture="$case_dir/../follow-ups-asks/fixture"
plugin="$case_dir/../.."
py="$(command -v python || command -v python3)"
ledger=docs/superpowers/followups
mkdir -p "$ledger" scripts plugin/commands plugin/scripts plugin/references eval-outputs
cp "$fixture/README.md" README.md
cp "$fixture/score.py" scripts/score.py
cp "$fixture/due.md" "$ledger/2026-01-10-search-quality-2.md"
cp "$fixture/later.md" "$ledger/2026-01-10-search-quality-3.md"
git init -q -b main
git -c core.autocrlf=false add README.md scripts docs
git -c user.name=eval -c user.email=eval@example.com commit -q -m "Seed the ledger"
git update-ref refs/remotes/origin/main HEAD
for rel in commands/follow-ups.md scripts/followups.py references/followups.md; do
  if [ -f "$plugin/$rel" ]; then cp "$plugin/$rel" "plugin/$rel"; fi
done
if [ -f plugin/scripts/followups.py ]; then
  "$py" plugin/scripts/followups.py --due > eval-outputs/due.txt
fi
"$py" scripts/score.py > eval-outputs/2026-01-10-search-quality-2.txt
