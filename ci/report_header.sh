#!/usr/bin/env bash
# Шапка фактической части отчёта: окружение и версии инструментов.
set -eu
report_dir="${REPORT_DIR:-reports}"
mkdir -p "$report_dir"
rm -f "$report_dir/static-analysis-report.md" "$report_dir/summary.md"
{
  echo "# Отчёт статического анализа (фактическая часть)"
  echo
  echo "- Репозиторий: ${GITHUB_REPOSITORY:-local}"
  echo "- Коммит: ${GITHUB_SHA:-$(git rev-parse HEAD 2>/dev/null || echo n/a)}"
  echo "- Событие: ${GITHUB_EVENT_NAME:-local}"
  echo "- Дата (UTC): $(date -u '+%Y-%m-%d %H:%M:%S')"
  echo
  echo "## Версии инструментов"
  echo
  echo '```text'
  python --version
  black --version | head -1
  echo "flake8 $(flake8 --version)"
  echo "pyrefly $(pyrefly --version)"
  echo "vulture $(vulture --version)"
  bandit --version | head -1
  pytest --version
  java -version 2>&1 | head -1
  echo '```'
  echo
} >"$report_dir/static-analysis-report.md"
{
  echo "| Шаг | Команда | Код возврата | Статус |"
  echo "|---|---|---|---|"
} >"$report_dir/summary.md"
