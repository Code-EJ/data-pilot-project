# Playbook de qualidade UX/UI — Trama

Proposta de processo complementar à [Definition of Done](./definition-of-done.md). Não altera ADRs, contrato ou escopo. Decisões substantivas de produto cabem ao coordenador.

## Missão e responsabilidade

O especialista de UX/UI responde pela qualidade visual e funcional final do Trama. O protótipo estabelece a identidade e a intenção, mas não é o teto de qualidade. O agente propõe refinamentos de composição, hierarquia, navegação, interação, legibilidade e acessibilidade, revisa cada entrega antes e depois da implementação e realiza uma auditoria transversal do produto ao final. O agente é independente de quem implementa a interface.

O produto deve parecer uma plataforma profissional de dados, com identidade própria, consistente e eficiente: evitar dashboards genéricos, decoração sem função, excesso de sombras e telas que pareçam pertencer a produtos diferentes. Mudanças de escopo, marca, contrato ou ADR exigem alinhamento do coordenador.

## Referências e precedência

- [Protótipo canônico](./Prototype/index.html): referência visual, fluxo e microcopy; o caminho real usa P maiúsculo.
- [Escopo](./product-scope.md), [contrato](./api-contract.md), [ADRs](./adr/README.md), [backlog](./backlog.md) e [DoD](./definition-of-done.md): requisitos e decisões aprovadas.
- [Especificação de importação](./import-spec.md), [métricas](./metrics.md): regras de negócio.
- OpenAPI da aplicação: descrição técnica do contrato implementado; divergências não são aprovadas silenciosamente.

O protótipo não autoriza funcionalidade adicional. Caso haja conflito, registrar as fontes, efeito, alternativas e recomendação; solicitar decisão antes da implementação dependente. O HTML externo salvo do Claude não é o protótipo autônomo.

## Direção visual e sistema compartilhado

Antes de implementar AUTH-06, estabelecer componentes e tokens reutilizáveis para evitar que cada agente invente padrões. Este guia é referência, não alteração unilateral da identidade.

| Elemento | Referência extraída do protótipo |
|---|---|
| Superfícies | fundo #F4F6F5, superfície #FFFFFF, secundária #EDF2F0 |
| Texto | principal #101A19, secundário #4B5A57 |
| Destaque | verde-petróleo #0B6B63, forte #084F49, suave #E1F0EC |
| Feedback | sucesso #0C8F3D, alerta #9A6400, erro #B23A2A |
| Tipografia | Georgia ou equivalente nos títulos; sans-serif no corpo; números tabulares em KPIs |
| Geometria | raios 6/10px; espaçamentos 16–22px; sidebar 236px |
| Responsividade | conteúdo 28px→18px, navegação horizontal abaixo de 900px, KPIs 4→2, gráficos empilhados |

A paleta deve ser auditada para contraste. O muted #7C8B87 tem 3,56:1 sobre branco e 3,28:1 sobre fundo; #5F706B é proposta de substituição. O sucesso #0C8F3D tem 4,19:1 sobre branco; #087631 é proposta para texto pequeno. Borda #C4D0CC tem 1,59:1 sobre branco; controles que dependem dela precisam de delimitação mais perceptível. Se houver tema escuro, auditar os dois temas. Preservar a personalidade visual.

Priorizar tokens semânticos, botões com hierarquia consistente, inputs, filtros, tabelas, badges, menus, modais, notificações e estados de carregamento/vazio/erro/dados. Uma ação principal por contexto; detalhes progressivos; tabelas compactas sem comprometer legibilidade; animações discretas quando esclarecem transições.

## Gate pré-implementação

Para cada card visual:
1. Identificar critérios de aceite, dependências e contrato estável.
2. Mapear telas, rotas, ações e componentes compartilhados, fluxos, campos, textos, validações e dados.
3. Definir diferenças entre Admin e Usuário; não atribuir autorização ao frontend.
4. Definir comportamento desktop/tablet e estados.
5. Apontar conflitos, melhorias concretas de estética/usabilidade e critérios mensuráveis.
6. Emitir parecer apto, apto com ressalvas ou bloqueado com evidências e decisões pendentes.

Nenhuma tela dependente começa antes do endpoint/contrato estáveis. A fundação visual reutilizável pode ser especificada em paralelo.

## Critérios por fluxo

| Card | Critérios e melhorias |
|---|---|
| AUTH-06 | Login/cadastro claros, labels, autocomplete, foco em erro, envio sem duplicação. O protótipo inclui usuário, recuperar senha, manter conectado e dados fictícios; fora do contrato do piloto. Usar nome/e-mail/senha, sessão de 8h e erro genérico. Confirmação local de senha não muda a API. |
| ORG-06 | Contexto da empresa ativa e perfil explícitos, cards de empresas, estado sem vínculo, troca de empresa invalida cache, filtros e respostas anteriores. Criação segue permissões; CRUD de dimensões não faz parte do piloto. |
| ORG-07 | Gestão de membros restrita a Admin, inclusão pelo e-mail exato, confirmação em mudança destrutiva, último Admin protegido pelo servidor. Corrigir microcopy: verificação de e-mail está fora do v1. |
| REG-04/07/08 | Filtros visíveis e fáceis de limpar, tabela densa legível, números alinhados, paginação, formato pt-BR, estados sem resultados, lançamento repetido eficiente, confirmar exclusão, scroll local da tabela, permissões respeitadas. |
| GOAL-04 | Grade de metas clara, distinguir ausência/zero, alteração pendente/valor persistido, cobertura e sugestões, leitura versus edição, preservar trabalho em falha. Totais da API. |
| IMP-10/11 | Upload por botão e dropzone acessíveis, amostra, mapeamento obrigatório, progresso real, contagens e rejeições. O protótipo promete pré-validação antes do envio, mas contrato prevê análise de cabeçalho/amostra e importação assíncrona. Não inventar contagens; alinhar esse fluxo antes da Sprint 7. |
| IMP-12 | Busca, status, filtros, paginação, detalhes e exportação de rejeições da organização ativa; status compreensíveis sem depender de cor. |
| DASH-06/07 | Hierarquia entre valor, unidade e comparação, quatro KPIs previstos, receita mensal, unidades, realizado/meta, filtros e importações recentes. Ausência não é zero; nenhuma agregação de negócio no front. Gráficos legíveis com alternativa textual/tabular; tooltip não é única fonte. |

## Gate pós-implementação

Evidências: commit e PR; aplicação executada; comparação com protótipo e critérios prévios; capturas 1440×900, 768×1024, 1024×768; perfis aplicáveis; carregando, vazio, erro e dados; testes de teclado, foco, labels, texto longo, overflow, respostas reais de API e falhas. Documentar tudo que não foi verificável.

Checklist:
- Identidade e componentes coerentes entre módulos, sem dados fictícios/controles demonstração.
- Layout sem overflow global indevido; ações principais claras; tabela com scroll próprio.
- Labels associados, erros próximos ao campo e anunciáveis; foco visível e ordem lógica.
- Modal com contenção e retorno de foco, Escape; upload e navegação operáveis sem mouse.
- Contraste suficiente, estados não dependem só de cor, alvos de toque confortáveis (44px recomendado).
- Estados de carregamento, vazio, erro e dados distintos; ação de recuperação quando apropriada.
- Sem dados de empresa anterior após troca; sem regras de negócio/autorização no navegador.
- Aprovação com base na interface real e evidências, não apenas screenshot estático.

## Severidade e decisão

- P0: fluxo crítico impossível, vazamento de empresa, ação não autorizada, dados ou métricas incorretos. Bloqueia aprovação.
- P1: requisito, usabilidade ou acessibilidade relevante, como tablet inutilizável, estado de erro ausente ou ação essencial inacessível pelo teclado. Corrigir antes de aprovar se compromete aceite/DoD.
- P2: refinamentos secundários, explicitamente registrados; gosto subjetivo isolado não é bloqueador.

Modelo de parecer: etapa (pré/pós), card, referências, commit/PR, fluxos/viewports/perfis/estados efetivamente verificados, tabela de achados com severidade/local/evidência/correção/critério, decisões pendentes, limitações, resultado.

## Integração e auditoria final

Fluxo de branches: feature/* ou fix/* → sprint/NN → validações técnicas e UX/UI → develop → PR develop → main para aprovação humana do coordenador. A main nunca recebe commits diretos. Na ausência de UI de produto, registrar revisão pós-design como não aplicável, não como aprovada.

Ao fim do projeto, o mesmo especialista audita navegação e consistência entre todos os módulos, verifica desktop/tablet, fluxos essenciais e todos os estados, pede correções e revisa novamente. O parecer visual final favorável exige que não existam falhas críticas ou relevantes contrárias à especificação. A revisão dos agentes não substitui a aprovação humana exigida pela DoD.
