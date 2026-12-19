# Plano de implementação: Edição e reativação de usuário

**Branch da spec**: `feat/SPEC-016-edicao-e-reativacao-de-usuario` | **Data**: 2026-12-13 | **Spec**: [spec.md](spec.md)

**Entrada**: especificação da funcionalidade em `specs/016-edicao-e-reativacao-de-usuario/spec.md`

**Observação**: este arquivo é do Tech Lead (ADR-039, item 4): as decisões técnicas da funcionalidade ficam aqui. Uma dúvida do dev durante a implementação indica que o plano precisa de ajuste.

## Resumo

A edição de outro usuário não entra (ADR-034): esta spec só confere que nenhuma rota ou tela a oferece. O trabalho é a reativação de usuário inativo, decidida no [ADR-056 — Reativação de usuário](../../docs/02-arquitetura/adrs/ADR-056-reativacao-de-usuario.md).

A abordagem está na [pesquisa](research.md):

- **Contrato**: operação nova `reactivateUser` (`POST /users/{id}/reactivate`), com `Idempotency-Key` obrigatória, o novo vínculo no corpo e uma resposta sem dados pessoais (D1); `issueTemporaryPassword` ganha a finalidade opcional `purpose` (D5).
- **`users-api`**: a reativação segue o padrão do convite — pendente, Auth API, confirmação —, com a diferença que o ADR-056 exige: vínculo, perfis e situação só mudam na confirmação (D2 e D3). Quem foi inativado antes de concluir o autocadastro volta `registration_pending` (D16). Tabela nova `user_reactivations`, que serve de chave de repetição e de histórico funcional (D4). Permissão nova `users.users.reactivate`, sem escopo (D7).
- **`auth-api`**: na finalidade `reactivation`, apaga a senha definitiva, invalida a temporária, emite a nova, envia o e-mail próprio e revoga as sessões. A troca obrigatória passa a depender só da senha temporária vigente; `forgotPassword` passa a decidir pela situação do usuário e recusa só o convidado sem senha definitiva; `resetPassword` invalida a temporária (D5 e D6). Sem migração.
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

**Escala e escopo**: 1 operação nova no `users-api`; 4 operações com comportamento alterado no `auth-api`; 1 tela nova e 2 pontos de entrada; 14 frames; 13 cenários de aceite.

## Verificação da constituição

*BLOQUEIO: precisa passar antes da pesquisa da Fase 0. Confira de novo depois do desenho da Fase 1.*

| Princípio | Situação | Como é atendido |
| --- | --- | --- |
| I. Spec primeiro | Passa | `spec.md` esclarecido em 2026-12-04 e 2026-12-09, e os dois pontos de tela, na DEC-108. Os ajustes do `spec.md` vão à PO (abaixo) |
| II. Contrato primeiro e compatível | Passa | Os dois contratos foram alterados neste PR, antes do código. `reactivateUser` é operação nova; em `issueTemporaryPassword`, o corpo é opcional, com `invitation` como padrão: o convite continua igual. Nada é removido. O aplicativo usa o mock enquanto o serviço não existe (ADR-021) |
| III. Serviços donos dos próprios dados | Passa | O `users-api` grava só no próprio banco e consulta Estrutura Organizacional e Auth API por API (`resolve_link` e `issueTemporaryPassword`), como no convite. Nenhum dado replicado novo |
| IV. Segurança, autorização e LGPD | Passa | A decisão de mão única (acesso, credencial e permissão) está no ADR-056. A tabela nova (mudança de schema) é consequência do item 2 do mesmo ADR. A resposta da reativação não traz dados pessoais, para não exigir complemento do ADR-055 (D1). O botão do USR 15.30 não revela nada novo (D9). Nenhuma mensagem mostra o nome técnico da permissão |
| V. Auditoria e observabilidade | Passa | Eventos `UserReactivationRequested` e `UserReactivated` (ADR-008) e o registro da reativação separado da auditoria (ADR-029), sem dados pessoais (D4). A Auth API registra a finalidade, a invalidação da senha anterior e a revogação das sessões, sem a senha (D5). A correlação é propagada nas duas chamadas entre serviços, como no convite |
| VI. Testes em camadas | Passa | Os 13 cenários têm teste automatizado; o 1.5 entrou pela decisão de 2026-12-14; o e-mail da reativação tem teste próprio. O banco tem teste de integração nos dois serviços: o `auth-api` ainda não tinha `tests/integration`, e esta spec cria o primeiro, para o repositório que muda (T055). A conferência visual é manual, por história, com o resultado na descrição do PR |
| VII. Telas e estados | Passa | Estados e frames no `spec.md`. O MCP do Figma não estava conectado nesta sessão: as tarefas de conferência abrem cada frame antes do código. O que o frame não desenha foi respondido na DEC-108 |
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
    - `forgotPassword`: o reativado sem senha definitiva redefine; o convidado sem senha definitiva, não; o que já trocou a temporária redefine;
    - `resetPassword`: invalida a senha temporária vigente;
    - `passwordChangeRequired` e `AUTH_PASSWORD_CHANGE_REQUIRED` citam a reativação.
  - Lint: `npx --yes @redocly/cli@latest lint` nos dois arquivos, válido em 2026-12-13 (os 2 avisos de componente não usado do contrato de Autenticação e Acessos já existiam).
- **Documentos alterados neste PR**: [FEAT-USER-015](../../docs/03-modulos/usuarios/features/feat-user-015-reativacao-de-usuario.md) (atores, fluxo, situação depois, perfis, exceções e pendências resolvidas) e [Regras de negócio de Estrutura Organizacional](../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (a pendência da reativação, depois da `RN-ORG-112`). A [Matriz de Permissões de Usuários](../../docs/03-modulos/usuarios/matriz-de-permissoes.md) já tem `users.users.reactivate`, que entrou com o ADR-056.
- **ADRs**:
  - **Base da spec**: [ADR-056 — Reativação de usuário](../../docs/02-arquitetura/adrs/ADR-056-reativacao-de-usuario.md). Revisa o ADR-026 e completa o ADR-034.
  - **Seguidos**: ADR-001, ADR-005, ADR-006, ADR-007, ADR-008, ADR-010, ADR-011, ADR-012, ADR-014, ADR-016, ADR-019, ADR-021, ADR-025, ADR-026, ADR-029, ADR-030, ADR-031, ADR-034 e ADR-055 (a resposta da reativação fica fora da lista do item 1 porque não traz dados pessoais).
- **Decisões do Suricato**: DOC-072 e DEC-072 q3, na [aba Decisões](https://suricatotask.lovable.app/decisoes); DEC-108, abaixo.
- **Conflitos com PRs abertos** (AGENTS.md, "Como agir", item 5):

  | PR ou branch | Onde | Resolução recomendada |
  | --- | --- | --- |
  | #196, SPEC-015 (base desta pilha) | `UserDetails`, `InvitationForm`, `[id]/index.jsx`, `invite.jsx`, `users-service.*`, contrato de Usuários | Esta spec só passa `onReactivate` e `onReactivateInactive` (T047 e T039 da 015) e acrescenta uma função à fachada. As tarefas que dependem de código da 015 estão marcadas. No contrato, operações diferentes |
  | #199, SPEC-019 | Fachada `users-service.*` e contrato de Usuários (operações de opções) | `getReactivationOptions` nasce com a fonte de `getTransferOptions`; quem entrar depois troca a fonte sem mudar a assinatura, como no D7 da SPEC-015. No contrato, trechos diferentes |
  | #198, SPEC-018 | `UserDetails` (linha da transferência), `transferUser` | Sem conflito de texto previsto: a 016 mexe no bloco do inativo, a 018 no do ativo |
  | #197, SPEC-017 | `users-service.*` e contrato de Usuários (`ProfilePhotoStatus`, `CpfAttemptsExceeded`) | Trechos diferentes; o segundo a entrar junta os acréscimos |
  | Branch `feat/SPEC-010-bloqueios-de-inativacao` | ADR-026 (linha de "Revisão") e contrato de Usuários (`cancelPendingInvitations`, `countStructureUserLinks`, cabeçalho) | O ADR-056 já prevê: as revisões do ADR-026 são independentes, e o último PR a receber merge junta as linhas de "Revisão". A 016 não mexe no cabeçalho do contrato (C11) |
  | SPEC-013 (já na `dev`) | `inactivateUser` | Só a frase de `x-sura-pendencia` sobre a reativação sai; a da lista restritiva fica |
  | #205, ADRs | Matriz de Permissões de Usuários | A permissão já está lá; esta spec não duplica |

## Estrutura do projeto

### Documentação (desta funcionalidade)

```text
specs/016-edicao-e-reativacao-de-usuario/
├── spec.md
├── plan.md                                # Este arquivo
├── research.md                            # Fase 0: decisões D1 a D16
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
└── services/http/errors.js                       # texto da DEC-108 q1
```

**Decisão de estrutura**: a estrutura atual dos três projetos. Nenhum diretório novo de primeiro nível.

## Decisões aceitas de antemão

Todas de mão dupla: **Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-13)**. O motivo e como desfazer estão em cada item da [pesquisa](research.md).

| Item | Decisão |
| --- | --- |
| D1 | Corpo `ReactivationInput` com `officialLink`; resposta `ReactivatedUser` sem dados pessoais |
| D2 | Outra chave substitui a pendente; pendente substituída na confirmação responde 503; pendente com mais de 24 horas é descartada |
| D2 | A retomada da pendente confere de novo propriedade, setor e cargo (2026-12-14) |
| D3 | O vínculo antigo vai para o histórico com o `ended_at` da última inativação e `ended_by` nulo |
| D5 | O indicador de troca obrigatória é a senha temporária vigente, sem coluna nova; `resetPassword` a invalida; `forgotPassword` decide pela situação e, para o convidado, pela senha definitiva |
| D9 | Botão do USR 15.30 pela busca do inativo em `listUsers`, só com e-mail igual (opção c) |
| D10 | Chave gerada na confirmação e mantida até uma edição; `getReactivationOptions` com a fonte de `getUserFilterOptions` desde o merge da SPEC-019 |
| D15 | Inativação ainda não concluída: a reativação responde 409 `USER_INVALID_STATE` (2026-12-14) |

## Pendências

### Decisões do Tech Lead, abertas pela revisão do código (2026-12-14)

As duas foram respondidas e aplicadas neste PR. Nada fica em aberto.

1. **Convidado que já trocou a senha (D5). Decisão (Tech Lead, 2026-12-14):** a redefinição recusa, em silêncio, só o convidado sem senha definitiva; quem já a tem redefine. **Motivo:** quem troca a senha temporária e fecha o aplicativo antes da primeira leitura do perfil continua `invited`, e antes desta spec redefinia. **Como desfazer:** recusar todo `invited` em `_can_reset_password`, sem migração.
2. **Inativado antes de concluir o autocadastro (D16). Decisão (Tech Lead, 2026-12-14):** volta `registration_pending`, e não `active`, com revisão do ADR-056 (itens 2 e 5). **Motivo:** ativo, ficaria sem nome nem CPF, e `completeMyRegistration` só aceita `registration_pending`. **Como desfazer:** devolver sempre `active` em `status_after_reactivation`, com nova revisão do ADR-056.

### Decisão de tela (UX/UI): DEC-108, respondida em 2026-12-13

Respostas da UX/UI na DEC-108 da [aba Decisões](https://suricatotask.lovable.app/decisoes). Nada fica em aberto.

- **q1 — Senha temporária vencida no login** (T033): um texto único, para o convidado e para o reativado: "Sua senha temporária venceu. Se você recebeu um convite, peça um novo a quem convidou. Se o seu acesso foi reativado, toque em "Esqueci minha senha"."
- **q2 — Cargo sem perfil na reativação** (T040): o mesmo tratamento e o mesmo texto do convite (seção 5.6 da [Especificação de UX/UI — Usuários](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md)), junto ao campo Cargo, e o usuário continua inativo.

### Pedidos à UX/UI que não travam tarefa

Vão na descrição do PR, com a solução adotada:

- USR 15.30: quem tem `users.users.reactivate` sem `users.personalData.read` vê o aviso sem o botão, porque a busca não compara o e-mail para essa pessoa (D9);
- o texto do e-mail da reativação está no `spec.md`, sem frame próprio: a conferência usa o layout do EMAIL 01 do convite;
- USR 16.12: "já está ativo" é falso quando a inativação ainda não foi concluída (D15); pedido de texto neutro;
- USR 16.12 para quem não tem nome, que pode já ter voltado com o cadastro pendente: a tela usa o texto da transferência ("Ação indisponível" / "Esta ação não está disponível para a situação atual do usuário."); pedido de confirmação ou de texto próprio (D16);
- e-mail da reativação: o passo 3 ("Crie a sua nova senha e pronto — é só começar!") não avisa quem ainda precisa completar os dados (D16);
- USR 16.16: "Nada foi enviado" também aparece quando o tempo de resposta se esgota, e a reativação pode ter sido concluída;
- USR 16.15: o texto culpa a permissão de reativar mesmo quando a que falta é a leitura de propriedades ou setores;
- cargo sem perfil: o texto do convite, reaproveitado pela DEC-108 q2, fala em "receber convites";
- os textos sem gênero da confirmação (USR 16.07) e do aviso de sucesso (USR 16.09) precisam de confirmação;
- a validação dos frames USR 16.04 a 16.16, que a nota da página marca como proposta, já está nas dependências do `spec.md`.

### Ajustes do `spec.md` (PO)

Aplicados no `spec.md` pelo Tech Lead em 2026-12-13; o item 5 segue a DEC-108 q2. A lista era:

1. "Referências do acervo" (contrato) e a premissa "o contrato atual continua sem a operação": o contrato já tem `reactivateUser`, e as pendências de `inviteUser` e `inactivateUser` sobre a reativação saíram.
2. "Dependências entre specs" e a tabela de telas: a SPEC-015 está empilhada nesta branch (ADR-039, item 3, PR #196); tirar "(confirmar na trilha de specs)".
3. Cenário 1.3, "quando se abre o histórico do usuário": não existe tela nem operação de histórico do usuário. Recomendação: "quando se consulta o histórico funcional do usuário", verificado no registro da reativação; uma tela de histórico seria spec própria.
4. FR-016 e cenário 3.1: no USR 15.30, o botão aparece só para quem tem também `users.users.read` sem escopo, e só quando o inativo é encontrado pela busca do e-mail (D9).
5. "Estados das telas": acrescentar a resposta da DEC-108 q2 (cargo sem perfil) e o usuário não encontrado (o mesmo estado do detalhe da SPEC-015).

## Acompanhamento de complexidade

| Violação | Por que é necessária | Alternativa mais simples descartada porque |
|----------|----------------------|--------------------------------------------|
| Tabela nova `user_reactivations` (mudança de schema) | O item 2 do ADR-056 exige gravar a reativação como pendente antes da Auth API, e a repetição com a mesma chave precisa achar o pedido | Reaproveitar `invitation_sends` misturaria convite e reativação; guardar só no usuário perderia o histórico (`RN-ORG-148`) |
