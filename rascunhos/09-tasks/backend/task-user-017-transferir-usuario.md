---
tipo: task
status: rascunho
identificador: TASK-USER-017
modulo: usuarios
area: backend
atualizado_em: 2026-10-23
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
  - area/backend
  - modulo/usuarios
---

# TASK-USER-017 — Transferir usuário de propriedade ou de setor

## Objetivo

Implementar no Serviço de Usuários a operação `transferUser` (`POST /users/{id}/transfer`), que substitui o vínculo oficial do usuário por outra propriedade, setor e cargo, preservando o vínculo anterior no histórico.

## Contexto

Categoria: backend. Módulo: Usuários.

No teste manual de 2026-10-22, a equipe não encontrou como colocar um usuário num setor de uma propriedade nem como transferi-lo de propriedade ou de setor. O vínculo oficial nasce no convite (`inviteUser`, [TASK-USER-005](../../../docs/09-tasks/backend/task-user-005-implementar-cadastro-de-usuario.md)) e só muda pela transferência, conforme a [FEAT-USER-005 — Transferência de usuário](../../../docs/03-modulos/usuarios/features/feat-user-005-transferencia-de-usuario.md) e o [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../../docs/02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md). O resumo organizacional mostra só setores e cargos com colaboradores; como nenhum usuário foi convidado nem transferido, os setores não aparecem.

O [Contrato OpenAPI — Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml) define `transferUser` com `x-sura-status: APROVADO_NAO_IMPLEMENTADO`. Na `dev` do `SURA`, em 2026-10-23, o `users-api` não tem a rota, e nenhuma Task a cobre. A [Especificação de UX/UI — Usuários](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md) deixa a transferência fora do escopo, com recorte `posterior` (ver Pendências).

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/users-api`
- **Branch de trabalho:** `backend/task-user-017-transferir-usuario`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

Implementar `transferUser` exatamente como o contrato descreve:

- destino com propriedade, setor e cargo obrigatórios, validado em Estrutura Organizacional (setor ativo na propriedade e cargo do setor), pela mesma consulta que o convite já usa;
- transferência imediata: o vínculo anterior é encerrado e preservado no histórico, e o novo passa a valer;
- permissão `users.users.transfer`, com o alcance por escopo `property` ou `sector` e as duas travas do contrato (hierarquia de cargos e `admin`);
- `roles` obrigatório quando o cargo muda e recusado quando não muda; o `admin` nunca é atribuído nem removido; lista vazia recusada com `USER_WITHOUT_ROLES`;
- com os perfis alterados, invalidação do cache de autorização do usuário na Auth API antes de responder; com a Auth API indisponível, `SERVICE_UNAVAILABLE` e nada muda;
- evento de auditoria (ADR-008).

## Fora do escopo

- A transferência com aceite pelo destino, de recorte `posterior` no contrato;
- a troca de cargo no mesmo setor e na mesma propriedade, pendente no contrato;
- as telas do aplicativo, na [TASK-USER-018](../frontend/task-user-018-transferir-usuario-no-aplicativo.md), que dependem da [TASK-UX-019](../ux-ui/task-ux-019-especificar-a-transferencia-de-usuario.md).

## Regras e referências

- [Contrato OpenAPI — Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml), operação `transferUser` e schema `TransferInput`;
- [FEAT-USER-005 — Transferência de usuário](../../../docs/03-modulos/usuarios/features/feat-user-005-transferencia-de-usuario.md);
- [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../../docs/02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md);
- [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../../docs/02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md);
- [ADR-008 — Retenção e integridade da auditoria](../../../docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md);
- `RN-ORG-118`, nas [Regras de negócio de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão).

## Requisitos técnicos

- A validação do corpo acontece antes de qualquer chamada a outro serviço;
- com Estrutura Organizacional indisponível, a transferência não é feita, e a resposta é HTTP 503;
- encerramento do vínculo anterior e gravação do novo na mesma transação.

## Critérios de aceite

- [ ] Uma transferência válida devolve HTTP 200 com o usuário no novo vínculo oficial, e o usuário tem um único vínculo ativo.
- [ ] O vínculo anterior continua registrado como encerrado, com data e autor.
- [ ] Setor não ativo na propriedade ou cargo que não pertence ao setor retorna HTTP 400 com `VALIDATION_ERROR` e `details.field`, sem alterar o vínculo.
- [ ] Troca de cargo sem `roles`, `roles` sem troca de cargo e `admin` em `roles` retornam HTTP 400 com `VALIDATION_ERROR`.
- [ ] `roles` vazio na troca de cargo retorna HTTP 409 com `USER_WITHOUT_ROLES`; usuário inativo retorna HTTP 409 com `USER_ALREADY_INACTIVE`.
- [ ] Sem `users.users.transfer`, ou com cargo de destino fora do alcance do escopo, ou violando uma das travas, a resposta é HTTP 403 com `FORBIDDEN`.
- [ ] Com os perfis alterados e a Auth API indisponível, a resposta é HTTP 503 com `SERVICE_UNAVAILABLE`, e o vínculo e os perfis não mudam.
- [ ] Com Estrutura Organizacional indisponível, a resposta é HTTP 503, e o vínculo não muda.
- [ ] Cada transferência gera evento de auditoria.
- [ ] Depois de transferir um usuário para um setor de uma propriedade, o resumo organizacional da propriedade mostra o setor com o colaborador.

## Pendências

> **PENDENTE — recorte:** a transferência tem recorte `posterior` na Especificação de UX/UI de Usuários e na de Estrutura Organizacional. Esta Task a antecipa para destravar os testes sem mocks; a mudança de recorte precisa de decisão registrada.
