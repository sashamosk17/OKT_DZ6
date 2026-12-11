#!/usr/bin/env bash
# Запускает тестовый Java-сервер в фоне на отдельном порту и ждёт его готовности.
# Порт 7000 (по умолчанию в фикстуре) на раннере GitHub может быть занят другим
# процессом, поэтому сервер поднимается на SERVER_PORT, а тесты получают
# адрес через SERVER_URL (фикстура в этом случае не запускает свой сервер).
set -eu
port="${SERVER_PORT:-17000}"
log_dir="$(pwd)/${REPORT_DIR:-reports}"
mkdir -p "$log_dir"

echo "Порты в состоянии LISTEN до запуска сервера:"
ss -ltn

cd server
# stdin держим открытым: сервер ждёт команду "stop" и завершается при EOF
nohup bash -c "tail -f /dev/null | java -jar HomeTask04Java.jar $port" \
  >"$log_dir/server.log" 2>&1 &

for _ in $(seq 1 60); do
  if curl -s -o /dev/null "http://127.0.0.1:$port/"; then
    echo "Сервер запущен на порту $port"
    # Сервер выдаёт номера сессий по порядку, начиная с 0. Системный тест
    # проверяет "assert account.active_session", для которого 0 - ложь.
    # На свежей базе первая регистрация получила бы сессию 0, поэтому
    # занимаем её служебной регистрацией (тесты при этом не меняются).
    echo "Служебная регистрация (занимает сессию 0):"
    curl -s -X POST -H "Content-Type: application/json" \
      -d '{"login":"ci_warmup_account","password":"ci_warmup"}' \
      "http://127.0.0.1:$port/register"
    echo
    exit 0
  fi
  sleep 0.5
done

echo "Сервер не запустился за 30 с, лог:"
cat "$log_dir/server.log"
exit 1
