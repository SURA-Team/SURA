---
tipo: task
status: aprovado
identificador: TASK-USER-007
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

# TASK-USER-007 — Registrar o motivo na inativação de usuário

## Objetivo

Exigir e registrar o motivo na inativação de usuário e preparar a inclusão em lista restritiva conforme o motivo, conforme a FEAT-USER-006. A inclusão em lista restritiva e o registro no histórico do vínculo encerrado ficaram fora desta Task (ver Fora do escopo).

## Contexto

Categoria: backend. Módulo: Usuários.

A [FEAT-USER-006 — Inativação de usuário com motivo e lista restritiva](../../03-modulos/usuarios/features/feat-user-006-inativacao-de-usuario.md) faz parte do recorte do MVP. A [TASK-USER-002](task-user-002-inativar-usuario-com-revogacao-imediata.md) implementa `POST /users/{id}/inactivate` com revogação imediata das sessões. Esta Task acrescenta o motivo e a lista restritiva. O motivo entra no contrato pela [TASK-DOC-039](../documentacao/task-doc-039-completar-contrato-de-usuarios-para-as-features.md).

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/users-api`
- **Branch de trabalho:** `feature/task-user-007-motivo-na-inativacao`, no [SURA#92](https://github.com/SURA-Team/SURA/pull/92)
- **Branch base:** `dev`
- **Responsável:** João Emanuel Danielski

## O que deve ser feito (escopo)

- Exigir o motivo em `POST /users/{id}/inactivate`;
- registrar o motivo no histórico do vínculo encerrado, conforme `RN-USER-83` (ver Fora do escopo), e no evento de auditoria do [ADR-008](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md);
- devolver o motivo no detalhe do usuário inativo;
- incluir a pessoa na lista restritiva quando o motivo exigir, conforme a decisão registrada na pendência (ver Fora do escopo).

## O que não deve ser feito (fora do escopo)

- Revogação de sessões e orquestração com a Auth API, tratadas na TASK-USER-002;
- inativação a partir da tela da propriedade e reativação, cujo recorte é `posterior`;
- a inclusão na lista restritiva, que nenhuma fonte define: nem esta Task nem o contrato de Usuários dizem quais motivos levam à lista, como a pessoa é identificada nela e qual o efeito da lista. Por decisão de Eduardo Kipper em 2026-10-22, registrada na [revisão do docs-sura#156](https://github.com/SURA-Team/docs-sura/pull/156#pullrequestreview-5615645079), o critério de aceite correspondente sai desta Task (ver Pendências);
- o registro do motivo no histórico do vínculo encerrado (`RN-USER-82` e `RN-USER-83`), que o Serviço de Usuários ainda não guarda. Por decisão de Eduardo Kipper em 2026-10-22, registrada na [revisão do docs-sura#156](https://github.com/SURA-Team/docs-sura/pull/156#pullrequestreview-5615645079), esse registro sai desta Task (ver Pendências).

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

- [x] Uma inativação sem motivo retorna HTTP 400 com `VALIDATION_ERROR` e não altera o usuário.
- [x] Uma inativação com motivo registra o motivo e o devolve no detalhe do usuário.
- [x] O evento de auditoria da inativação contém o motivo.

## Pendências

> **PENDENTE:** definir quais motivos levam à lista restritiva, como a pessoa é identificada na lista e o efeito da lista. O contrato de Usuários também deixa a lista fora de `inactivateUser`. Por decisão de Eduardo Kipper em 2026-10-22, registrada na [revisão do docs-sura#156](https://github.com/SURA-Team/docs-sura/pull/156#pullrequestreview-5615645079), saiu desta Task o critério "Um motivo que exige lista restritiva inclui a pessoa na lista".

> **PENDENTE:** o Serviço de Usuários ainda não guarda o histórico do vínculo encerrado (`RN-USER-82` e `RN-USER-83`), que a TASK-USER-002 deixou para uma Task a definir por Eduardo Kipper. Até lá, o motivo fica no registro da inativação e no evento de auditoria. O vínculo oficial deixa de ser devolvido para o usuário inativo, mas os identificadores continuam guardados. O registro saiu desta Task por decisão de Eduardo Kipper em 2026-10-22, registrada na [revisão do docs-sura#156](https://github.com/SURA-Team/docs-sura/pull/156#pullrequestreview-5615645079).

Resolvidas em 2026-10-22:

- **Repositório e branch:** o Serviço de Usuários existe em `services/users-api` do `SURA-Team/SURA`, com base `dev`;
- **Catálogo de motivos:** o contrato de Usuários define `reason` como texto livre e obrigatório, sem catálogo de motivos, por decisão de Eduardo Kipper em 2026-10-06.
