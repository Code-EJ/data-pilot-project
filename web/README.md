# web

Front-end em Next.js (TypeScript), operado **em modo SPA**. Ver [ADR-0002](../docs/adr/0002-frontend-nextjs-spa.md).

Responsabilidades:

- UI dos módulos de identidade, ingestão e dashboards — o protótipo de referência está em [`docs/Prototype/index.html`](../docs/Prototype/index.html)
- Fluxo de entrada: login → tela "Suas empresas" → aplicação dentro da empresa escolhida
- Envia a empresa ativa em cada requisição; a API é quem confirma o vínculo e resolve o perfil ([ADR-0006](../docs/adr/0006-autenticacao-jwt-fastapi.md))
- Chamadas diretas à `/api` pelo client TS gerado do OpenAPI ([ADR-0005](../docs/adr/0005-comunicacao-rest-openapi.md))
- Exibe ou esconde elementos conforme o perfil retornado pela API — conveniência de UI, **nunca** garantia de segurança ([ADR-0009](../docs/adr/0009-rbac-dois-perfis.md))

Não faz parte deste projeto:

- Route Handlers (`app/api/**`) como camada de agregação ou repasse
- Busca de dados de domínio em Server Components ou Server Actions
- Qualquer acesso a banco ou ORM
- Regra de negócio (validação de formulário para feedback ao usuário é permitida; decisão de negócio não)


## Verificações locais

Use Node 22 (a mesma versão do container e da CI). A partir de `web`:

```bash
npm ci
npm run lint
npm run typecheck
npm run build
```

Use o lockfile versionado e não regenere dependências durante a CI.
A CI executa essas verificações em cada pull request, sem deploy.


## Conta e sessão — Sprint 2 (AUTH-06)

Abra `http://localhost:3000` após iniciar o Compose. A interface usa diretamente
`http://localhost:8000/api/v1/auth/*`; `127.0.0.1` também funciona desde que
seja utilizado consistentemente para web e API (cookie vinculado ao host).
Em desenvolvimento, mantenha o frontend e a API na mesma origem de site e use
o CORS explícito da API. O ambiente local HTTP desativa o atributo Secure do cookie
exclusivamente no desenvolvimento; em produção use HTTPS e o proxy same-origin
da ADR-0008, com Secure habilitado.

- `/entrar`: login via cookie HttpOnly; senha incorreta e conta inexistente
  recebem o mesmo erro. A sessão dura 8 horas, sem renovação.
- `/criar-conta`: cadastro retorna 201 e encaminha ao login; confirmação de
  senha é verificação local, nunca enviada à API.
- `/empresas`: confirma a sessão diretamente em `GET /auth/me`,
  exibe os dados públicos reais e oferece logout. O seletor e os vínculos
  de empresas serão implementados na Sprint 3; nenhum dado de empresa é simulado.
- Todas as chamadas usam `credentials: "include"`; nenhum JWT é lido,
  exibido ou persistido pelo JavaScript.

Para uma origem de API diferente no desenvolvimento, copie `.env.example` para
`.env.local` e defina `NEXT_PUBLIC_API_ORIGIN` (por exemplo,
`http://localhost:8001`). Esta configuração é **pública** e integrada ao bundle
pelo Next durante dev/build; nunca use para chaves ou segredos.
Configure na API `CORS_ORIGINS` com a origem exata do frontend.
Sem override, o cliente usa a porta 8000 em HTTP loopback; fora desse cenário,
usa caminhos same-origin para o proxy de produção.

### Contrato OpenAPI

Os tipos de autenticação são derivados do OpenAPI real publicado pela FastAPI:

```bash
npm run gen:api
# Ou gerar do JSON exportado pelo backend:
npm run gen:api -- /caminho/para/openapi.json
```

Versione `lib/api/schema.generated.ts` junto às mudanças de contrato.
O código gerado não deve ser alterado à mão. O client tipa os quatro endpoints
de autenticação implementados e valida respostas públicas/envelope de erros;
o client dos registros e demais módulos será evoluído conforme o backlog.

### Verificação manual de aceite

Com um banco de desenvolvimento descartável:

1. Entrar e Criar conta em desktop (1440 px), tablet (768/1024 px) e largura
   estreita (320 px); verificar labels, foco por teclado e ausência de overflow.
2. Submeter cadastro vazio, inválido e senha diferente: erros de campo e foco.
3. Criar uma conta de teste, confirmar mensagem de sucesso no login; repetir
   cadastro e verificar 409, apenas nome/e-mail preservados e senhas limpas.
4. Testar credenciais incorretas (401), falha de rede, envio em andamento e
   submissão duplicada; verificar recuperação do formulário.
5. Entrar corretamente, confirmar /me e atualizar /empresas. Em DevTools,
   verificar HttpOnly, cookie no host correto e ausência de token em storage.
6. Sair, verificar que o cookie foi removido e /empresas redireciona ao login.

### Manutenção de dependências

Next.js e eslint-config-next foram atualizados na linha 15 de manutenção LTS
(15.5.31, [release de segurança de dezembro de 2026](https://nextjs.org/blog/december-2026-security-release));
React e ReactDOM permanecem alinhados na linha 19.1 (19.1.10).
O lockfile também atualiza Sharp na faixa expressamente suportada pelo Next.
Como o piloto usa apenas vetores estáticos de marca, o otimizador de imagens
do servidor está desabilitado; reavalie essa configuração ao introduzir imagens.
O override restrito do PostCSS sob Next mantém a linha 8 com as correções de
segurança, sem alterar o major do framework. Remova o override quando uma
atualização suportada do Next incluir o PostCSS corrigido.
Use `npm audit` e as verificações acima antes de alterar dependências.
