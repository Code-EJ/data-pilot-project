#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
# pytest's guard rejects pre-existing production/development settings.
if [[ "${APP_ENV:-test}" != "test" ]]; then
  echo "APP_ENV deve ser test; os testes não acessam ambientes de produção/desenvolvimento." >&2
  exit 1
fi
export APP_ENV=test
export DATABASE_URL="${DATABASE_URL:-postgresql+psycopg://usuario_teste:senha_secreta@localhost:5433/uow_db}"
cd api
python -c 'import os; from tests.db_safety import require_test_database; require_test_database(os.environ["DATABASE_URL"])'
cd "$ROOT"
docker compose -p data-pilot-test -f docker-compose.test.yml up -d --wait db
cd api
python -m pytest tests "$@"
