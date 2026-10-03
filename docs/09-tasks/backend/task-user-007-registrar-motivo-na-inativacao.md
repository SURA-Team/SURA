---
tipo: task
status: aprovado
identificador: TASK-USER-007
execucao:
modulo: usuarios
area: backend
atualizado_em: 2026-10-03
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-03
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/usuarios
---

# TASK-USER-007 — Registrar o motivo na inativação de usuário

## Objetivo

Exigir e registrar o motivo na inativação de usuário e preparar a inclusão em lista restritiva conforme o motivo, conforme a FEAT-USER-006.

## Contexto

Categoria: backend. Módulo: Usuários.

A [FEAT-USER-006 — Inativação de usuário com motivo e lista restritiva](../../03-modulos/usuarios/features/feat-user-006-inativacao-de-usuario.md) faz parte do recorte do MVP. A [TASK-USER-002](task-user-002-inativar-usuario-com-revogacao-imediata.md) implementa `POST /users/{id}/inactivate` com revogação imediata das sessões. Esta Task acrescenta o motivo e a lista restritiva. O motivo entra no contrato pela [TASK-DOC-039](../documentacao/task-doc-039-completar-contrato-de-usuarios-para-as-features.md).

## Repositório e branch

- **Repositório:** PENDENTE
- **Branch de trabalho:** `feature/task-user-007-motivo-na-inativacao`
- **Branch base:** PENDENTE

## O que deve ser feito (escopo)

- Exigir o motivo em `POST /users/{id}/inactivate`;
- registrar o motivo no histórico do vínculo encerrado, conforme `RN-USER-83`, e no evento de auditoria do [ADR-008](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md);
- devolver o motivo no detalhe do usuário inativo;
- incluir a pessoa na lista restritiva quando o motivo exigir, conforme a decisão registrada na pendência.

## O que não deve ser feito (fora do escopo)

- Revogação de sessões e orquestração com a Auth API, tratadas na TASK-USER-002;
- inativação a partir da tela da propriedade e reativação, cujo recorte é `posterior`.

## Regras e referências

- [FEAT-USER-006 — Inativação de usuário com motivo e lista restritiva](../../03-modulos/usuarios/features/feat-user-006-inativacao-de-usuario.md);
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md), `RN-USER-82` a `RN-USER-84`, `RN-ORG-111` e `RN-USER-85` (status: em revisão);
- [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md) e ADR-008.

## Requisitos técnicos

- Inativação sem motivo retorna HTTP 400 com `VALIDATION_ERROR`;
- o motivo não altera a regra de conclusão da TASK-USER-002: a inativação só é concluída depois da confirmação da revogação.

## Dependências

Bloqueada por: [TASK-DOC-039](../documentacao/task-doc-039-completar-contrato-de-usuarios-para-as-features.md) e [TASK-USER-002 — Inativar usuário com revogação imediata](task-user-002-inativar-usuario-com-revogacao-imediata.md).

Desbloqueia: [TASK-USER-008](../frontend/task-user-008-telas-de-usuarios.md).

## Critérios de aceite

- [ ] Uma inativação sem motivo retorna HTTP 400 com `VALIDATION_ERROR` e não altera o usuário.
- [ ] Uma inativação com motivo registra o motivo e o devolve no detalhe do usuário.
- [ ] O evento de auditoria da inativação contém o motivo.
- [ ] Um motivo que exige lista restritiva inclui a pessoa na lista.

## Pendências

> **PENDENTE:** definir o repositório e a branch base. O Serviço de Usuários ainda não existe no repositório de backend.

> **PENDENTE:** definir o catálogo de motivos, quais motivos levam à lista restritiva, como a pessoa é identificada na lista e o efeito da lista. Nenhuma fonte trata do tema. O último critério de aceite não pode ser executado sem essa decisão.
