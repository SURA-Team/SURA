---
tipo: indice
status: em-revisao
area: backend
atualizado_em: 2026-09-23
aprovado_por:
aprovado_em:
tags:
  - tipo/indice
  - status/em-revisao
  - area/backend
---

# Área — Backend

Reúne as tasks de implementação dos serviços.

Busca sempre atualizada: `tag:#area/backend`

## Tasks

As Tasks de backend estão em elaboração em `rascunhos/` e decorrem dos ADRs aprovados em 2026-09-23. O índice completo, com links e situação de cada uma, está em [Tasks do SURA](../../09-tasks/README.md).

| Módulo | Tasks |
| --- | --- |
| Autenticação e Acessos | `TASK-AUTH-014` a `TASK-AUTH-018` e `TASK-AUTH-021` a `TASK-AUTH-028` |
| Estrutura Organizacional | `TASK-ORG-001` a `TASK-ORG-005` |
| Arquivos | `TASK-ARQ-001` |

Duas delas estão bloqueadas por módulos sem contrato: a `TASK-AUTH-018` depende de Estrutura Organizacional expor papéis e permissões, e a `TASK-ORG-005` depende do contrato do Serviço de Usuários. A `TASK-ARQ-001` registra a mesma limitação para o módulo de Arquivos.

Os identificadores `TASK-AUTH-001` a `TASK-AUTH-013` pertenceram a Tasks removidas do repositório e não devem ser reutilizados.

## Onde estão as fontes

- Comportamento esperado: [Área — Produto](area-produto.md)
- Interface: [Área — Contratos](area-contratos.md)
- Decisões técnicas: [Área — Arquitetura](area-arquitetura.md)
- Índice completo das tasks: [Tasks do SURA](../../09-tasks/README.md)
- [Mapa das áreas](README.md)

## Pendências

> **PENDENTE:** registrar as próximas entregas de backend a partir das fontes vigentes.
