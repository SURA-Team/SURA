---
tipo: task
status: aprovado
identificador: TASK-DOC-056
modulo:
  - estrutura-organizacional
  - usuarios
  - arquivos
area: documentacao
atualizado_em: 2026-10-28
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-28
tags:
  - tipo/task
  - status/aprovado
  - area/documentacao
  - modulo/estrutura-organizacional
  - modulo/usuarios
  - modulo/arquivos
---

# TASK-DOC-056 — Registrar os padrões transversais das telas revisadas

## Objetivo

Levar à UX e ao PO a decisão sobre os padrões de interface introduzidos pela REVIEW TELAS sem fonte documental — paginação por "Mostrar mais", contagem prévia, ordenação, indicação de etapa e rascunho salvo — e registrá-la nos documentos indicados.

## Contexto

Categoria: documentação. Módulos: Estrutura Organizacional, Usuários e Arquivos. Origem: levantamento de impactos da revisão de telas de 2026-10-28, sobre as seções `2541:7492`, `2541:11126`, `2541:13766`, `2541:15861`, `2541:18289` e `2541:22795` do arquivo Figma `3MlgOKlfzupVt9GX9dqxdw` (REVIEW TELAS).

Padrões dos frames sem fonte documental:

| Padrão | Situação no acervo |
|---|---|
| "Mostrar mais N", com N = 6, no lugar da paginação | O contrato usa 20 itens por página por padrão |
| "Ver N resultados", com contagem prévia | Sem operação de contagem definida |
| "Ordenar: …" | Sem opções de ordenação definidas por tela |
| "Etapa X de Y · cerca de N min" | Sem fonte para a estimativa de tempo |
| "Rascunho salvo" | Contradiz a decisão de Bianca Volpato de 2026-10-08: "Cancelar" sai do fluxo sem salvar ([Especificação de UX/UI — Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), seção 4.2; texto equivalente na seção 4.2 da [Especificação de UX/UI — Usuários](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md)) |

Seis Tasks aprovadas exigem "Rascunho salvo" sem registrar o conflito: [TASK-ORG-030](../../../docs/09-tasks/frontend/task-org-030-atualizar-o-cadastro-de-propriedade.md), [TASK-ORG-037](../../../docs/09-tasks/frontend/task-org-037-atualizar-o-cadastro-de-setor.md), [TASK-ORG-042](../../../docs/09-tasks/frontend/task-org-042-atualizar-o-cadastro-de-cargo.md) (como critério de aceite), [TASK-ORG-049](../../../docs/09-tasks/frontend/task-org-049-ajustar-os-cadastros-de-setor-e-de-cargo-sem-vinculos.md), [TASK-ARQ-009](../../../docs/09-tasks/frontend/task-arq-009-atualizar-o-envio-de-arquivo.md) (o que implicaria guardar o arquivo no aparelho) e [TASK-USER-024](../../../docs/09-tasks/frontend/task-user-024-atualizar-o-convite-de-colaborador.md).

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-056-padroes-transversais-das-telas`
- **Branch base:** `main`
- **Responsável:** PENDENTE

## Escopo

- Levar à UX e ao PO as perguntas da seção Pendências e registrar as respostas, com quem decidiu e a data;
- registrar tamanho de página, "Mostrar mais", contagem prévia, ordenação e indicação de etapa nas especificações de UX/UI de Estrutura Organizacional, Usuários e Arquivos, e tamanho de página e ordenação na [FEAT-ORG-007 — Busca de propriedades, setores e cargos](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-007-busca-na-estrutura-organizacional.md);
- registrar o comportamento do rascunho e de "Cancelar" nas mesmas especificações;
- se o rascunho for guardado no servidor, propor um ADR com status `Proposto`, com o próximo número livre — o ADR-031 está reservado para a TASK-DOC-074;
- como as especificações e a FEAT-ORG-007 estão `aprovado`, propor as novas versões em `rascunhos/`, no caminho espelhado, para aprovação dos autores.

## Fora do escopo

- Escolher qualquer um dos comportamentos sem decisão da UX ou do PO;
- implementar o rascunho, na TASK-ORG-064;
- revisar as Tasks visuais afetadas, na TASK-DOC-079;
- os padrões específicos de Arquivos, na TASK-DOC-076.

## Regras e referências

- [Especificação de UX/UI — Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md);
- [Especificação de UX/UI — Usuários](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md);
- [Especificação de UX/UI — Arquivos](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-arquivos.md);
- [FEAT-ORG-007 — Busca de propriedades, setores e cargos](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-007-busca-na-estrutura-organizacional.md);
- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml) e [Contrato OpenAPI de Arquivos](../../../docs/04-contratos/openapi/arquivos.openapi.yaml): `pageSize`, `totalItems`, `sortBy` e `sortOrder`.

## Dependências

- Decisão da UX e do PO;
- destrava a TASK-ORG-064 (mecanismo de rascunho) e a TASK-DOC-076;
- destrava as Tasks visuais TASK-ORG-030, TASK-ORG-037, TASK-ORG-042, TASK-ORG-049, TASK-ARQ-009 e TASK-USER-024, cuja revisão fica na TASK-DOC-079.

## Critérios de aceite

- [ ] O tamanho de página e o comportamento de "Mostrar mais" estão registrados, com o valor de `pageSize` usado nas chamadas.
- [ ] A origem da contagem de "Ver N resultados" está registrada: `totalItems` de uma chamada ou outra operação.
- [ ] As opções de "Ordenar" estão listadas por tela e correspondem a valores de `sortBy` e `sortOrder` dos contratos, ou a mudança necessária no contrato está registrada.
- [ ] O rascunho está definido: local ou no servidor, validade, comportamento de "Cancelar", tratamento de arquivo já escolhido e avaliação de LGPD; ou a decisão de não ter rascunho está registrada.
- [ ] A estimativa de tempo das etapas está registrada como fixa ou calculada, ou como removida.
- [ ] Cada decisão traz quem decidiu e a data; o que não foi decidido continua como `PENDENTE`.
- [ ] As novas versões dos documentos aprovados estão em `rascunhos/`, sem `aprovado_por` nem `aprovado_em` preenchidos.

## Pendências

> **PENDENTE:** tamanho de página e comportamento de "Mostrar mais" (UX/PO). Registro nas especificações de UX/UI e na FEAT-ORG-007.

> **PENDENTE:** origem da contagem prévia de "Ver N resultados" (UX/PO). Registro nas especificações de UX/UI e, se exigir operação nova, nos contratos.

> **PENDENTE:** opções de ordenação por tela (UX/PO). Registro nas especificações de UX/UI e na FEAT-ORG-007.

> **PENDENTE:** manter ou remover "Rascunho salvo", que contradiz a decisão de 2026-10-08 (UX/PO). Se mantido: local ou servidor, validade, "Cancelar", arquivo já escolhido e LGPD; se no servidor, ADR `Proposto`.

> **PENDENTE:** estimativa de tempo das etapas fixa, calculada ou removida (UX).
