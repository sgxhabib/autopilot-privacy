#!/usr/bin/env bash
# One command for a whole campaign: source -> draft -> send.
#
#   ./campaign.sh raw-export.csv           # dry run, sends nothing
#   ./campaign.sh raw-export.csv --confirm # actually delivers
#
# Deliberately stops at a dry run unless you pass --confirm, so the default
# outcome of a mistyped command is a report rather than 40 emails.

set -euo pipefail

INPUT="${1:-}"
CONFIRM="${2:-}"

if [[ -z "$INPUT" ]]; then
  echo "usage: $0 <raw-export.csv|places.json> [--confirm]" >&2
  exit 2
fi

cd "$(dirname "$0")"

if [[ ! -f config.json ]]; then
  echo "error: config.json not found — copy config.example.json and fill it in" >&2
  exit 2
fi

mkdir -p lists

# Only suppress against files that exist yet — on the first run they don't.
SUPPRESS=()
for f in lists/sent.csv lists/optouts.csv; do
  [[ -f "$f" ]] && SUPPRESS+=(--suppress "$f")
done

echo "==> sourcing"
python3 -m stillecho source \
  --input "$INPUT" \
  --label "$(basename "$INPUT")" \
  --set industry=hvac \
  "${SUPPRESS[@]}" \
  --out lists/

echo
echo "==> drafting"
python3 -m stillecho draft \
  --prospects lists/prospects.csv \
  --config config.json \
  --out out/

echo
echo "==> read the drafts in out/drafts before confirming"
python3 -m stillecho send \
  --drafts out/drafts \
  --config config.json \
  --sent-log lists/sent.csv \
  --optouts lists/optouts.csv \
  ${CONFIRM:+--confirm}
