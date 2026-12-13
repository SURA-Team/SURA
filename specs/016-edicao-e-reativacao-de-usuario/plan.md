# Plano de implementação: Edição e reativação de usuário

**Branch da spec**: `feat/SPEC-016-edicao-e-reativacao-de-usuario` | **Data**: 2026-12-13 | **Spec**: [spec.md](spec.md)

**Entrada**: especificação da funcionalidade em `specs/016-edicao-e-reativacao-de-usuario/spec.md`

**Observação**: este arquivo é do Tech Lead (ADR-039, item 4): as decisões técnicas da funcionalidade ficam aqui. Uma dúvida do dev durante a implementação indica que o plano precisa de ajuste.

## Resumo

A edição de outro usuário não entra (ADR-034): esta spec só confere que nenhuma rota ou tela a oferece. O trabalho é a reativação de usuário inativo, decidida no ADR-056 — Reativação de usuário ([PR #205](https://github.com/SURA-Team/SURA/pull/205), sem merge).

A abordagem está na [pesquisa](research.md):

- **Contrato**: operação nova `reactivateUser` (`POST /users/{id}/reactivate`), com `Idempotency-Key` obrigatória, o novo vínculo no corpo e uma resposta sem dados pessoais (D1); `issueTemporaryPassword` ganha a finalidade opcional `purpose` (D5).
- **`users-api`**: a reativação segue o padrão do convite — pendente, Auth API, confirmação —, com a diferença que o ADR-056 exige: vínculo, perfis e situação só mudam na confirmação (D2 e D3). Tabela nova `user_reactivations`, que serve de chave de repetição e de histórico funcional (D4). Permissão nova `users.users.reactivate`, sem escopo (D7).
- **`auth-api`**: na finalidade `reactivation`, apaga a senha definitiva, invalida a temporária, emite a nova, envia o e-mail próprio e revoga as sessões. A troca obrigatória passa a depender só da senha temporária vigente; `forgotPassword` passa a decidir pela situação do usuário; `resetPassword` invalida a temporária (D5 e D6). Sem migração.
- **Aplicativo**: botão "Reativar usuário" nos dois pontos que a SPEC-015 deixou prontos (D8 e D9), formulário novo de etapa única com confirmação e os estados USR 16.04 a 16.16 (D10 e D11).

## Contexto técnico

**Linguagem e versão**: Python 3.12 (`users-api` e `auth-api`); JavaScript no aplicativo React Native com Expo (`apps/mobile`).

**Dependências principais**: FastAPI, Pydantic v2, SQLAlchemy e Alembic; Expo Router, `expo-crypto` (já instalado) e Jest com `jest-expo`. Nenhuma dependência nova.

**Armazenamento**: PostgreSQL do `users-api` (ADR-001), com a tabela nova `user_reactivations` numa migração Alembic ([modelo de dados](data-model.md)). A Auth API usa as tabelas que já existem (credencial, senhas temporárias, sessões) e o Redis do cache de autorização (ADR-009), sem migração.

**Testes**: pytest em `tests/unit`, `tests/contract` e `tests/integration` do `users-api`; pytest em `tests/unit` e `tests/contract` do `auth-api`, onde os repositórios já são testados sobre SQLAlchemy em `tests/unit`, e a camada `tests/integration` do `auth-api`, criada nesta spec para o repositório da senha temporária contra um PostgreSQL de verdade, no padrão do `users-api` (variável de ambiente que liga o teste e banco criado pelas migrações); Jest no aplicativo. Casos em [contracts/casos-de-teste-de-reativacao.md](contracts/casos-de-teste-de-reativacao.md).

**Plataforma alvo**: serviços em contêiner gerenciado (ADR-002); aplicativo Android e iOS, ainda não publicado nas lojas.

**Partes afetadas**: `services/users-api`, `services/auth-api` e `apps/mobile`; contratos de Usuários e de Autenticação e Acessos; FEAT-USER-015 e Regras de negócio de Estrutura Organizacional.

**Metas de desempenho**: a reativação faz, no caminho feliz, uma consulta a Estrutura Organizacional e uma chamada à Auth API, como o convite. O botão do USR 15.30 faz uma consulta a `listUsers` com `pageSize=10`, só depois do 409 e só para quem tem as permissões.

**Restrições**: LGPD (a resposta da reativação não traz dados pessoais; auditoria sem CPF, endereço, e-mail ou senha); a senha anterior nunca volta a valer, nem entre duas gravações (ADR-056, item 2); nada aparece como concluído sem resposta de sucesso (FR-006).

**Escala e escopo**: 1 operação nova no `users-api`; 4 operações com comportamento alterado no `auth-api`; 1 tela nova e 2 pontos de entrada; 14 frames; 12 cenários de aceite.

## Verificação da constituição

*BLOQUEIO: precisa passar antes da pesquisa da Fase 0. Confira de novo depois do desenho da Fase 1.*

| Princípio | Situação | Como é atendido |
| --- | --- | --- |
| I. Spec primeiro | Passa, com ressalva | `spec.md` esclarecido em 2026-12-04 e 2026-12-09. Dois pontos de tela seguem como `[NEEDS CLARIFICATION]` (DEC-108, abaixo) e travam só as tarefas que os citam. Os ajustes do `spec.md` vão à PO (abaixo) |
| II. Contrato primeiro e compatível | Passa | Os dois contratos foram alterados neste PR, antes do código. `reactivateUser` é operação nova; em `issueTemporaryPassword`, o corpo é opcional, com `invitation` como padrão: o convite continua igual. Nada é removido. O aplicativo usa o mock enquanto o serviço não existe (ADR-021) |
| III. Serviços donos dos próprios dados | Passa | O `users-api` grava só no próprio banco e consulta Estrutura Organizacional e Auth API por API (`resolve_link` e `issueTemporaryPassword`), como no convite. Nenhum dado replicado novo |
| IV. Segurança, autorização e LGPD | Passa, com espera | A decisão de mão única (acesso, credencial e permissão) está no ADR-056, que espera merge no PR #205: o código que depende dele não recebe merge antes. A tabela nova (mudança de schema) é consequência do item 2 do mesmo ADR. A resposta da reativação não traz dados pessoais, para não exigir complemento do ADR-055 (D1). O botão do USR 15.30 não revela nada novo (D9). Nenhuma mensagem mostra o nome técnico da permissão |
| V. Auditoria e observabilidade | Passa | Eventos `UserReactivationRequested` e `UserReactivated` (ADR-008) e o registro da reativação separado da auditoria (ADR-029), sem dados pessoais (D4). A Auth API registra a finalidade, a invalidação da senha anterior e a revogação das sessões, sem a senha (D5). A correlação é propagada nas duas chamadas entre serviços, como no convite |
| VI. Testes em camadas | Passa | Os 12 cenários têm teste automatizado no `tasks.md`; o e-mail da reativação tem teste próprio. O banco tem teste de integração nos dois serviços: o `auth-api` ainda não tinha `tests/integration`, e esta spec cria o primeiro, para o repositório que muda (T055). A conferência visual é manual, por história, com o resultado na descrição do PR |
| VII. Telas e estados | Passa, com espera | Estados e frames no `spec.md`. O MCP do Figma não estava conectado nesta sessão: as tarefas de conferência abrem cada frame antes do código. O que o frame não desenha está na DEC-108 |
| VIII. Clientes sem regra de negócio | Passa | O aplicativo exige os campos para responder rápido e esconde o botão sem a permissão; o servidor valida o vínculo, a situação e a permissão |
| IX. Simplicidade | Passa | Sem serviço, dependência nem reorganização. Uma tabela nova, que é ao mesmo tempo chave de repetição e histórico (D4), e um template de e-mail (D6). O indicador de troca obrigatória usa o estado que já existe (D5) |

**Depois do desenho da Fase 1**: a verificação continua igual.

## Contratos e decisões do acervo

- **Contratos** (alterados neste PR, sem mexer no cabeçalho nem em `info.version`, C11):
  - [Contrato OpenAPI de Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml):
    - operação nova `reactivateUser` (`POST /users/{id}/reactivate`), `APROVADO_NAO_IMPLEMENTADO`, `x-sura-permissao: users.users.reactivate`, com 200, 400, 401, 403, 404, 409 (`USER_INVALID_STATE`, `JOB_TITLE_WITHOUT_ROLES` e `IDEMPOTENCY_KEY_REUSED`) e 503;
    - parâmetro `IdempotencyKey` e schemas `ReactivationInput`, `ReactivatedUser` e `ReactivationEnvelope`;
    - `inviteUser` e `inactivateUser` perdem as frases de `x-sura-pendencia` sobre a reativação; `USER_EMAIL_BELONGS_TO_INACTIVE_USER` e `InvitationConflict` citam `reactivateUser`; a descrição geral diz que o `admin` não volta pela reativação, e a tag `Usuários` cita a reativação.
  - [Contrato OpenAPI de Autenticação e Acessos](../../docs/04-contratos/openapi/autenticacao-e-acessos.openapi.yaml):
    - `issueTemporaryPassword`: corpo opcional `TemporaryPasswordIssueInput` (`purpose`: `invitation`, padrão, ou `reactivation`), efeitos da reativação, 409 por finalidade; passa a `AJUSTE_APROVADO`;
    - `login`: troca obrigatória com qualquer senha temporária, inclusive do `active` reativado; `AUTH_TEMPORARY_PASSWORD_EXPIRED` também para o reativado;
    - `forgotPassword`: o reativado sem senha definitiva redefine; o convidado, não;
    - `resetPassword`: invalida a senha temporária vigente;
    - `passwordChangeRequired` e `AUTH_PASSWORD_CHANGE_REQUIRED` citam a reativação.
  - Lint: `npx --yes @redocly/cli@latest lint` nos dois arquivos, válido em 2026-12-13 (os 2 avisos de componente não usado do contrato de Autenticação e Acessos já existiam).
- **Documentos alterados neste PR**: [FEAT-USER-015](../../docs/03-modulos/usuarios/features/feat-user-015-reativacao-de-usuario.md) (atores, fluxo, situação depois, perfis, exceções e pendências resolvidas) e [Regras de negócio de Estrutura Organizacional](../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (a pendência da reativação, depois da `RN-ORG-112`). A [Matriz de Permissões de Usuários](../../docs/03-modulos/usuarios/matriz-de-permissoes.md) ganha `users.users.reactivate` no PR #205, e não aqui.
- **ADRs**:
  - **Espera merge**: ADR-056 — Reativação de usuário ([PR #205](https://github.com/SURA-Team/SURA/pull/205)). Revisa o ADR-026 e completa o ADR-034. O código que o implementa não recebe merge antes dele; os links "PR #205" do acervo viram links para o ADR depois do merge (tarefa de acabamento).
  - **Seguidos**: ADR-001, ADR-005, ADR-006, ADR-007, ADR-008, ADR-010, ADR-011, ADR-012, ADR-014, ADR-016, ADR-019, ADR-021, ADR-025, ADR-026, ADR-029, ADR-030, ADR-031, ADR-034 e ADR-055 (a resposta da reativação fica fora da lista do item 1 porque não traz dados pessoais).
- **Decisões do Suricato**: DOC-072 e DEC-072 q3, na [aba Decisões](https://suricatotask.lovable.app/decisoes); DEC-108, rascunho abaixo.
- **Conflitos com PRs abertos** (AGENTS.md, "Como agir", item 5):

  | PR ou branch | Onde | Resolução recomendada |
  | --- | --- | --- |
  | #196, SPEC-015 (base desta pilha) | `UserDetails`, `InvitationForm`, `[id]/index.jsx`, `invite.jsx`, `users-service.*`, contrato de Usuários | Esta spec só passa `onReactivate` e `onReactivateInactive` (T047 e T039 da 015) e acrescenta uma função à fachada. As tarefas que dependem de código da 015 estão marcadas. No contrato, operações diferentes |
  | #199, SPEC-019 | Fachada `users-service.*` e contrato de Usuários (operações de opções) | `getReactivationOptions` nasce com a fonte de `getTransferOptions`; quem entrar depois troca a fonte sem mudar a assinatura, como no D7 da SPEC-015. No contrato, trechos diferentes |
  | #198, SPEC-018 | `UserDetails` (linha da transferência), `transferUser` | Sem conflito de texto previsto: a 016 mexe no bloco do inativo, a 018 no do ativo |
  | #197, SPEC-017 | `users-service.*` e contrato de Usuários (`ProfilePhotoStatus`, `CpfAttemptsExceeded`) | Trechos diferentes; o segundo a entrar junta os acréscimos |
  | Branch `feat/SPEC-010-bloqueios-de-inativacao` | ADR-026 (linha de "Revisão") e contrato de Usuários (`cancelPendingInvitations`, `countStructureUserLinks`, cabeçalho) | O ADR-056 já prevê: as revisões do ADR-026 são independentes, e o último PR a receber merge junta as linhas de "Revisão". A 016 não mexe no cabeçalho do contrato (C11) |
  | SPEC-013 (já na `dev`) | `inactivateUser` | Só a frase de `x-sura-pendencia` sobre a reativação sai; a da lista restritiva fica |
  | #205, ADRs | Matriz de Permissões de Usuários | A permissão entra lá; esta spec não duplica |

## Estrutura do projeto

### Documentação (desta funcionalidade)

```text
specs/016-edicao-e-reativacao-de-usuario/
├── spec.md
├── plan.md                                # Este arquivo
├── research.md                            # Fase 0: decisões D1 a D14
├── data-model.md                          # Fase 1: tabela nova, transições e estado de tela
├── quickstart.md                          # Fase 1: guia de validação
├── contracts/
│   └── casos-de-teste-de-reativacao.md    # Fase 1: casos por cenário e camada
└── tasks.md                               # Fase 2 (/speckit-tasks)
```

### Código-fonte (raiz do repositório)

```text
services/users-api/
├── alembic/versions/20261213_user016a_user_reactivations.py   # nova
├── src/users_api/
│   ├── domain/reactivation.py                    # novo: pedido, pendente, reativado
│   ├── domain/permissions.py                     # USERS_REACTIVATE, sem escopo
│   ├── domain/audit.py                           # UserReactivationRequested e UserReactivated
│   ├── application/user_reactivation_service.py  # novo: ordem do D2
│   ├── application/errors.py                     # IdempotencyKeyReusedError, ReactivationSupersededError
│   ├── infrastructure/postgres_reactivation_repository.py   # novo
│   ├── infrastructure/clients/ (cliente da Auth API com purpose)
│   └── api/ (reactivation.py novo, routes.py, schemas.py, errors.py, dependencies.py)
└── tests/ (unit, contract, integration)

services/auth-api/
├── src/auth_api/
│   ├── api/routes/auth.py e api/schemas/          # corpo opcional de issueTemporaryPassword
│   ├── application/temporary_password_service.py  # finalidade reactivation
│   ├── application/auth_service.py                # forgotPassword, verify, reset
│   ├── application/directory_user_repository.py   # situação crua do Serviço de Usuários
│   ├── domain/temporary_password.py e domain/audit.py
│   ├── infrastructure/repositories/ (credencial e senha temporária, Postgres e memória)
│   └── infrastructure/email_senders/ (reactivation_email_templates.py novo; invitation_email_senders.py)
└── tests/ (unit, contract e integration, esta nova)

apps/mobile/src/
├── app/users/[id]/reactivate.jsx            # nova
├── app/users/_layout.jsx, app/users/[id]/index.jsx, app/users/invite.jsx
├── features/users/user-reactivation.js      # novo: modelo do formulário e resultados
├── features/users/inactive-user-lookup.js   # novo: busca do inativo pelo e-mail (D9)
├── features/users/components/ReactivationForm/   # novo
├── services/users/ (users-service.api.js, users-service.js, users-service.mock.js)
├── services/permissions/permissions-service.js   # PERMISSIONS.USERS_REACTIVATE
└── services/http/errors.js                       # espera DEC-108 q1
```

**Decisão de estrutura**: a estrutura atual dos três projetos. Nenhum diretório novo de primeiro nível.

## Decisões aceitas de antemão

Todas de mão dupla: **Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-13)**. O motivo e como desfazer estão em cada item da [pesquisa](research.md).

| Item | Decisão |
| --- | --- |
| D1 | Corpo `ReactivationInput` com `officialLink`; resposta `ReactivatedUser` sem dados pessoais |
| D2 | Outra chave substitui a pendente; pendente substituída na confirmação responde 503; pendente com mais de 24 horas é descartada |
| D3 | O vínculo antigo vai para o histórico com o `ended_at` da última inativação e `ended_by` nulo |
| D5 | O indicador de troca obrigatória é a senha temporária vigente, sem coluna nova; `resetPassword` a invalida; `forgotPassword` decide pela situação |
| D9 | Botão do USR 15.30 pela busca do inativo em `listUsers`, só com e-mail igual (opção c) |
| D10 | Chave gerada na confirmação e mantida até uma edição; `getReactivationOptions` com a fonte de `getTransferOptions` |

## Pendências

### Decisão de tela (UX/UI): DEC-108, registrada em 2026-12-13 na [aba Decisões](https://suricatotask.lovable.app/decisoes)

Cada ponto trava só as tarefas que o citam no `tasks.md`. Até a resposta, fica o comportamento indicado.

- **Título**: SPEC-016 — textos da reativação sem frame.
- **DEC-108 q1 — Senha temporária vencida do reativado no login** `[NEEDS CLARIFICATION]`
  - **Contexto**: o reativado que não usa a senha temporária em 24 horas recebe `AUTH_TEMPORARY_PASSWORD_EXPIRED`, o mesmo código do convidado. O aplicativo mostra "Sua senha temporária venceu. Peça um novo convite…", que não vale para quem foi reativado e contradiz o e-mail da reativação, que manda tocar em "Esqueci minha senha" (ADR-056, item 5). O aplicativo não sabe, nessa hora, qual dos dois casos é.
  - **Pergunta**: qual texto o login mostra para a senha temporária vencida?
  - **Recomendação**: um texto único que sirva aos dois casos, por exemplo "Sua senha temporária venceu. Se você recebeu um convite, peça um novo a quem cuidou da sua contratação. Se o seu acesso foi reativado, toque em 'Esqueci minha senha'." **Motivo**: não muda o contrato, não revela nada a mais e não leva o reativado a pedir um convite que o sistema recusa.
- **DEC-108 q2 — Cargo sem perfil na reativação** `[NEEDS CLARIFICATION]`
  - **Contexto**: o servidor recusa com `JOB_TITLE_WITHOUT_ROLES` o cargo sem perfil, como no convite. Não há frame desse estado na página da SPEC-016. Até a resposta, o aplicativo mostra o USR 16.13, sem apresentar a reativação como concluída.
  - **Pergunta**: qual estado e texto a reativação mostra para cargo sem perfil?
  - **Recomendação**: o mesmo tratamento e texto do convite (seção 5.6 da [Especificação de UX/UI — Usuários](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md)), junto ao campo Cargo. **Motivo**: é o mesmo erro, com a mesma correção (vincular perfis ao cargo), e o formulário é "como o convite" (FR-016).

### Pedidos à UX/UI que não travam tarefa

Vão na descrição do PR, com a solução adotada:

- USR 15.30: quem tem `users.users.reactivate` sem `users.personalData.read` vê o aviso sem o botão, porque a busca não compara o e-mail para essa pessoa (D9);
- o texto do e-mail da reativação está no `spec.md`, sem frame próprio: a conferência usa o layout do EMAIL 01 do convite;
- a validação dos frames USR 16.04 a 16.16, que a nota da página marca como proposta, já está nas dependências do `spec.md`.

### Ajustes do `spec.md` (PO)

Aplicados no `spec.md` pelo Tech Lead em 2026-12-13; o item 5 cita a DEC-108 q2, ainda pendente. A lista era:

1. "Referências do acervo" (contrato) e a premissa "o contrato atual continua sem a operação": o contrato já tem `reactivateUser`, e as pendências de `inviteUser` e `inactivateUser` sobre a reativação saíram.
2. "Dependências entre specs" e a tabela de telas: a SPEC-015 está empilhada nesta branch (ADR-039, item 3, PR #196); tirar "(confirmar na trilha de specs)".
3. Cenário 1.3, "quando se abre o histórico do usuário": não existe tela nem operação de histórico do usuário. Recomendação: "quando se consulta o histórico funcional do usuário", verificado no registro da reativação; uma tela de histórico seria spec própria.
4. FR-016 e cenário 3.1: no USR 15.30, o botão aparece só para quem tem também `users.users.read` sem escopo, e só quando o inativo é encontrado pela busca do e-mail (D9).
5. "Estados das telas": acrescentar a resposta da DEC-108 q2 (cargo sem perfil) e o usuário não encontrado (o mesmo estado do detalhe da SPEC-015).

## Acompanhamento de complexidade

| Violação | Por que é necessária | Alternativa mais simples descartada porque |
|----------|----------------------|--------------------------------------------|
| O plano segue para as tarefas com dois `[NEEDS CLARIFICATION]` de tela (Fluxo de desenvolvimento, "Decisão que falta") | São um texto do login e um estado do formulário, e a decisão é da UX/UI. Por orientação do Tech Lead para o modo direto, cada ponto fica marcado na tarefa que depende dele, e essa tarefa não começa antes da resposta | Esperar as respostas pararia 12 cenários por causa de dois textos; decidir pela UX/UI contraria o AGENTS.md |
| Tabela nova `user_reactivations` (mudança de schema) | O item 2 do ADR-056 exige gravar a reativação como pendente antes da Auth API, e a repetição com a mesma chave precisa achar o pedido | Reaproveitar `invitation_sends` misturaria convite e reativação; guardar só no usuário perderia o histórico (`RN-ORG-148`) |
