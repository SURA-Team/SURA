---
tipo: task
status: aprovado
identificador: TASK-USER-003
modulo:
  - usuarios
  - estrutura-organizacional
area: backend
atualizado_em: 2026-09-29
aprovado_por: Eduardo Kipper
aprovado_em: 2026-09-29
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/usuarios
  - modulo/estrutura-organizacional
---

# TASK-USER-003 — Expor a consulta de vínculos e contagens no Serviço de Usuários

## Objetivo

Implementar no Serviço de Usuários a consulta de vínculos e contagens de colaboradores por propriedade, que Estrutura Organizacional passa a consumir conforme o ADR-016.

## Contexto

Módulo de Usuários, a serviço de Estrutura Organizacional. O [ADR-016](../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md) mantém o dado do colaborador com o seu dono e faz Estrutura Organizacional obtê-lo por consulta síncrona, sem réplica. A [TASK-ORG-005](task-org-005-consulta-de-vinculos-e-contagens.md) implementa o consumo. Esta task implementa a origem.

Esta é a primeira task do módulo de Usuários, que ainda não tem documentação em `docs/03-modulos/usuarios/`.

## Escopo

- Implementar a operação de consulta definida pela [TASK-DOC-030](../documentacao/task-doc-030-elaborar-contrato-openapi-de-usuarios.md);
- devolver os vínculos e a contagem de colaboradores por propriedade;
- verificar a autorização da operação, conforme a [seção 7 do HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md#7-segurança-e-lgpd).

## Fora do escopo

- `POST /users/{id}/transfer` e `POST /users/{id}/inactivate`, que não são dependência da TASK-ORG-005;
- cache sobre o resultado, que fica no consumidor, na TASK-ORG-005;
- demais operações do módulo de Usuários.

## Regras e referências

- [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md);
- [ADR-001 — Persistência por microsserviço](../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md);
- [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md), seções 5.4 e 6.1.

## Dependências

Bloqueada por:

- [TASK-DOC-030 — Elaborar o contrato OpenAPI do Serviço de Usuários](../documentacao/task-doc-030-elaborar-contrato-openapi-de-usuarios.md), que define a operação.

Desbloqueia:

- [TASK-ORG-005 — Consultar vínculos e contagens no Serviço de Usuários](task-org-005-consulta-de-vinculos-e-contagens.md).

## Requisitos técnicos

- A operação é somente leitura e idempotente;
- o dado vem apenas do banco do Serviço de Usuários, e nenhum dado é lido do banco de Estrutura Organizacional;
- a resposta não inclui dado pessoal além do definido no contrato;
- o identificador de correlação recebido é propagado aos logs.

## Critérios de aceite

- [ ] A consulta devolve os vínculos e a contagem de colaboradores de uma propriedade conforme o contrato da TASK-DOC-030.
- [ ] Uma propriedade sem colaboradores devolve contagem zero, e não erro.
- [ ] A contagem devolvida é igual ao número de vínculos da propriedade na base do Serviço de Usuários, segundo o critério de contagem definido no contrato.
- [ ] Uma chamada sem a permissão exigida retorna HTTP 403 com `FORBIDDEN`.
- [ ] A operação não altera nenhum registro.

## Pendências

Nenhuma.
