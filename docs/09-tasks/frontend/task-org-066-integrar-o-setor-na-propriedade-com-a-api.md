---
tipo: task
status: obsoleto
identificador: TASK-ORG-066
modulo: estrutura-organizacional
area: frontend
atualizado_em: 2026-11-12
tags:
  - tipo/task
  - status/obsoleto
  - area/frontend
  - modulo/estrutura-organizacional
---

# TASK-ORG-066 — Integrar o setor na propriedade com a API real

Substituída pela spec specs/009-setor-na-propriedade/ (ADR-039).

## Objetivo

Implementar no aplicativo a camada de serviço do setor dentro da propriedade no modo API, com as operações aprovadas na TASK-DOC-068 e implementadas na TASK-ORG-063, sem alteração visual.

## Contexto

Categoria: frontend (não visual). Módulo: Estrutura Organizacional. Origem: levantamento de impactos da revisão de telas de 2026-10-28 e código do `sura-app` (`origin/dev`).

- `src/services/property-sectors/property-sectors-service.js:3-25` usa o mock nos modos mock e API, e `isPropertySectorDetailAvailable()` devolve `false`.
- As ações do setor na propriedade (frames PROP 05 a 05.2) não têm operação no contrato. A TASK-DOC-068 decide quais existem, e a TASK-ORG-063 as implementa no backend.

## Repositório e branch

- **Repositório:** `SURA-Team/sura-app`
- **Branch de trabalho:** `feature/task-org-066-setor-na-propriedade-com-a-api`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

- Criar a implementação `*.api.js` das operações aprovadas na TASK-DOC-068, no padrão dos demais serviços;
- ligar o modo API do serviço e fazer `isPropertySectorDetailAvailable()` refletir a disponibilidade real;
- tratar os erros que o contrato definir para essas operações;
- testes automatizados do serviço.

## Fora do escopo

- As telas, na [TASK-ORG-035](../../../docs/09-tasks/frontend/task-org-035-atualizar-o-setor-na-propriedade.md);
- ações que a TASK-DOC-068 não aprovar.

## Regras e referências

- TASK-DOC-068, decisão sobre as ações;
- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml);
- [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../../docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md).

## Requisitos técnicos

- Só implementar as operações que a TASK-DOC-068 aprovar e que estiverem no contrato;
- manter a implementação de mock para o modo mock.

## Dependências

- TASK-DOC-068 e TASK-ORG-063;
- destrava a verificação contra a API real da [TASK-ORG-035](../../../docs/09-tasks/frontend/task-org-035-atualizar-o-setor-na-propriedade.md).

## Critérios de aceite

- [ ] No modo API, cada operação aprovada na TASK-DOC-068 chama a rota descrita no contrato, sem usar o mock.
- [ ] `isPropertySectorDetailAvailable()` devolve `true` no modo API quando as operações estão disponíveis.
- [ ] Os erros definidos no contrato para essas operações são tratados e cobertos por teste automatizado.
- [ ] O modo mock continua funcionando.

## Pendências

> **PENDENTE:** decisão da TASK-DOC-068 sobre as ações do setor na propriedade. Se nenhuma ação for aprovada, esta Task deve ser descontinuada.
