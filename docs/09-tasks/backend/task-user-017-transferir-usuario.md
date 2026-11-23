---
tipo: task
status: aprovado
identificador: TASK-USER-017
modulo: usuarios
area: backend
execucao: concluida
atualizado_em: 2026-10-23
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-23
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/usuarios
  - execucao/concluida
---

# TASK-USER-017 — Transferir usuário de propriedade ou de setor

## Objetivo

Implementar no Serviço de Usuários a operação `transferUser` (`POST /users/{id}/transfer`), que substitui o vínculo oficial do usuário por outra propriedade, setor e cargo, preservando o vínculo anterior no histórico.

## Contexto

Categoria: backend. Módulo: Usuários.

No teste manual de 2026-10-22, a equipe não encontrou como colocar um usuário num setor de uma propriedade nem como transferi-lo de propriedade ou de setor. O vínculo oficial nasce no convite (`inviteUser`, [TASK-USER-005](../../09-tasks/backend/task-user-005-implementar-cadastro-de-usuario.md)) e só muda pela transferência, conforme a [FEAT-USER-005 — Transferência de usuário](../../03-modulos/usuarios/features/feat-user-005-transferencia-de-usuario.md) e o [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md). O resumo organizacional mostra só setores e cargos com colaboradores; como nenhum usuário foi convidado nem transferido, os setores não aparecem.

O [Contrato OpenAPI — Usuários](../../04-contratos/openapi/usuarios.openapi.yaml) define `transferUser` com `x-sura-status: APROVADO_NAO_IMPLEMENTADO`. Na `dev` do `SURA`, em 2026-10-23, o `users-api` não tem a rota, e nenhuma Task a cobre. A [Especificação de UX/UI — Usuários](../../05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md) deixa a transferência fora do escopo, com recorte `posterior` (ver Pendências).

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviços `services/users-api` e `services/org-api` (árvore de cargos)
- **Branch de trabalho:** `backend/task-user-017-transferir-usuario`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

Implementar `transferUser` exatamente como o contrato descreve, com as regras decididas por Eduardo Kipper em 2026-10-23:

- destino com propriedade, setor e cargo obrigatórios, validado em Estrutura Organizacional (setor ativo na propriedade e cargo do setor), pela mesma consulta que o convite já usa;
- transferência imediata: o vínculo anterior é encerrado e preservado no histórico, e o novo passa a valer; destino igual ao vínculo atual recusado com `TRANSFER_SAME_DESTINATION`, sem histórico;
- permissão `users.users.transfer`, com o alcance por escopo `property` (a propriedade de quem transfere) ou `sector` (a propriedade e o setor de quem transfere), exigido para a origem e para o destino, e as duas travas do contrato (hierarquia de cargos e `admin`); o usuário sem vínculo só é transferido por quem tem o `admin`;
- convite pendente recusado com `USER_INVALID_STATE`;
- `roles` obrigatório quando o cargo muda e recusado quando não muda; o `admin` nunca é atribuído nem removido; lista vazia recusada com `USER_WITHOUT_ROLES`, exceto para quem tem o `admin`, que fica só com ele;
- em toda transferência, invalidação do cache de autorização do usuário na Auth API antes de responder (ADR-030); com a Auth API indisponível, `SERVICE_UNAVAILABLE` e nada muda;
- evento de auditoria (ADR-008);
- no Serviço de Estrutura Organizacional, `getJobTitleAncestors` (`GET /job-titles/{id}/ancestors`), consumida pelas travas: o cargo guarda o cargo superior, e a consulta devolve a cadeia do superior imediato ao topo, conforme o contrato de Estrutura Organizacional e o ADR-030. A definição do superior (`updateJobTitleParent`) não faz parte desta Task.

## Fora do escopo

- A transferência com aceite pelo destino, de recorte `posterior` no contrato;
- a troca de cargo no mesmo setor e na mesma propriedade, pendente no contrato;
- as telas do aplicativo, na [TASK-USER-018](../frontend/task-user-018-transferir-usuario-no-aplicativo.md), que dependem da [TASK-UX-019](../ux-ui/task-ux-019-especificar-a-transferencia-de-usuario.md).

## Regras e referências

- [Contrato OpenAPI — Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), operação `transferUser` e schema `TransferInput`;
- [FEAT-USER-005 — Transferência de usuário](../../03-modulos/usuarios/features/feat-user-005-transferencia-de-usuario.md);
- [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md);
- [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md);
- [ADR-008 — Retenção e integridade da auditoria](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md);
- `RN-ORG-118`, nas [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão).

## Requisitos técnicos

- A validação do corpo acontece antes de qualquer chamada a outro serviço;
- com Estrutura Organizacional indisponível, a transferência não é feita, e a resposta é HTTP 503;
- encerramento do vínculo anterior e gravação do novo na mesma transação.

## Critérios de aceite

- [x] Uma transferência válida devolve HTTP 200 com o usuário no novo vínculo oficial, e o usuário tem um único vínculo ativo.
- [x] O vínculo anterior continua registrado como encerrado, com data e autor.
- [x] Setor não ativo na propriedade ou cargo que não pertence ao setor retorna HTTP 400 com `VALIDATION_ERROR` e `details.field`, sem alterar o vínculo.
- [x] Troca de cargo sem `roles`, `roles` sem troca de cargo e `admin` em `roles` retornam HTTP 400 com `VALIDATION_ERROR`.
- [x] `roles` vazio na troca de cargo de quem não tem o `admin` retorna HTTP 409 com `USER_WITHOUT_ROLES`; para quem tem o `admin`, é aceito e o usuário fica só com ele; usuário inativo retorna HTTP 409 com `USER_ALREADY_INACTIVE`; convite pendente retorna HTTP 409 com `USER_INVALID_STATE`.
- [x] Destino igual ao vínculo atual retorna HTTP 409 com `TRANSFER_SAME_DESTINATION`, sem gravar histórico.
- [x] Sem `users.users.transfer`, ou com a origem ou o cargo de destino fora do alcance do escopo, ou violando uma das travas, a resposta é HTTP 403 com `FORBIDDEN`.
- [x] Toda transferência invalida o cache de autorização do usuário; com a Auth API indisponível, a resposta é HTTP 503 com `SERVICE_UNAVAILABLE`, e o vínculo e os perfis não mudam.
- [x] `GET /job-titles/{id}/ancestors` devolve os cargos superiores, do imediato ao topo, sem o próprio cargo; cargo no topo devolve lista vazia, cargo inexistente HTTP 404 com `JOB_TITLE_NOT_FOUND` e, sem `structures.jobTitles.read`, HTTP 403.
- [x] Com Estrutura Organizacional indisponível, a resposta é HTTP 503, e o vínculo não muda.
- [x] Cada transferência gera evento de auditoria.
- [x] Depois de transferir um usuário para um setor de uma propriedade, o resumo organizacional da propriedade mostra o setor com o colaborador. (Ponto 4, composição da branch local `teste/ponto-4` (SURA#101–#111 juntos), pelo ponto de entrada, 2026-10-23, com as migrations `20261023_user017a`/`user017b` aplicadas no banco local: `POST /api/v1/users/user-9/transfer` 200 para a propriedade de teste, setor `sector-reception`, cargo `job-title-receptionist`; depois, `countSectorUserLinks` do setor na propriedade passou de 0 para 1, `getProperty` passou a `collaboratorsCount` 1 e `jobTitlesCount` 1 (antes 0 e 0, depois do cache de 60 s da contagem), e `getSector` do setor passou a `collaboratorsCount` 3.)

## Pendências

> **PENDENTE — recorte:** a transferência tem recorte `posterior` na Especificação de UX/UI de Usuários e na de Estrutura Organizacional. Esta Task a antecipa para destravar os testes sem mocks; a mudança de recorte precisa de decisão registrada.
