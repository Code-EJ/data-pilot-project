# Convenções de persistência (BASE-01 / BASE-02)

A fonte de verdade do schema é o histórico de migrations Alembic. `app.infrastructure.models.Base.metadata` reflete a migration inicial e é a referência para futuras migrations. Nunca use `create_all()` na inicialização do servidor.

- Use `Mapped` / `mapped_column` e constraints e índices nomeados, conferindo as migrations. A relação física entre tabelas é representada pelas FKs; não introduza navegação implícita por relacionamentos ORM, para exigir filtros explícitos nos repositórios.
- Entidades em `app.domain.entities` são Python puro, sem `Session`, ORM, FastAPI ou DTO. Conversões explícitas moram em `app.infrastructure.mappers`; converta apenas na fronteira do repositório. Repositórios de domínio continuam interfaces, serviços recebem o UoW abstrato.
- A sessão vem da dependency `get_session`, usada uma vez por requisição; `get_uow` empresta a mesma sessão aos repositórios. Somente o caso de uso confirma (commit); saída sem commit ou com falha desfaz mudanças pendentes. A dependency sempre fecha a sessão.
- As consultas a dados de negócio devem aplicar `organization_id` autenticado. `sales_records` exige também `deleted_at IS NULL`; as tabelas que não possuem a coluna não a consultam. Nunca confie apenas em FKs simples para validar que dimensões ou batches pertencem à mesma organização: o repositório/caso de uso deve confirmar explicitamente o escopo do relacionamento.
- A migration inicial usa `BIGINT` para identificadores, `NUMERIC(12,2)` para valores (Python `Decimal`), `DATE` para datas de venda e `TIMESTAMP WITH TIME ZONE` para timestamps de auditoria. Não converta valores monetários para float.
- Modelos novos ou mudanças exigem migration revisada, testes no PostgreSQL e conversões explícitas quando consumidos pelo domínio. Não adicione colunas ad hoc ou crie tabelas fora do Alembic.

Para comparar metadados e banco migrado, execute `alembic check` na API contra a base de testes migrada. Nunca use banco de produção para testar migrations.
