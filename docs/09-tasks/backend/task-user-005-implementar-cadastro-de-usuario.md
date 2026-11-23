---
tipo: task
status: aprovado
identificador: TASK-USER-005
execucao: concluida
modulo: usuarios
area: backend
atualizado_em: 2026-10-22
aprovado_por: João Emanuel Danielski
aprovado_em: 2026-10-22
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/usuarios
  - execucao/concluida
---

# TASK-USER-005 — Implementar o convite de funcionário com vínculo oficial

## Objetivo

Implementar no Serviço de Usuários o convite de funcionário: criar o usuário na situação convidado, com o vínculo oficial indicado no convite e os perfis do cargo, e permitir que quem convidou liste, reenvie e cancele os próprios convites, conforme a [FEAT-USER-012 — Convite de funcionário](../../03-modulos/usuarios/features/feat-user-012-convite-de-funcionario.md).

## Contexto

Categoria: backend. Módulo: Usuários.

Em 2026-10-06, Eduardo Kipper substituiu o cadastro feito pelo RH pelo cadastro por convite, conforme a [TASK-DOC-041](../documentacao/task-doc-041-atualizar-acervo-para-cadastro-por-convite.md). A FEAT-USER-002, que esta Task implementava, fica obsoleta. Quem tem a permissão `users.invitations.create` informa somente e-mail, propriedade, setor, cargo e data de admissão; não há aprovação prévia. O novo funcionário recebe um e-mail com o link de download do aplicativo, enviado pelo Serviço de Usuários, e outro com uma senha temporária válida por 24 horas, gerada e enviada pela Auth API.

As fontes da TASK-DOC-041 já estão no acervo: a FEAT-USER-012, o [ADR-026 — Convite e credencial temporária](../../02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md) (status: Aceito), a `RN-AUTH-02` e a `RF-AUTH-27`, e as operações de convite no [Contrato OpenAPI — Usuários](../../04-contratos/openapi/usuarios.openapi.yaml).

O [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md) acrescentou duas regras ao convite, já registradas em `inviteUser`:

- o convidado recebe uma cópia dos perfis do cargo. Cargo sem perfil é recusado com `JOB_TITLE_WITHOUT_ROLES`, porque o convidado não conseguiria autenticar (`RN-AUTH-12`);
- quem tem `users.invitations.create` com escopo `property` ou `sector` só convida para cargos inferiores ao seu na árvore de cargos de Estrutura Organizacional, dentro da própria propriedade ou do próprio setor. Sem escopo, convida para qualquer cargo.

A emissão e a revogação da senha temporária na Auth API são implementadas pela [TASK-AUTH-037 — Emitir e revogar a credencial temporária do convite](task-auth-037-emitir-e-revogar-credencial-temporaria.md). Em 2026-10-18, Eduardo Kipper decidiu que a emissão devolve a validade da senha em `expiresAt`, e que o Serviço de Usuários guarda esse valor e trata o convite como expirado quando ele passa, sem aviso da Auth API.

A [TASK-USER-001](task-user-001-expor-consulta-de-usuario-para-a-auth-api.md) criou o serviço, já concluída.

No ambiente local, Estrutura Organizacional e Arquivos podem ser consumidos pelo mock de dependência do [ADR-021](../../02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md), e os e-mails são enviados por SMTP para o Mailpit, como o de redefinição de senha (ADR-026).

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/users-api`
- **Branch de trabalho:** `feature/task-user-005-cadastro-de-usuario`, com o envio do convite no [SURA#84](https://github.com/SURA-Team/SURA/pull/84), e `feature/task-user-005-gerenciar-convites`, com a lista, o reenvio, o cancelamento e a expiração no [SURA#85](https://github.com/SURA-Team/SURA/pull/85), ambos já na `dev`
- **Branch base:** `dev`
- **Responsável:** João Emanuel Danielski

## O que deve ser feito (escopo)

- Implementar as operações de convite do contrato de Usuários: enviar, listar os pendentes, reenviar e cancelar, todas protegidas por `users.invitations.create`;
- aceitar no envio somente e-mail, propriedade, setor, cargo e data de admissão;
- exigir o vínculo oficial completo e validar em Estrutura Organizacional que o setor está ativo na propriedade e que o cargo está ativo e pertence ao setor;
- recusar propriedade, setor ou cargo fora do escopo da permissão de quem convida e, com escopo `property` ou `sector`, recusar o cargo que não é inferior ao do solicitante na árvore de cargos, conforme o ADR-030 (exceto a avaliação de escopo e a trava da árvore de cargos; ver Fora do escopo);
- aceitar a data de admissão somente de 01/01/2000 até a data atual;
- recusar o e-mail já usado, conforme a `RN-AUTH-02` e os códigos do contrato;
- copiar para o convidado os perfis do cargo e recusar o cargo sem perfil com `JOB_TITLE_WITHOUT_ROLES`, conforme o ADR-030;
- registrar o usuário na situação convidado, com o vínculo indicado, e chamar o comando idempotente de emissão da credencial temporária da Auth API, guardando o `expiresAt` devolvido;
- enviar o e-mail com o link de download do aplicativo e só então apresentar o convite como enviado;
- listar somente os convites enviados pelo solicitante nas situações convidado e convite expirado;
- reenviar o convite, chamando de novo o comando de emissão, guardando o novo `expiresAt` e reenviando o e-mail de download;
- cancelar o convite nas situações convidado e convite expirado, chamando o comando de revogação da credencial temporária da Auth API e registrando a situação convite cancelado;
- tratar o convite como expirado quando o `expiresAt` passar sem troca da senha (exceto a distinção de quem já trocou a senha; ver Fora do escopo), registrando a expiração no histórico e na auditoria uma única vez, quando for detectada;
- registrar no histórico e emitir evento de auditoria no envio, no reenvio, no cancelamento e na expiração, conforme o [ADR-008](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md).

## O que não deve ser feito (fora do escopo)

- Primeiro acesso, troca obrigatória de senha, passagem para cadastro pendente e autocadastro (FEAT-AUTH-009 e FEAT-USER-013), que terão Tasks próprias;
- dados do próprio perfil e documentos opcionais (FEAT-USER-014);
- geração, armazenamento e envio da senha temporária, que pertencem à Auth API, conforme o [ADR-025](../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md), o ADR-026 e a TASK-AUTH-037;
- manutenção dos perfis do cargo (`getJobTitleRoles` e `replaceJobTitleRoles`), que esta Task só lê e que fica na TASK-USER-010;
- contagem de convites pendentes por propriedade (`pendingInvitationsCount` em `countPropertyUserLinks`), que fica em Task própria, conforme a decisão de Eduardo Kipper de 2026-10-15 registrada na TASK-USER-003;
- escolha do serviço de envio de e-mail, tratada na [TASK-INFRA-007](../infraestrutura/task-infra-007-definir-o-servico-de-envio-de-e-mail.md);
- reativação de usuário inativo, que ainda não tem feature;
- edição, transferência e vínculo de perfil, cujo recorte é `posterior`;
- a avaliação do escopo da permissão (`property` ou `sector`) e a trava da árvore de cargos, que dependem da avaliação de escopo do ADR-007, ainda não implementada em nenhum serviço. Por decisão de Eduardo Kipper em 2026-10-22, registrada na [revisão do docs-sura#154](https://github.com/SURA-Team/docs-sura/pull/154#pullrequestreview-5615644324), os dois critérios de aceite correspondentes saem desta Task (ver Pendências);
- distinguir, na expiração, quem já trocou a senha temporária, porque a passagem de convidado para cadastro pendente do ADR-026 não é implementada por nenhuma Task. Por proposta de João Emanuel Danielski em 2026-10-22, submetida a Eduardo Kipper no docs-sura#154, o critério "Um convite cujo `expiresAt` passou sem troca da senha é tratado como convite expirado, e a expiração é registrada no histórico e na auditoria uma única vez" foi dividido: a expiração pelo `expiresAt` fica nesta Task, e a parte da troca da senha sai dela (ver Pendências).

## Regras e referências

- [FEAT-USER-012 — Convite de funcionário](../../03-modulos/usuarios/features/feat-user-012-convite-de-funcionario.md);
- [ADR-026 — Convite e credencial temporária](../../02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md) e [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md);
- [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md), `RN-AUTH-02`, `RN-AUTH-12` e `RN-AUTH-39`;
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md), `RN-USER-11`, `RN-USER-12` e `RN-ORG-113` (status: em revisão);
- [Contrato OpenAPI — Usuários](../../04-contratos/openapi/usuarios.openapi.yaml): `inviteUser`, `listInvitations`, `resendInvitation`, `cancelInvitation` e `getJobTitleRoles`;
- [ADR-001 — Persistência por microsserviço](../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md), [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), ADR-008, ADR-021 e ADR-025.

## Requisitos técnicos

- O Serviço de Usuários não recebe nem guarda senha, conforme o ADR-025; a senha temporária nasce e é enviada na Auth API;
- os comandos de emissão e de revogação da credencial temporária são idempotentes: repetir o pedido para o mesmo convite não gera duas senhas válidas nem dois convites;
- o gestor não é campo do convite: é derivado da estrutura, conforme `RN-ORG-113`;
- `users.invitations.create` tem escopo de propriedade ou setor, no modelo de autorização do ADR-007;
- o Serviço de Usuários tem emissor de e-mail próprio, com o mesmo mecanismo local da Auth API;
- as consultas a Estrutura Organizacional seguem a seção 5.4 do [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md#54-comunicação-entre-serviços);
- enquanto não houver o ADR de autenticação entre serviços, os comandos da Auth API só respondem nos ambientes `local` e `test`, conforme a TASK-AUTH-037;
- as respostas de erro seguem o catálogo do [ADR-019](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md).

## Dependências

Bloqueada por:

- [TASK-AUTH-037 — Emitir e revogar a credencial temporária do convite](task-auth-037-emitir-e-revogar-credencial-temporaria.md), que implementa os comandos da Auth API;
- [TASK-USER-010 — Manter os perfis do cargo](task-user-010-manter-perfis-do-cargo.md), que implementa a manutenção dos perfis do cargo copiados no convite.

As dependências de contrato ([TASK-DOC-039](../documentacao/task-doc-039-completar-contrato-de-usuarios-para-as-features.md)), de serviço (TASK-USER-001) e de documentos (TASK-DOC-041) já estão atendidas.

Desbloqueia: [TASK-USER-008](../frontend/task-user-008-telas-de-usuarios.md).

## Critérios de aceite

- [x] Um convite com e-mail, propriedade, setor, cargo e data de admissão válidos registra o usuário na situação convidado, com o vínculo indicado e uma cópia dos perfis do cargo, aciona a emissão da credencial temporária e envia o e-mail de download.
- [x] Um convite sem e-mail, propriedade, setor, cargo ou data de admissão retorna HTTP 400 com `VALIDATION_ERROR`.
- [x] Um convite com setor não ativo na propriedade ou com cargo de outro setor retorna HTTP 400 com `VALIDATION_ERROR`.
- [x] Uma data de admissão anterior a 01/01/2000 ou posterior à data atual retorna HTTP 400 com `VALIDATION_ERROR`.
- [x] Um convite com campo de senha, de gestor ou de nome retorna HTTP 400 com `VALIDATION_ERROR`.
- [x] Um pedido de quem não tem `users.invitations.create` retorna HTTP 403 com `FORBIDDEN`.
- [x] Um convite para cargo sem perfil retorna HTTP 409 com `JOB_TITLE_WITHOUT_ROLES`, sem registrar o convidado.
- [x] Um e-mail de usuário ativo, em cadastro pendente ou bloqueado retorna HTTP 409 com `USER_EMAIL_ALREADY_IN_USE`.
- [x] Um e-mail com convite pendente retorna HTTP 409 com `USER_INVITATION_ALREADY_PENDING`.
- [x] Um e-mail de usuário inativo retorna HTTP 409 com `USER_EMAIL_BELONGS_TO_INACTIVE_USER`.
- [x] Com a Auth API ou o envio de e-mail indisponível, o convite não é apresentado como enviado e retorna HTTP 503 com `SERVICE_UNAVAILABLE`; repetir o pedido não duplica o convite nem gera duas senhas válidas.
- [x] Com Estrutura Organizacional indisponível, o convite não é concluído e retorna HTTP 503 com `SERVICE_UNAVAILABLE`.
- [x] A lista de convites pendentes inclui somente os convites do solicitante nas situações convidado e convite expirado.
- [x] O reenvio de um convite nas situações convidado ou convite expirado invalida a senha temporária anterior, reenvia os dois e-mails e deixa o usuário na situação convidado.
- [x] O cancelamento de um convite nas situações convidado ou convite expirado aciona a revogação da credencial temporária e passa o usuário para a situação convite cancelado.
- [x] O reenvio ou o cancelamento em cadastro pendente, ativo ou convite cancelado retornam HTTP 409 com `USER_INVALID_STATE`.
- [x] Um novo convite para o e-mail de um convite cancelado é aceito e leva o mesmo usuário à situação convidado, com o novo vínculo e a nova data de admissão.
- [x] O reenvio e o cancelamento pedidos por quem não enviou o convite são recusados.
- [x] Um convite cujo `expiresAt` passou é tratado como convite expirado, e a expiração é registrada no histórico e na auditoria uma única vez.
- [x] O envio, o reenvio, o cancelamento e a expiração ficam no histórico e geram evento de auditoria, sem a senha temporária.

## Pendências

> **PENDENTE:** definir se, além de quem convidou, outros colaboradores com `users.invitations.create` no mesmo escopo podem ver, reenviar e cancelar o convite.

> **PENDENTE:** as regras `RN-ORG-16`, `RN-ORG-58`, `RN-ORG-63` e `RN-ORG-100` bloqueiam a inativação de propriedade, setor e cargo com convites pendentes e exigem cancelá-los, inclusive os expirados. A contagem já está no contrato (`pendingInvitationsCount` em `countPropertyUserLinks`) e fica em Task própria. Falta definir como os convites enviados por outros colaboradores são cancelados, já que o cancelamento só é aceito para quem enviou o convite.

> **PENDENTE:** definir a origem do link de download do aplicativo enviado no e-mail, que o contrato associa à [TASK-INFRA-012](../infraestrutura/task-infra-012-contratar-contas-das-lojas-de-aplicativo.md).

> **PENDENTE:** criar a Task que implementa no Serviço de Usuários a avaliação de escopo do [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) e a trava da árvore de cargos do ADR-030. Até lá, `users.invitations.create` só autoriza sem escopo: com escopo `property` ou `sector`, toda operação de convite retorna HTTP 403 com `FORBIDDEN` (fail closed). Por decisão de Eduardo Kipper em 2026-10-22, registrada na [revisão do docs-sura#154](https://github.com/SURA-Team/docs-sura/pull/154#pullrequestreview-5615644324), saíram desta Task os critérios "Um convite com propriedade, setor ou cargo fora do escopo da permissão retorna HTTP 403 com `FORBIDDEN`" e "Com permissão de escopo `property` ou `sector`, um convite para cargo que não é inferior ao do solicitante retorna HTTP 403 com `FORBIDDEN`".

> **PENDENTE:** definir a passagem de convidado para cadastro pendente do ADR-026, que nenhuma Task implementa. Hoje, a expiração não sabe da troca de senha: quem troca a senha temporária no primeiro acesso (TASK-AUTH-039) e não chega ao Serviço de Usuários em 24 horas passa a convite expirado. Por isso, a parte "sem troca da senha" do critério da expiração saiu desta Task, por proposta de João Emanuel Danielski em 2026-10-22, submetida a Eduardo Kipper no docs-sura#154.

> **PENDENTE:** registrar no contrato de Usuários que, com a revogação do cancelamento ainda pendente na Auth API, um novo convite para o mesmo e-mail retorna HTTP 409 com `USER_INVITATION_ALREADY_PENDING` até o cancelamento ser repetido e confirmado. Isso diverge do contrato e do critério "Um novo convite para o e-mail de um convite cancelado é aceito", que vale quando a revogação já foi confirmada. Nesse caso, o cliente deve repetir o cancelamento, e não reenviar o convite. Pedido de Eduardo Kipper na [revisão do SURA#85](https://github.com/SURA-Team/SURA/pull/85).

> **PENDENTE:** um reenvio que falha deixa o usuário convidado com o `expiresAt` anterior, e o envio pendente impede a expiração até a repetição.

> **PENDENTE:** registrar no contrato de Usuários o que a implementação já faz: `listInvitations` retorna HTTP 503 com Estrutura Organizacional indisponível; o reenvio e o cancelamento pedidos por quem não enviou o convite retornam HTTP 403 com `FORBIDDEN`; e, sem nome de quem convidou, `invitedBy.name` traz o e-mail. Listar, reenviar e cancelar exigem `structures.jobTitles.read` para buscar os nomes, e um HTTP 404 de Estrutura Organizacional vira HTTP 503 para a lista inteira.

> **PENDENTE:** verificar o convite com o serviço real de Estrutura Organizacional, que ainda não tem `getSectorJobTitles` (TASK-ORG-009 e TASK-ORG-010). A entrega foi verificada com o mock do ADR-021. O contrato de Estrutura Organizacional usa `hotel` em `PropertyType` e `hotels` em `SectorPresence`.

> **PENDENTE:** criar índices em `users.status`, `users.invitation_expires_at` e `users.invited_by`, porque a expiração roda antes de cada operação de convite.

Resolvidas em 2026-10-18:

- **Repositório e branch:** o Serviço de Usuários existe em `services/users-api` do `SURA-Team/SURA`, com base `dev`;
- **Expiração do convite:** a emissão devolve `expiresAt`, e o Serviço de Usuários trata o convite como expirado quando ele passa, sem aviso da Auth API, por decisão de Eduardo Kipper.

Resolvida em 2026-10-20: a manutenção dos perfis do cargo ganhou a [TASK-USER-010 — Manter os perfis do cargo](task-user-010-manter-perfis-do-cargo.md), que passa a constar em "Bloqueada por".
