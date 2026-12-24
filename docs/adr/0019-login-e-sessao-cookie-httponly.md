# 0019. Autenticação via Login e Sessão Stateless em Cookie HttpOnly ([AUTH-03])

Data: 2026-12-08 · Sprint 2 — Conta e sessão  
Dependências: `AUTH-01` (Repositório de usuário), `BASE-03` (Unit of Work), `BASE-04` (Erro padronizado) e `BASE-05` (Dependência de autenticação JWT)

## Status

Aceita

---

## 1. Contexto e Problema

A [ADR-0006](./0006-autenticacao-jwt-fastapi.md) definiu que autenticação e sessão vivem inteiramente na API FastAPI, com JWT mínimo (`sub` e `exp` de 8 horas) trafegando em cookie `httpOnly`. Com a fundação da Sprint 1 concluída (`BASE-03` Unit of Work, `BASE-04` envelope padronizado de erros e `BASE-05` `create_access_token` / `current_user`), era necessário implementar o fluxo de login (`POST /api/v1/auth/login`) resolvendo quatro pontos técnicos:

1. **Proteção contra XSS e vazamento de credenciais:** O token não pode ser retornado no corpo JSON para armazenamento em `localStorage`, nem a senha em texto puro pode vazar em logs ou *tracebacks* de validação.
2. **Prevenção de Enumeração de Contas e Timing Attacks:** Responder códigos/mensagens distintas para e-mail inexistente versus senha errada — ou responder mais rápido quando a conta não existe por não executar `bcrypt` — permite inferir usuários cadastrados.
3. **Alinhamento estrito à Clean Architecture / DDD (`ADR-0018` e `BASE-03`):** O serviço de login deve operar exclusivamente através dos contratos `AbstractUnitOfWork` e `UserRepository`, mantendo SQLAlchemy restrito à camada `infrastructure`.
4. **Conformidade com `BASE-04` e `BASE-05`:** Falhas de autenticação e validação devem sair no envelope `{code, message, fields?}`, e o cookie emitido no login deve usar o mesmo `settings.jwt_cookie_name` (`access-token`) e formato de token consumido por `current_user`.

---

## 2. Decisões de Arquitetura e Segurança

### 2.1. Clean Architecture, DDD e Integração com Unit of Work (`BASE-03`)

- **Domínio (`api/app/domain/`):** Define a entidade imutável `User`, o contrato `UserRepository.get_by_email(email: str) -> User | None`, a exceção `InvalidCredentialsException(DomainException)` (`status_code=401`, `code="unauthorized"`, `message="Credenciais inválidas"`) e o atributo `users: UserRepository` em `AbstractUnitOfWork`, sem qualquer dependência de FastAPI ou SQLAlchemy.
- **Infraestrutura (`api/app/infrastructure/`):**
  - `SqlAlchemyUserRepository` executa consulta `SELECT` na tabela `users` usando SQLAlchemy 2.x Core (`sa.func.lower(email)`) e mapeia o resultado para a entidade `User`.
  - `SqlAlchemyUnitOfWork.__enter__` instancia `self.users = SqlAlchemyUserRepository(self.session)` compartilhando a mesma `Session` transacional.
  - `password.py` encapsula `passlib` (`bcrypt`) e `dummy_verify()` (`simulate_password_verification`).
  - `jwt.py` (`BASE-05`) permanece como fonte única para `create_access_token(user_id: int)` e `decode_access_token(token: str) -> int`.
- **Aplicação (`api/app/application/`):**
  - `LoginRequestDTO` valida `EmailStr`, normaliza `email` via `@field_validator("email", mode="before")` (`strip().lower()`) e marca `password` com `repr=False` para impedir exposição em logs.
  - `LoginService` recebe `AbstractUnitOfWork` no construtor e realiza a leitura dentro de `with self._uow:`, sem disparar `commit()` em operação somente leitura e garantindo fechamento/rollback em falhas.

### 2.2. Mitigação de Timing Attacks e User Enumeration (`dummy_verify`)

Quando `uow.users.get_by_email(dto.email)` retorna `None` ou encontra usuário sem `password_hash` preenchido, `LoginService.authenticate` executa `simulate_password_verification()` (`pwd_context.dummy_verify()`), consumindo tempo equivalente a uma verificação real de hash bcrypt antes de levantar `InvalidCredentialsException`. Tanto usuário inexistente quanto senha incorreta retornam exatamente:

```json
HTTP/1.1 401 Unauthorized
{
  "code": "unauthorized",
  "message": "Credenciais inválidas"
}
```

### 2.3. Cookie `HttpOnly` e Resposta `204 No Content`

O endpoint `POST /api/v1/auth/login` (`api/app/api/controllers/auth_controller.py`) retorna `204 No Content` com corpo vazio (`b""`) e injeta o JWT exclusivamente no cabeçalho `Set-Cookie`:

| Diretiva | Configuração (`Settings`) | Finalidade |
|---|---|---|
| Nome | `settings.jwt_cookie_name` (`"access-token"`) | Alinhado com `current_user` (`BASE-05`) e futura rota de logout (`AUTH-04`). |
| `HttpOnly` | `True` | Bloqueia acesso via `document.cookie` (mitigação contra XSS). |
| `Secure` | `settings.jwt_cookie_secure` (`True` padrão) | Exige TLS em produção; ajustável via `JWT_COOKIE_SECURE=false` em desenvolvimento local HTTP. |
| `SameSite` | `settings.jwt_cookie_samesite` (`"lax"` padrão) | Mitigação de CSRF mantendo compatibilidade com navegação normal. |
| `Max-Age` | `settings.jwt_expiration_seconds` (`28800`) | Expiração síncrona de 8 horas entre cookie e claim `exp` do JWT, sem refresh automático no v1. |
| `Path` | `settings.jwt_cookie_path` (`"/"`) | Garante envio em toda a API e remoção consistente no logout (`AUTH-04`). |

---

## 3. Alternativas Consideradas

- **Retornar o JWT no corpo JSON para armazenamento no navegador (`localStorage`):** Descartada. Expõe o token de sessão a ataques XSS.
- **Usar um endpoint isolado fora da estrutura `api/app/`:** Descartada. Fragmentaria os handlers de erro (`BASE-04`), configurações (`Settings`) e validação de sessão (`current_user` da `BASE-05`).
- **Retornar `404` para e-mail não encontrado:** Descartada. Permitiria enumerar contas cadastradas na base.

---

## 4. Fluxo da Requisição

```mermaid
sequenceDiagram
    autonumber
    participant C as Cliente (Browser / TestClient)
    participant D as LoginRequestDTO (Pydantic)
    participant A as AuthController (POST /api/v1/auth/login)
    participant S as LoginService (Application)
    participant U as AbstractUnitOfWork (BASE-03)
    participant P as Password/JWT (Infrastructure)

    C->>D: POST JSON { email, password }
    D->>D: normalize_email (strip + lower) & valida EmailStr
    D->>A: DTO validado (password com repr=False)
    A->>S: authenticate(dto)
    S->>U: with self._uow: users.get_by_email(dto.email)

    alt Usuário não encontrado ou sem hash
        U-->>S: None / hash vazio
        S->>P: simulate_password_verification() [dummy_verify]
        S-->>A: InvalidCredentialsException (401)
        A-->>C: 401 { code: "unauthorized", message: "Credenciais inválidas" }
    else Usuário encontrado
        U-->>S: Entidade User
        S->>P: verify_password(dto.password, user.password_hash)
        alt Senha incorreta
            P-->>S: False
            S-->>A: InvalidCredentialsException (401)
            A-->>C: 401 { code: "unauthorized", message: "Credenciais inválidas" }
        else Senha válida
            P-->>S: True
            S->>P: create_access_token(user.id)
            P-->>S: JWT (claims: sub, exp=8h)
            S-->>A: token
            A-->>C: 204 No Content (corpo vazio) + Set-Cookie: access-token=...; HttpOnly; Max-Age=28800; Path=/; SameSite=lax; Secure
        end
    end
```

---

## 5. Critérios de Aceite e Estratégia de Validação (`tests/test_auth_login.py`)

| Critério de Aceite | Cobertura em `api/tests/test_auth_login.py` |
|---|---|
| Normalização de e-mail (`strip().lower()`), validação e proteção `repr=False` | `TestLoginRequestDTO` (5 testes) |
| Hashing bcrypt, `dummy_verify` e payload JWT estrito `{"sub", "exp"}` | `TestSecurityAndJwt` (3 testes) |
| Fluxos de `LoginService`, timing constante e ciclo de vida UoW + SQLAlchemy | `TestLoginService` (6 testes, incluindo SQLite em memória) |
| Endpoint `204 No Content`, corpo vazio, `Set-Cookie`, erros `401`/`422` (`BASE-04`) e E2E com `current_user` (`BASE-05`) | `TestAuthEndpoint` (6 testes) |

### Estratégia do Teste End-to-End com `https://testserver` (RFC 6265)

Como `settings.jwt_cookie_secure` assume `True` por padrão, clientes HTTP em conformidade com a **RFC 6265 (Seção 5.2.5)** ignoram o armazenamento e o reenvio de cookies marcados como `Secure` em URLs `http://`. Na *fixture* `auth_client`, o `TestClient(app, base_url="https://testserver")` simula transporte TLS, permitindo validar fielmente o ciclo completo: chamada não autenticada (`401`) → `POST /api/v1/auth/login` (`204` com cookie `access-token` `Secure`) → consumo da rota protegida com `Depends(current_user)` (`200 OK` com `{"user_id": 7}`).

---

## 6. Consequências

- **Positivas:** Proteção contra XSS (`HttpOnly`), neutralização de enumeração por tempo/mensagem, compatibilidade nativa com `current_user` (`BASE-05`) e `domain_exception_handler` (`BASE-04`), e alta testabilidade sem banco externo.
- **Trade-offs aceitos:** Sem lista de revogação no servidor durante a janela de 8 horas e necessidade de `JWT_COOKIE_SECURE=false` quando executado localmente sobre HTTP sem proxy TLS.

## 7. Complemento da Sprint 2 — cadastro, perfil e logout

- AUTH-01: o repositório cria a conta com e-mail normalizado e devolve o ID gerado pelo PostgreSQL, sem possuir o commit. A constraint global `uq_users_email` resolve concorrência entre inserções normalizadas; somente essa violação é traduzida para conflito `409`. O UoW desfaz toda a transação em erro.
- AUTH-02: cadastro cria conta pública e retorna `201` com `id/name/email`, sem iniciar sessão. O fluxo web pode encadear o login. O limite de senha é de 8 caracteres no cadastro e, para ambos os formulários, no máximo 72 bytes UTF-8 (bcrypt não pode truncar a senha); caracteres NUL são inválidos. Espaços de senha são preservados.
- AUTH-04: logout expira o mesmo cookie, com `204` idempotente mesmo se a sessão for inválida/expirada. Sem cookie enviado, a saída é um no-op. Trata-se somente de remoção local do cookie; não há lista de revogação.
- AUTH-05: perfil exige cookie válido e conta existente, retorna `id/name/email`. O enriquecimento por empresas pertence a ORG-03 (Sprint 3).
- Em produção, `JWT_COOKIE_SECURE` é obrigatório e SameSite deve ser Lax ou Strict. HTTP sem Secure é permitido exclusivamente em ambiente não produtivo.
