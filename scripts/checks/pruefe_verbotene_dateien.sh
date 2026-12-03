#!/bin/sh
# Prueft, ob Rohdaten oder abgeleitete Zwischendateien im Repo liegen (ADR-0010).
# Einzige Regelliste fuer Hook und CI.
#   --staged   gestagte Dateien (pre-commit-Hook)
#   --tracked  alle getrackten Dateien (CI)

case "$1" in
  --staged)  dateien=$(git diff --cached --name-only --diff-filter=ACM) ;;
  --tracked) dateien=$(git ls-files) ;;
  *) echo "Aufruf: $0 --staged | --tracked" >&2; exit 2 ;;
esac

treffer=$(printf '%s\n' "$dateien" \
  | grep -Ei '(^|/)(daten|snapshots|ergebnis)/|\.(xls|xlsx|xlsm)$|\.csv$' \
  | grep -v -E '(^|/)daten/README\.md$' \
  | grep -v -E '(^|/)kandidaten\.csv$')

if [ -n "$treffer" ]; then
  echo "Abbruch: Diese Dateien enthalten moeglicherweise Rohdaten oder Zwischendateien:" >&2
  echo "$treffer" | sed 's/^/  - /' >&2
  echo "Entfernen mit: git restore --staged <datei> (Hook) bzw. git rm --cached <datei> (CI)" >&2
  exit 1
fi
