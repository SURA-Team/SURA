---
tipo: task
status: aprovado
identificador: TASK-USER-005
execucao:
modulo: usuarios
area: backend
atualizado_em: 2026-10-19
aprovado_por: João Emanuel Danielski
aprovado_em: 2026-10-20
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/usuarios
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
- **Branch de trabalho:** `feature/task-user-005-cadastro-de-usuario`
- **Branch base:** `dev`
- **Responsável:** João Emanuel Danielski

## O que deve ser feito (escopo)

- Implementar as operações de convite do contrato de Usuários: enviar, listar os pendentes, reenviar e cancelar, todas protegidas por `users.invitations.create`;
- aceitar no envio somente e-mail, propriedade, setor, cargo e data de admissão;
- exigir o vínculo oficial completo e validar em Estrutura Organizacional que o setor está ativo na propriedade e que o cargo está ativo e pertence ao setor;
- recusar propriedade, setor ou cargo fora do escopo da permissão de quem convida e, com escopo `property` ou `sector`, recusar o cargo que não é inferior ao do solicitante na árvore de cargos, conforme o ADR-030;
- aceitar a data de admissão somente de 01/01/2000 até a data atual;
- recusar o e-mail já usado, conforme a `RN-AUTH-02` e os códigos do contrato;
- copiar para o convidado os perfis do cargo e recusar o cargo sem perfil com `JOB_TITLE_WITHOUT_ROLES`, conforme o ADR-030;
- registrar o usuário na situação convidado, com o vínculo indicado, e chamar o comando idempotente de emissão da credencial temporária da Auth API, guardando o `expiresAt` devolvido;
- enviar o e-mail com o link de download do aplicativo e só então apresentar o convite como enviado;
- listar somente os convites enviados pelo solicitante nas situações convidado e convite expirado;
- reenviar o convite, chamando de novo o comando de emissão, guardando o novo `expiresAt` e reenviando o e-mail de download;
- cancelar o convite nas situações convidado e convite expirado, chamando o comando de revogação da credencial temporária da Auth API e registrando a situação convite cancelado;
- tratar o convite como expirado quando o `expiresAt` passar sem troca da senha, registrando a expiração no histórico e na auditoria uma única vez, quando for detectada;
- registrar no histórico e emitir evento de auditoria no envio, no reenvio, no cancelamento e na expiração, conforme o [ADR-008](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md).

## O que não deve ser feito (fora do escopo)

- Primeiro acesso, troca obrigatória de senha, passagem para cadastro pendente e autocadastro (FEAT-AUTH-009 e FEAT-USER-013), que terão Tasks próprias;
- dados do próprio perfil e documentos opcionais (FEAT-USER-014);
- geração, armazenamento e envio da senha temporária, que pertencem à Auth API, conforme o [ADR-025](../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md), o ADR-026 e a TASK-AUTH-037;
- manutenção dos perfis do cargo (`getJobTitleRoles` e `replaceJobTitleRoles`), que esta Task só lê (ver Pendências);
- contagem de convites pendentes por propriedade (`pendingInvitationsCount` em `countPropertyUserLinks`), que fica em Task própria, conforme a decisão de Eduardo Kipper de 2026-10-15 registrada na TASK-USER-003;
- escolha do serviço de envio de e-mail, tratada na [TASK-INFRA-007](../infraestrutura/task-infra-007-definir-o-servico-de-envio-de-e-mail.md);
- reativação de usuário inativo, que ainda não tem feature;
- edição, transferência e vínculo de perfil, cujo recorte é `posterior`.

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
- a manutenção dos perfis do cargo no Serviço de Usuários, que ainda não tem Task (ver Pendências).

As dependências de contrato ([TASK-DOC-039](../documentacao/task-doc-039-completar-contrato-de-usuarios-para-as-features.md)), de serviço (TASK-USER-001) e de documentos (TASK-DOC-041) já estão atendidas.

Desbloqueia: [TASK-USER-008](../frontend/task-user-008-telas-de-usuarios.md).

## Critérios de aceite

- [ ] Um convite com e-mail, propriedade, setor, cargo e data de admissão válidos registra o usuário na situação convidado, com o vínculo indicado e uma cópia dos perfis do cargo, aciona a emissão da credencial temporária e envia o e-mail de download.
- [ ] Um convite sem e-mail, propriedade, setor, cargo ou data de admissão retorna HTTP 400 com `VALIDATION_ERROR`.
- [ ] Um convite com setor não ativo na propriedade ou com cargo de outro setor retorna HTTP 400 com `VALIDATION_ERROR`.
- [ ] Uma data de admissão anterior a 01/01/2000 ou posterior à data atual retorna HTTP 400 com `VALIDATION_ERROR`.
- [ ] Um convite com campo de senha, de gestor ou de nome retorna HTTP 400 com `VALIDATION_ERROR`.
- [ ] Um convite com propriedade, setor ou cargo fora do escopo da permissão retorna HTTP 403 com `FORBIDDEN`.
- [ ] Com permissão de escopo `property` ou `sector`, um convite para cargo que não é inferior ao do solicitante retorna HTTP 403 com `FORBIDDEN`.
- [ ] Um pedido de quem não tem `users.invitations.create` retorna HTTP 403 com `FORBIDDEN`.
- [ ] Um convite para cargo sem perfil retorna HTTP 409 com `JOB_TITLE_WITHOUT_ROLES`, sem registrar o convidado.
- [ ] Um e-mail de usuário ativo, em cadastro pendente ou bloqueado retorna HTTP 409 com `USER_EMAIL_ALREADY_IN_USE`.
- [ ] Um e-mail com convite pendente retorna HTTP 409 com `USER_INVITATION_ALREADY_PENDING`.
- [ ] Um e-mail de usuário inativo retorna HTTP 409 com `USER_EMAIL_BELONGS_TO_INACTIVE_USER`.
- [ ] Com a Auth API ou o envio de e-mail indisponível, o convite não é apresentado como enviado e retorna HTTP 503 com `SERVICE_UNAVAILABLE`; repetir o pedido não duplica o convite nem gera duas senhas válidas.
- [ ] Com Estrutura Organizacional indisponível, o convite não é concluído e retorna HTTP 503 com `SERVICE_UNAVAILABLE`.
- [ ] A lista de convites pendentes inclui somente os convites do solicitante nas situações convidado e convite expirado.
- [ ] O reenvio de um convite nas situações convidado ou convite expirado invalida a senha temporária anterior, reenvia os dois e-mails e deixa o usuário na situação convidado.
- [ ] O cancelamento de um convite nas situações convidado ou convite expirado aciona a revogação da credencial temporária e passa o usuário para a situação convite cancelado.
- [ ] O reenvio ou o cancelamento em cadastro pendente, ativo ou convite cancelado retornam HTTP 409 com `USER_INVALID_STATE`.
- [ ] Um novo convite para o e-mail de um convite cancelado é aceito e leva o mesmo usuário à situação convidado, com o novo vínculo e a nova data de admissão.
- [ ] O reenvio e o cancelamento pedidos por quem não enviou o convite são recusados.
- [ ] Um convite cujo `expiresAt` passou sem troca da senha é tratado como convite expirado, e a expiração é registrada no histórico e na auditoria uma única vez.
- [ ] O envio, o reenvio, o cancelamento e a expiração ficam no histórico e geram evento de auditoria, sem a senha temporária.

## Pendências

> **PENDENTE:** criar a Task que implementa a manutenção dos perfis do cargo no Serviço de Usuários (`getJobTitleRoles` e `replaceJobTitleRoles`, `APROVADO_NAO_IMPLEMENTADO` no contrato). Sem ela, nenhum cargo tem perfil, e todo convite é recusado com `JOB_TITLE_WITHOUT_ROLES`.

> **PENDENTE:** definir se, além de quem convidou, outros colaboradores com `users.invitations.create` no mesmo escopo podem ver, reenviar e cancelar o convite.

> **PENDENTE:** as regras `RN-ORG-16`, `RN-ORG-58`, `RN-ORG-63` e `RN-ORG-100` bloqueiam a inativação de propriedade, setor e cargo com convites pendentes e exigem cancelá-los, inclusive os expirados. A contagem já está no contrato (`pendingInvitationsCount` em `countPropertyUserLinks`) e fica em Task própria. Falta definir como os convites enviados por outros colaboradores são cancelados, já que o cancelamento só é aceito para quem enviou o convite.

> **PENDENTE:** definir a origem do link de download do aplicativo enviado no e-mail, que o contrato associa à [TASK-INFRA-012](../infraestrutura/task-infra-012-contratar-contas-das-lojas-de-aplicativo.md).

Resolvidas em 2026-10-18:

- **Repositório e branch:** o Serviço de Usuários existe em `services/users-api` do `SURA-Team/SURA`, com base `dev`;
- **Expiração do convite:** a emissão devolve `expiresAt`, e o Serviço de Usuários trata o convite como expirado quando ele passa, sem aviso da Auth API, por decisão de Eduardo Kipper.
