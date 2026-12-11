#!/usr/bin/env bash
# Добавляет в начало отчёта сводную таблицу и публикует его в Job Summary.
set -eu
report_dir="${REPORT_DIR:-reports}"
final="$report_dir/static-analysis-report.md"
tmp="$(mktemp)"
{
  echo "# Сводка"
  echo
  cat "$report_dir/summary.md"
  echo
  cat "$final"
} >"$tmp"
mv "$tmp" "$final"
if [ -n "${GITHUB_STEP_SUMMARY:-}" ]; then
  cat "$final" >>"$GITHUB_STEP_SUMMARY"
fi
