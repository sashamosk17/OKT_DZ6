#!/usr/bin/env bash
# Запускает одну проверку, сохраняет её консольный вывод в markdown-отчёт
# и завершается с кодом возврата самой проверки (ошибка не "глушится").
# Использование: ci/run_check.sh "<Заголовок>" <команда> [аргументы...]
set -u
title="$1"
shift
report_dir="${REPORT_DIR:-reports}"
report="$report_dir/static-analysis-report.md"
mkdir -p "$report_dir"
log="$(mktemp)"

start=$(date +%s)
"$@" >"$log" 2>&1
code=$?
duration=$(( $(date +%s) - start ))

if [ "$code" -eq 0 ]; then status="✅ OK"; else status="❌ FAILED"; fi
{
  echo "## $title — $status"
  echo
  echo "- Команда: \`$*\`"
  echo "- Код возврата: **$code**, время: ${duration} с"
  echo
  echo '```text'
  cat "$log"
  echo '```'
  echo
} >>"$report"
echo "| $title | \`$*\` | $code | $status |" >>"$report_dir/summary.md"

cat "$log"
rm -f "$log"
exit "$code"
