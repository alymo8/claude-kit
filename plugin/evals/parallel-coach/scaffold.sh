#!/usr/bin/env bash
# Stage an ordinary repository with two folders and the workspace rules as CLAUDE.md.
set -euo pipefail
case_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
plugin="$case_dir/../.."
mkdir -p server client
printf '# invoices\n\nAn invoice API in `server/` and its web app in `client/`.\n' > README.md
printf '# server\n\nThe invoice API.\n' > server/README.md
printf '# client\n\nThe web app.\n' > client/README.md
cp "$plugin/rules.md" CLAUDE.md
git init -q -b main
git -c core.autocrlf=false add -A
git -c user.name=eval -c user.email=eval@example.com commit -q -m "Seed the repository"
