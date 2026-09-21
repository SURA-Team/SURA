# Tasks transversais de documentação técnica

Este diretório reúne as tasks necessárias para preparar e manter a documentação técnica do SURA. As tasks não substituem os backlogs de Produto e UX/UI Design nem as tasks de implementação vinculadas a features específicas.

## Ordem recomendada

| Ordem | Task | Resultado principal |
| --- | --- | --- |
| 1 | [TASK-DOC-001 — Inventariar e priorizar a documentação técnica](task-doc-001-inventariar-e-priorizar-documentacao-tecnica.md) | Fontes, lacunas, dependências e sequência de execução registradas |
| 2 | [TASK-DOC-002 — Completar a governança documental](task-doc-002-completar-governanca-documental.md) | Glossário e convenções documentais disponíveis |
| 3 | [TASK-DOC-003 — Revisar o HLD geral e registrar as decisões arquiteturais](task-doc-003-revisar-hld-e-registrar-adrs.md) | HLD coerente com ADRs propostos ou aprovados |
| 4 | [TASK-DOC-004 — Preparar a documentação técnica dos módulos](task-doc-004-preparar-documentacao-tecnica-dos-modulos.md) | Overviews e HLDs modulares tecnicamente complementados |
| 5 | [TASK-DOC-005 — Documentar os contratos de integração](task-doc-005-documentar-contratos-de-integracao.md) | Contratos REST, WebSocket e eventos rastreáveis |
| 6 | [TASK-DOC-006 — Preparar as tasks de desenvolvimento das features](task-doc-006-preparar-tasks-de-desenvolvimento.md) | Tasks executáveis de backend, frontend, testes e infraestrutura |
| 7 | [TASK-DOC-007 — Documentar a estratégia e a rastreabilidade de qualidade](task-doc-007-documentar-qualidade.md) | Estratégia, cenários e evidências de teste organizados |
| 8 | [TASK-DOC-008 — Documentar operação, entrega e observabilidade](task-doc-008-documentar-operacao-e-observabilidade.md) | Documentação operacional suficiente para os ambientes previstos |
| 9 | [TASK-DOC-009 — Validar consistência e rastreabilidade documental](task-doc-009-validar-consistencia-e-rastreabilidade.md) | Auditoria final de links, identificadores, lacunas e conflitos |

As tasks podem avançar em paralelo quando suas dependências estiverem disponíveis. A ordem de módulos e features deve seguir a priorização confirmada por Produto. Entregáveis de interface devem utilizar as fontes produzidas pelas tasks de UX/UI já existentes em [`docs/05-experiencia-do-usuario/tasks/`](../../05-experiencia-do-usuario/tasks/).

## Dependências externas ao backlog

- tasks e entregáveis de Produto que definem visão, prioridades, módulos, requisitos, regras e Feature Specs;
- tasks e entregáveis de UX/UI Design existentes no repositório;
- acesso a fontes técnicas mantidas fora deste repositório;
- validações e aprovações das áreas responsáveis.

> **PENDENTE:** registrar os identificadores e links das tasks de Produto, pois elas ainda não estão disponíveis neste repositório.
