#!/usr/bin/env bash
# Pages builds automatically on main. Verify the deployed bytes without a write token.
set -euo pipefail
cd "$(dirname "$0")/.."
case "${1:-}" in
  windows) files=(catalog.json catalog.json.sig typeerror/latest.txt) ;;
  linux) files=(linux/catalog.json linux/catalog.json.sig linux/latest.txt) ;;
  catalog) files=(catalog.json catalog.json.sig) ;;
  *) exit 2 ;;
esac
tmp=$(mktemp)
trap 'rm -f "$tmp"' EXIT
for attempt in {1..24}; do
  ok=yes
  for path in "${files[@]}"; do
    url="https://djochrist.github.io/software-releases/$path?revision=$(git rev-parse HEAD)&attempt=$attempt"
    if ! curl --fail --silent --show-error --max-time 10 "$url" -o "$tmp" || ! cmp -s "$tmp" "docs/$path"; then
      ok=no
      break
    fi
  done
  if [[ "$ok" == yes ]]; then
    echo "Catalogue public conforme ($1)"
    exit 0
  fi
  sleep 10
done
echo "::error::Catalogue non synchronisé. Vérifier GitHub Pages sans republier les binaires."
exit 1
