# api

Backend de domínio em FastAPI (Python). Ver [ADR-0003](../docs/adr/0003-backend-dominio-fastapi.md).

É o único serviço com acesso ao banco e o dono de tudo que não é interface.

Responsabilidades:

- Regras de negócio dos módulos de identidade, ingestão e dashboards
- Autenticação: cadastro, login, emissão e validação do JWT ([ADR-0006](../docs/adr/0006-autenticacao-jwt-fastapi.md))
- Autorização: resolve o perfil do usuário **na empresa ativa** a cada requisição, a partir de `memberships` ([ADR-0009](../docs/adr/0009-rbac-dois-perfis.md))
- Validação (Pydantic) e persistência (SQLAlchemy + Alembic + PostgreSQL, [ADR-0004](../docs/adr/0004-banco-dados-postgresql.md))
- Parsing e validação de planilhas com Pandas, em `BackgroundTasks` ([ADR-0007](../docs/adr/0007-processamento-assincrono-backgroundtasks.md))
- Gateway de integração via REST ou leitura direta de banco
- Endpoints de agregação que alimentam os gráficos — o front não calcula métrica
- Expõe o schema OpenAPI consumido pelo `/web` para gerar o client TS ([ADR-0005](../docs/adr/0005-comunicacao-rest-openapi.md))

**Regra que não pode ser esquecida:** toda consulta de dado de negócio filtra por `organization_id` (da sessão, nunca do cliente) e por `deleted_at is null` ([ADR-0014](../docs/adr/0014-escopo-por-empresa-organizations.md)). Por isso as queries vivem numa camada de repositório, não espalhadas pelos handlers — ver [CONTRIBUTING.md](../CONTRIBUTING.md).

## Padrão de Resposta de Erros da API

Para evitar exposição de dados sensíveis e facilitar o tratamento no front-end, todas as respostas de erro da API seguem um contrato único. O formato base é:

```json
{
  "code": "string_com_o_codigo_do_erro",
  "message": "Mensagem amigável que pode ser exibida ao usuário final",
  "fields": { "nome_do_campo": "motivo da falha" }
}
```

`fields` é opcional e aparece apenas no erro 422.

## Ambiente local e testes

Use Python 3.13 (também usado no container da API), Docker Compose e um ambiente virtual.
A partir da raiz do repositório:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r api/requirements-dev.txt
./scripts/test-api.sh
```

O script inicia apenas o PostgreSQL de testes, aguarda o healthcheck e executa toda a suíte. Em PowerShell, a partir da raiz:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r api/requirements-dev.txt
docker compose -p data-pilot-test -f docker-compose.test.yml up -d --wait db
cd api
$env:APP_ENV = "test"
$env:DATABASE_URL = "postgresql+psycopg://usuario_teste:senha_secreta@localhost:5433/uow_db"
python -m pytest tests
```

O PostgreSQL 17 de teste usa o nome de projeto Compose `data-pilot-test`, porta 5433 em loopback, usuário `usuario_teste` e banco `uow_db`, separados do PostgreSQL de desenvolvimento (porta 5432, volume `postgres_data`). São credenciais exclusivamente fictícias. O pytest rejeita URL ou ambiente não autorizados antes da coleta, sem exibir credenciais; se o banco não estiver rodando, os testes de integração falham em vez de serem ignorados. A URL de teste é usada por padrão na ausência de `DATABASE_URL`.

Para executar apenas os testes unitários e de API com fakes, sem iniciar o banco:

```bash
cd api
python -m pytest tests --ignore=tests/integration
```

Para verificar lint, no diretório `api`:

```bash
python -m ruff check .
```

### Fixtures de integração

- `db_session_factory`: SQLAlchemy `sessionmaker` sobre schema aleatório, migrado com `alembic upgrade head` antes de cada teste; removido no teardown.
- `db_session`: sessão SQLAlchemy desse schema.
- `user`, `organization` e `membership`: dados fictícios persistidos, com IDs retornados.
- `client`: TestClient HTTPS em processo, com dependency de sessão apontando para o mesmo schema; permite testar o login/cookie real.

Não existe SQLite nesses testes. A aplicação de migrations e a separação por schema permitem usar commits reais de Unit of Work; nada de um teste aparece em outro. Use essas fixtures em testes novos de repository, service e endpoint. Nunca substitua as migrations por `metadata.create_all()` para modelar o schema de produto.

Quando terminar, volte à raiz e encerre apenas a instância de teste:

```bash
docker compose -p data-pilot-test -f docker-compose.test.yml down -v
```

Não use esse comando no projeto de desenvolvimento ou produção. O `-v` remove volumes do projeto Compose de teste.

## CI

A GitHub Actions executa as mesmas verificações em cada pull request: Ruff,
migrations em PostgreSQL 17 vazio, comparação metadata/migrations (`alembic check`),
testes da API, ESLint, TypeScript e build do Next.js. Além disso, há smoke test
da stack Compose local em ambiente descartável. Não há deploy automático
nem uso de credenciais de produção.
