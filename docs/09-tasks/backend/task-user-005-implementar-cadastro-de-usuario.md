---
tipo: task
status: aprovado
identificador: TASK-USER-005
execucao:
modulo: usuarios
area: backend
atualizado_em: 2026-10-08
aprovado_por: Bianca Volpato
aprovado_em: 2026-10-08
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/usuarios
---

# TASK-USER-005 — Implementar o convite de funcionário com vínculo oficial

## Objetivo

Implementar no Serviço de Usuários o convite de funcionário: criar o usuário na situação convidado, com o vínculo oficial indicado no convite, e permitir que quem convidou liste, reenvie e cancele os próprios convites, conforme a FEAT-USER-012.

## Contexto

Categoria: backend. Módulo: Usuários.

Em 2026-10-06, Eduardo Kipper substituiu o cadastro feito pelo RH pelo cadastro por convite, conforme a [TASK-DOC-041](../documentacao/task-doc-041-atualizar-acervo-para-cadastro-por-convite.md). A FEAT-USER-002, que esta Task implementava, fica obsoleta. Quem tem a permissão `users.invitations.create` informa somente e-mail, propriedade, setor, cargo e data de admissão; não há aprovação prévia. O novo funcionário recebe um e-mail com o link de download do aplicativo, enviado pelo Serviço de Usuários, e outro com uma senha temporária válida por 24 horas, gerada e enviada pela Auth API.

As fontes desta Task estão em pull requests abertos da TASK-DOC-041 e só valem como decisão depois do merge: a FEAT-USER-012, aprovada pelo autor no PR #43; o ADR-026, com decisão `proposto`, no PR #42; a `RN-AUTH-02` e a `RF-AUTH-27`, no PR #46; e as operações de convite no contrato de Usuários do PR #39.

A [TASK-USER-001](task-user-001-expor-consulta-de-usuario-para-a-auth-api.md) cria o serviço com as consultas da Auth API. As operações de convite entram no contrato de Usuários pela [TASK-DOC-039](../documentacao/task-doc-039-completar-contrato-de-usuarios-para-as-features.md), com os ajustes da subtask 041.4 da TASK-DOC-041.

No ambiente local, Estrutura Organizacional e Arquivos podem ser consumidos pelo mock de dependência do [ADR-021](../../02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md), e os e-mails são enviados por SMTP para o Mailpit, como o de redefinição de senha (ADR-026).

## Repositório e branch

- **Repositório:** PENDENTE
- **Branch de trabalho:** `feature/task-user-005-cadastro-de-usuario`
- **Branch base:** PENDENTE

## O que deve ser feito (escopo)

- Implementar as operações de convite do contrato de Usuários: enviar, listar os pendentes, reenviar e cancelar, todas protegidas por `users.invitations.create`;
- aceitar no envio somente e-mail, propriedade, setor, cargo e data de admissão;
- exigir o vínculo oficial completo e validar em Estrutura Organizacional que o setor está ativo na propriedade e que o cargo está ativo e pertence ao setor;
- recusar propriedade, setor ou cargo fora do escopo da permissão de quem convida;
- aceitar a data de admissão somente de 01/01/2000 até a data atual;
- recusar o e-mail já usado, conforme a `RN-AUTH-02` e os códigos do contrato;
- registrar o usuário na situação convidado, com o vínculo indicado, e chamar o comando idempotente de emissão da credencial temporária da Auth API;
- enviar o e-mail com o link de download do aplicativo e só então apresentar o convite como enviado;
- listar somente os convites enviados pelo solicitante nas situações convidado e convite expirado;
- reenviar o convite, chamando de novo o comando de emissão e reenviando o e-mail de download;
- cancelar o convite na situação convidado, chamando o comando de revogação da credencial temporária da Auth API e registrando a situação convite cancelado;
- registrar a expiração do convite, que passa à situação convite expirado 24 horas depois da emissão sem troca da senha;
- registrar no histórico e emitir evento de auditoria no envio, no reenvio, no cancelamento e na expiração, conforme o [ADR-008](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md).

## O que não deve ser feito (fora do escopo)

- Primeiro acesso, troca obrigatória de senha, passagem para cadastro pendente e autocadastro (FEAT-AUTH-009 e FEAT-USER-013), que terão Tasks próprias;
- dados do próprio perfil e documentos opcionais (FEAT-USER-014);
- geração, armazenamento e envio da senha temporária, que pertencem à Auth API, conforme o [ADR-025](../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md) e o ADR-026;
- escolha do serviço de envio de e-mail, tratada na [TASK-INFRA-007](../infraestrutura/task-infra-007-definir-o-servico-de-envio-de-e-mail.md);
- reativação de usuário inativo, que ainda não tem feature;
- edição, transferência e vínculo de perfil, cujo recorte é `posterior`.

## Regras e referências

- FEAT-USER-012 — Convite de funcionário, no PR #43;
- ADR-026 — Convite e credencial temporária, no PR #42;
- [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md), `RN-AUTH-02` e `RN-AUTH-39`, na versão do PR #46;
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md), `RN-USER-11`, `RN-USER-12` e `RN-ORG-113` (status: em revisão);
- contrato de Usuários (`usuarios.openapi.yaml`), no PR #39;
- [ADR-001 — Persistência por microsserviço](../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md), [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), ADR-008, ADR-021 e ADR-025.

## Requisitos técnicos

- O Serviço de Usuários não recebe nem guarda senha, conforme o ADR-025; a senha temporária nasce e é enviada na Auth API;
- os comandos de emissão e de revogação da credencial temporária são idempotentes: repetir o pedido para o mesmo convite não gera duas senhas válidas nem dois convites;
- o gestor não é campo do convite: é derivado da estrutura, conforme `RN-ORG-113`;
- `users.invitations.create` tem escopo de propriedade ou setor, no modelo de autorização do ADR-007;
- o Serviço de Usuários tem emissor de e-mail próprio, com o mesmo mecanismo local da Auth API;
- as consultas a Estrutura Organizacional seguem a seção 5.4 do [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md#54-comunicação-entre-serviços);
- as respostas de erro seguem o catálogo do [ADR-019](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md).

## Dependências

Bloqueada por:

- [TASK-DOC-039 — Completar o contrato de Usuários para as features do MVP](../documentacao/task-doc-039-completar-contrato-de-usuarios-para-as-features.md), com as operações de convite (PR #39);
- [TASK-USER-001 — Expor a consulta de usuário para a Auth API](task-user-001-expor-consulta-de-usuario-para-a-auth-api.md), que cria o serviço;
- merge da FEAT-USER-012 (PR #43), do ADR-026 (PR #42) e das regras de Autenticação e Acessos (PR #46);
- comandos internos de emissão e de revogação da credencial temporária na Auth API (`RF-AUTH-27`), que ainda não têm Task.

Desbloqueia: [TASK-USER-008](../frontend/task-user-008-telas-de-usuarios.md).

## Critérios de aceite

- [ ] Um convite com e-mail, propriedade, setor, cargo e data de admissão válidos registra o usuário na situação convidado, com o vínculo indicado, aciona a emissão da credencial temporária e envia o e-mail de download.
- [ ] Um convite sem e-mail, propriedade, setor, cargo ou data de admissão retorna HTTP 400 com `VALIDATION_ERROR`.
- [ ] Um convite com setor não ativo na propriedade ou com cargo de outro setor retorna HTTP 400 com `VALIDATION_ERROR`.
- [ ] Uma data de admissão anterior a 01/01/2000 ou posterior à data atual retorna HTTP 400 com `VALIDATION_ERROR`.
- [ ] Um convite com campo de senha, de gestor ou de nome retorna HTTP 400 com `VALIDATION_ERROR`.
- [ ] Um convite com propriedade, setor ou cargo fora do escopo da permissão retorna HTTP 403 com `FORBIDDEN`.
- [ ] Um pedido de quem não tem `users.invitations.create` retorna HTTP 403 com `FORBIDDEN`.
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
- [ ] Um convite sem troca de senha 24 horas depois da emissão passa à situação convite expirado.
- [ ] O envio, o reenvio, o cancelamento e a expiração ficam no histórico e geram evento de auditoria, sem a senha temporária.

## Pendências

> **PENDENTE:** definir o repositório e a branch base. O Serviço de Usuários ainda não existe no repositório de backend.

> **PENDENTE:** a FEAT-USER-012 e o contrato de Usuários permitem reenviar o convite expirado, mas o ADR-026 aceita o reenvio só na situação convidado. O critério de aceite do reenvio de convite expirado será incluído depois que as fontes forem alinhadas.

> **PENDENTE:** definir como o Serviço de Usuários fica sabendo do vencimento da senha temporária para registrar a situação convite expirado. O ADR-026 atribui à Auth API o registro do vencimento da credencial, e ao Serviço de Usuários o registro da expiração do convite.

> **PENDENTE:** definir se, além de quem convidou, outros colaboradores com `users.invitations.create` no mesmo escopo podem ver, reenviar e cancelar o convite.

> **PENDENTE:** as regras `RN-ORG-16`, `RN-ORG-58`, `RN-ORG-63` e `RN-ORG-100` (PR #48) bloqueiam a inativação de propriedade, setor e cargo com convites pendentes e exigem cancelá-los, inclusive os expirados. Falta definir como o Serviço de Usuários informa a Estrutura Organizacional da contagem de convites pendentes e como esses convites são cancelados, já que o cancelamento só é aceito na situação convidado e para quem enviou o convite.
