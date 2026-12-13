# Plano de implementação: Usuários — lista, convite, detalhe e inativação

**Branch da spec**: `feat/SPEC-015-usuarios-lista-convite-e-detalhe` | **Data**: 2026-12-13 | **Spec**: [spec.md](spec.md)

**Entrada**: especificação da funcionalidade em `specs/015-usuarios-lista-convite-e-detalhe/spec.md`

**Observação**: este arquivo é do Tech Lead (ADR-039, item 4): as decisões técnicas da funcionalidade ficam aqui. Uma dúvida do dev durante a implementação indica que o plano precisa de ajuste.

## Resumo

As telas de Usuários já existem (TASK-USER-008). Esta spec as deixa iguais aos frames USR 15.01 a 15.59 e muda três coisas no servidor: o CPF, o e-mail e o telefone de outra pessoa saem mascarados para quem não tem `users.personalData.read`, a busca deixa de comparar o e-mail para essa pessoa, e o filtro "Convite pendente" vira uma só consulta, com total exato.

A abordagem está na [pesquisa](research.md):

- **Contrato**: três campos mascarados opcionais, `email` fora dos obrigatórios só onde a máscara vale, e o valor `pendingInvitation` no filtro de situação (D1 e D2).
- **`users-api`**: uma regra única de quem vê o dado completo, com as máscaras num módulo de domínio (D3 e D4). Sem tabela, coluna ou migração.
- **Aplicativo**: lista com "Mostrar mais" e filtros em folha inferior (D8 e D9); escopo do convite calculado pelas permissões e pelo próprio perfil (D6); detalhe em grupos; inativação com os textos novos, reaproveitando o bloco "Novo principal" da SPEC-013 (D10 e D11).
- **Convivência**: as opções de filtro e de convite continuam atrás de duas funções, e quem entrar depois entre esta spec e a SPEC-019 troca a fonte (D7). A SPEC-016 liga o botão "Reativar usuário" em dois pontos já previstos (D14).

## Contexto técnico

**Linguagem e versão**: Python 3.12 (`users-api`); JavaScript no aplicativo React Native com Expo (`apps/mobile`).

**Dependências principais**: FastAPI, Pydantic v2 e SQLAlchemy; Expo Router e Jest com `jest-expo`. Nenhuma dependência nova.

**Armazenamento**: PostgreSQL do `users-api` (ADR-001), só leitura nova da coluna `users.phone`, que já existe. Sem migração.

**Testes**: pytest em `tests/unit`, `tests/contract` e `tests/integration` do `users-api`; Jest no aplicativo. Casos em [contracts/casos-de-teste-de-usuarios.md](contracts/casos-de-teste-de-usuarios.md).

**Plataforma alvo**: serviço em contêiner gerenciado (ADR-002); aplicativo Android e iOS, ainda não publicado nas lojas.

**Partes afetadas**: `services/users-api` e `apps/mobile`; contratos de Usuários e de Autenticação e Acessos (neste, só o `x-sura-status` de uma operação). O `auth-api` não muda.

**Metas de desempenho**: "Convite pendente" passa de duas requisições a uma. A contagem prévia dos filtros usa `pageSize=1` e só sai depois de uma pausa na edição. Nenhuma consulta nova por item da lista.

**Restrições**: LGPD (o dado completo não chega ao aparelho de quem não tem a permissão); escopo do ADR-007 sem mudança; nada aparece como concluído sem resposta de sucesso (FR-023).

**Escala e escopo**: 3 operações alteradas no `users-api`; 4 telas e 59 frames; 38 cenários de aceite.

## Verificação da constituição

*BLOQUEIO: precisa passar antes da pesquisa da Fase 0. Confira de novo depois do desenho da Fase 1.*

| Princípio | Situação | Como é atendido |
| --- | --- | --- |
| I. Spec primeiro | Passa, com ressalva | `spec.md` esclarecido. Três pontos de tela seguem como `[NEEDS CLARIFICATION]` e travam só as tarefas que os citam; o resto da spec não depende deles (veja "Acompanhamento de complexidade") |
| II. Contrato primeiro e compatível | Passa | Contrato alterado neste PR, antes do código. Tirar `email` dos obrigatórios em `listUsers` e `getUser` é de mão única e está no ADR-055 (PR #205); o único consumidor é o aplicativo, não publicado. As demais mudanças são acréscimos |
| III. Serviços donos dos próprios dados | Passa | Só o `users-api`, com o próprio banco. Nomes e gestor continuam vindo de Estrutura Organizacional por API |
| IV. Segurança, autorização e LGPD | Passa, com espera | Máscara e busca aplicadas no servidor, com padrão mascarado (D3 e D4). O código espera o merge do ADR-055; a resposta da inativação espera o complemento dele (D5), e a mudança de `inactivateUser` no contrato sai do PR se o complemento não tiver merge antes. Nenhuma mensagem mostra o nome técnico da permissão |
| V. Auditoria e observabilidade | Passa | Nenhum evento muda. O texto da busca e os dados completos não vão para log |
| VI. Testes em camadas | Passa | Os 38 cenários têm teste automatizado previsto; máscaras em unitário, respostas em contrato, filtros em integração. A conferência visual é manual, por história |
| VII. Telas e estados | Passa, com pedidos à UX/UI | Estados na spec; frames conferidos pelo MCP do Figma em 2026-12-13. O que o frame não desenha está em "Pendências" |
| VIII. Clientes sem regra de negócio | Passa | O aplicativo trava campos e esconde ações para responder rápido; o servidor recusa o que estiver fora do escopo |
| IX. Simplicidade | Passa | Sem serviço, operação, dependência ou reorganização. Três componentes de tela novos, todos desenhados nos frames (D9) |

**Depois do desenho da Fase 1**: a verificação continua igual.

## Contratos e decisões do acervo

- **Contratos** (alterados neste PR, sem mexer no cabeçalho nem em `info.version`, C11):
  - [Contrato OpenAPI de Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml):
    - `listUsers`: `status` com `pendingInvitation` (`UserStatusFilter`), `search` só por nome sem a permissão, dados pessoais mascarados; sai da pendência a busca de convidados; `AJUSTE_APROVADO`;
    - `getUser`: dados mascarados, a própria pessoa sempre completa, `UserDetailEnvelope`, dois exemplos; sai a pendência do CPF; `AJUSTE_APROVADO`;
    - `inactivateUser`: `UserDetailEnvelope` e a regra de `getUser`, à espera do complemento do ADR; `AJUSTE_APROVADO`;
    - schemas: `User` (`maskedCpf`, `maskedEmail`, `maskedPhone`; `email` fora dos obrigatórios) e os novos `UserWithEmail`, `UserDetailEnvelope` e `UserStatusFilter`;
    - `UserEnvelope`, `TransferEnvelope` e os itens de `listInvitations` apontam para `UserWithEmail`, sem mudança no que devolvem.
  - [Contrato OpenAPI de Autenticação e Acessos](../../docs/04-contratos/openapi/autenticacao-e-acessos.openapi.yaml): `getCurrentUserPermissions` passa a `IMPLEMENTADO`.
- **Documentos alterados neste PR**: [Matriz de Permissões de Usuários](../../docs/03-modulos/usuarios/matriz-de-permissoes.md) (só `users.personalData.read`), [Especificação de UX/UI — Usuários](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md), [FEAT-USER-004](../../docs/03-modulos/usuarios/features/feat-user-004-consulta-e-edicao-de-usuarios.md) e [FEAT-USER-008](../../docs/03-modulos/usuarios/features/feat-user-008-busca-de-usuarios-e-perfis.md).
- **ADRs**:
  - **Espera merge**: ADR-055 — Mascaramento de dados pessoais em Usuários ([PR #205](https://github.com/SURA-Team/SURA/pull/205)). O código da máscara e da busca não recebe merge antes dele.
  - **A escrever**: complemento do ADR-055 para as respostas de `inactivateUser` e `transferUser` (D5). Rascunho em "Pendências".
  - **Seguidos**: ADR-001, ADR-007, ADR-010, ADR-011, ADR-012, ADR-016, ADR-019, ADR-021, ADR-025, ADR-026, ADR-030, ADR-034 e ADR-040.
- **Decisões do Suricato**: DOC-056, DOC-057, DOC-072, DEC-012, DEC-072 (q1 a q6), DEC-078 (q1, nomes nos textos) e DEC-099 (rascunho), na [aba Decisões](https://suricatotask.lovable.app/decisoes).
- **Conflitos com PRs abertos** (AGENTS.md, "Como agir", item 5):

  | PR | Onde | Resolução recomendada |
  | --- | --- | --- |
  | #199, SPEC-019 | Contrato (operações novas), `invite.jsx`, `InvitationForm`, `users/index.jsx`, `UserFilterPanel`, `users-service.*`, seções 5.1 e 9 da UX/UI, FEAT-USER-008 | D7: as funções de opções não mudam de assinatura; o segundo a entrar troca a fonte e mantém os estados USR 19.01 a 19.07 |
  | #195, SPEC-016 | Empilhada nesta branch: `UserDetails`, `InvitationForm`, contrato | Liga os dois pontos do D14 depois do planejamento desta spec; a regra de um nível de empilhamento vale |
  | #198, SPEC-018 | `UserDetails` (atalho da transferência), `TransferEnvelope`, `api/transfer.py` | A 015 põe a linha "Transferir usuário" do USR 15.36; a 018 só muda o destino dela. A máscara na resposta é do complemento do ADR |
  | #197, SPEC-017 | `api/self_registration.py`, schema `User` | `getMyProfile` continua completo: o teste de regressão da T003 protege |
  | #194, SPEC-014 | Convite, com o rascunho | Entra depois; o formulário não guarda nada até lá |
  | #205, ADRs | Matriz de Permissões de Usuários | Linhas diferentes; sem conflito de texto previsto |
  | #187, governança | Modelo de tarefas | O `tasks.md` já traz uma conferência com o Figma por história |

## Estrutura do projeto

### Documentação (desta funcionalidade)

```text
specs/015-usuarios-lista-convite-e-detalhe/
├── spec.md
├── plan.md                             # Este arquivo
├── research.md                         # Fase 0: decisões D1 a D15
├── data-model.md                       # Fase 1: objetos de leitura, máscaras e estado de tela
├── quickstart.md                       # Fase 1: guia de validação
├── contracts/
│   └── casos-de-teste-de-usuarios.md   # Fase 1: casos por cenário e camada
├── checklists/requirements.md
└── tasks.md                            # Fase 2 (/speckit-tasks)
```

### Código-fonte (raiz do repositório)

```text
services/users-api/
├── src/users_api/
│   ├── domain/personal_data.py                  # novo: máscaras e quem vê o dado completo
│   ├── domain/user_query.py                     # phone, statuses, search_email, UserStatusFilter
│   ├── domain/invitation.py                     # Inviter.name_is_email
│   ├── domain/permissions.py                    # descrição de users.personalData.read
│   ├── application/user_queries.py              # liga a busca por e-mail pela permissão
│   ├── infrastructure/postgres_user_directory.py    # telefone, conjunto de situações, busca
│   ├── infrastructure/postgres_invitation_repository.py   # name_is_email
│   └── api/ (schemas.py, routes.py, transfer.py, self_registration.py)
└── tests/ (unit, contract, integration)

apps/mobile/src/
├── app/users/ (index.jsx, invite.jsx, [id]/index.jsx, [id]/inactivate.jsx)
├── components/ui/ (BottomSheet novo; InlineAlert e DiscardChangesModal com propriedades opcionais)
├── features/users/
│   ├── invitation-scope.js, user-list-pages.js                 # novos
│   ├── invitation-form-model.js, user-list-model.js, user-presentation.js, user-inactivation.js
│   └── components/ (JobTitleSheet e OfflineRetryBanner novos; InvitationForm, InvitationSent,
│                    LoadStates, LockedField, UserCard, UserDetails, UserFilterPanel)
├── hooks/useUserPermissions.js                                 # expõe grants e link
└── services/ (http/network-failure.js novo; users/users-service.*, users/user-status.js, mocks)
```

**Decisão de estrutura**: a estrutura atual dos dois projetos. Nenhum diretório novo de primeiro nível.

## Decisões aceitas de antemão

Todas de mão dupla: **Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-13)**. O motivo e como desfazer estão em cada item da [pesquisa](research.md).

| Item | Decisão |
| --- | --- |
| D1 | Schemas `UserWithEmail` e `UserDetailEnvelope`, para só `getUser`, `listUsers` e `inactivateUser` perderem a garantia do `email` |
| D3 | Módulo único de máscaras, com padrão mascarado; formato inesperado omite o campo; `invitedBy` segue a regra |
| D7 | Funções de opções sem mudar de assinatura; chave ausente oculta o filtro; quem entrar depois troca a fonte |
| D8 | "Mostrar mais" com 10, contagem prévia, ordem como em Arquivos; período conta como um filtro |
| D9 | `BottomSheet`, `JobTitleSheet`, `OfflineRetryBanner` e propriedades opcionais; sem seletor de data |
| D10 | 403 de quem tem a permissão mostra o texto da trava de cargo e recarrega as permissões |
| D12 | `isNetworkFailure` separa "Sem internet"; repetir não pede de novo a confirmação já dada |
| D14 | `onReactivate` e `onReactivateInactive`, que não mostram nada sem a SPEC-016 |

## Pendências

### Decisões de tela (UX/UI e PO), a registrar na aba Decisões

Cada ponto trava só as tarefas que o citam no `tasks.md`. Até a resposta, fica o comportamento de hoje.

- **DEC A — Sair do convite com alterações** `[NEEDS CLARIFICATION]`
  - **Contexto**: a DEC-099 q2 diz que, até o merge da SPEC-014, "Cancelar" no cadastro sai sem pop-up de descarte. O FR-012, o cenário 2.10 e o USR 15.21 pedem o pop-up no convite, e o aplicativo já o mostra.
  - **Pergunta**: no convite, sair com dados preenchidos mostra o USR 15.21 ou sai direto?
  - **Recomendação**: mostrar o USR 15.21 no convite. **Motivo**: sem rascunho, sair apaga tudo o que foi digitado; o frame existe e já está no aplicativo; a inativação e a transferência fazem igual.
- **DEC B — Lista de usuários: busca e convites pendentes** `[NEEDS CLARIFICATION]`
  - **Contexto**: o USR 15.01 mostra "Buscar por nome ou e-mail", mas quem não tem `users.personalData.read` só busca por nome (ADR-055). E o frame não traz o botão "Convites pendentes", que hoje é a única entrada permanente da tela de convites.
  - **q1**: qual o texto da busca para quem não tem a permissão? **Recomendação**: "Buscar por nome". **Motivo**: o texto do frame prometeria uma busca que não acontece.
  - **q2**: por onde se chega aos convites pendentes? **Recomendação**: manter o botão na lista, abaixo da busca, só para quem convida. **Motivo**: sem ele, a tela só abre pelo erro do USR 15.29.
- **DEC C — Textos da inativação com gênero** `[NEEDS CLARIFICATION]`
  - **Contexto**: os USR 15.47, 15.49 e 15.51 dizem "ela sairá das listas", "foi inativada" e "continua ativa". O cadastro não guarda gênero.
  - **Pergunta**: quais textos valem para qualquer pessoa?
  - **Recomendação**: "O acesso será bloqueado e o usuário sairá das listas. O histórico é mantido e dá para reativar depois."; título "Usuário inativado" com "O acesso de <nome> foi bloqueado. O histórico continua disponível e dá para reativar quando quiser."; e "O sistema não respondeu. O acesso de <nome> continua ativo. Você pode tentar novamente sem problema." **Motivo**: mesma saída da SPEC-013 no PROP 13.27.

### ADR a escrever (mão única, LGPD): complemento do ADR-055

- **Decisão proposta**: as respostas de `inactivateUser` e `transferUser` seguem a regra de `listUsers` e `getUser`: sem `users.personalData.read`, o CPF, o e-mail e o telefone de outro usuário só vêm mascarados.
- **Contexto**: as duas devolvem hoje o e-mail completo, e as permissões `users.users.inactivate` e `users.users.transfer` podem ser dadas sem a de dados pessoais.
- **Consequência**: `email` deixa de ser garantido nas duas respostas; o aplicativo não o usa nelas. `TransferEnvelope` passa a `User`.
- **Alternativa**: retirar os dados pessoais das duas respostas (muda mais campos e obriga nova consulta).
- **Onde**: o caminho mais curto é acrescentar as duas operações ao item 1 do ADR-055, enquanto o PR #205 está aberto.
- **Sem o complemento até o merge do PR #196**: a mudança de `inactivateUser` sai do contrato, e o resto da spec segue (T058).

### Pedidos à UX/UI que não travam tarefa

Vão na descrição do PR, com a solução adotada:

- USR 15.01: "Nome" com uma seta simples não mostra os critérios nem a direção da DOC-056 (D8);
- USR 15.03: o card do inativo mostra cargo, setor e propriedade, que o contrato não devolve (`RN-USER-82`): o card fica só com nome e situação;
- USR 15.08: "Limpar (2)" conta as duas datas, e os USR 15.07 e 15.09 contam o período como um (D8);
- campos de data com ícone de calendário, sem seletor de data no aplicativo (D9);
- USR 15.20, 15.26, 15.27, 15.50, 15.56 e 15.57: nomes com artigo, no lugar da forma da DEC-078 q1 (D11);
- a nota da página ainda mostra a máscara `ma***@`.

### Ajustes do `spec.md` (PO)

O `spec.md` não foi alterado neste planejamento. A lista vai na descrição do PR: retirar "Rascunho salvo" (cenário 2.1, FR-007, tabela de estados e premissa; DEC-099); incluir os USR 15.56 a 15.59 na tabela de telas e no SC-001 e retirar o aviso "Telas sem frame"; corrigir as duas frases que dizem que o contrato só muda no detalhe; atualizar a dependência da SPEC-013, que já tem merge; e aplicar as respostas das DECs A a C.

## Acompanhamento de complexidade

| Violação | Por que é necessária | Alternativa mais simples descartada porque |
|----------|----------------------|--------------------------------------------|
| O plano segue para as tarefas com três `[NEEDS CLARIFICATION]` de tela (Fluxo de desenvolvimento, "Decisão que falta") | São textos e um pop-up isolados, e a decisão é da UX/UI. Por orientação do Tech Lead para o modo direto, cada ponto fica marcado na tarefa que depende dele, e essa tarefa não começa antes da resposta | Esperar as respostas pararia 38 cenários por causa de três; decidir pela UX/UI contraria o AGENTS.md |
