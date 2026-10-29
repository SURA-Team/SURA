---
tipo: task
status: rascunho
identificador: TASK-DOC-056
execucao: concluida
modulo:
  - estrutura-organizacional
  - usuarios
  - arquivos
area: documentacao
atualizado_em: 2026-10-29
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
  - execucao/concluida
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

- [x] O tamanho de página e o comportamento de "Mostrar mais" estão registrados, com o valor de `pageSize` usado nas chamadas.
- [x] A origem da contagem de "Ver N resultados" está registrada: `totalItems` de uma chamada ou outra operação.
- [x] As opções de "Ordenar" estão listadas por tela e correspondem a valores de `sortBy` e `sortOrder` dos contratos, ou a mudança necessária no contrato está registrada.
- [x] O rascunho está definido: local ou no servidor, validade, comportamento de "Cancelar", tratamento de arquivo já escolhido e avaliação de LGPD; ou a decisão de não ter rascunho está registrada.
- [x] A estimativa de tempo das etapas está registrada como fixa ou calculada, ou como removida.
- [x] Cada decisão traz quem decidiu e a data; o que não foi decidido continua como `PENDENTE`.
- [x] As novas versões dos documentos aprovados estão em `rascunhos/`, sem `aprovado_por` nem `aprovado_em` preenchidos.

## Resultado

As decisões são de Eduardo Kipper e Bianca Volpato, em 2026-10-29, salvo onde indicado. Estão registradas nas seções 4.4 e 4.5 da [Especificação de UX/UI — Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), na seção 4.3 da [Especificação de UX/UI — Usuários](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md), na seção 4.4 da [Especificação de UX/UI — Arquivos](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-arquivos.md) e na [FEAT-ORG-007 — Busca de propriedades, setores e cargos](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-007-busca-na-estrutura-organizacional.md).

| Padrão | Decisão |
|---|---|
| "Mostrar mais" | Substitui a paginação em todas as listas, com 10 itens por carga (`pageSize=10`). O botão mostra 10 ou a quantidade que falta, a contagem é acumulada e o botão some quando não há mais itens |
| "Ver N resultados" | Contagem antes de aplicar os filtros, pelo `totalItems` da própria listagem (Eduardo Kipper). Mostra 0 sem itens e nenhum número na falha |
| "Ordenar" | Em todas as listas, com os critérios "Nome" e "Data" e a seta para a direção (Eduardo Kipper). Propriedades, setores, cargos e usuários abrem de A a Z, sem prioridade por situação; Arquivos abre dos mais recentes. A ordem não é guardada. A ordenação de `listPropertyLinkedUsers`, da lista de propriedades do setor e de `listInvitations` exige mudança de contrato, registrada como `PENDENTE` |
| "Etapa X de Y · cerca de N min" | Mantida, fixa, para o formulário inteiro, com os tempos por cadastro (Eduardo Kipper). O convite mantém "Etapa única" (Bianca Volpato) |
| "Rascunho salvo" | Mantido, no aparelho, salvo ao sair de cada campo preenchido (Eduardo Kipper), um por tipo de cadastro, válido por 7 dias, com o arquivo ou a foto escolhidos. "Cancelar" mantém o rascunho nos cadastros e substitui em parte a decisão de 2026-10-08; nas edições, "Descartar alterações?" continua. Sem ADR, porque o rascunho não fica no servidor |

## Pendências

> **Decisão:** por Eduardo Kipper em 2026-10-29, para esta Task, basta que a avaliação de LGPD do rascunho esteja encaminhada ao Jurídico para que o critério de aceite do rascunho seja considerado atendido.

> **PENDENTE:** avaliação de LGPD do rascunho guardado no aparelho, a cargo do Jurídico, antes da TASK-ORG-064. Lembrete para Eduardo Kipper no Suricato, para 2026-11-02.

> **PENDENTE:** responsável por esta Task, ainda não registrado na seção Repositório e branch.

As demais pendências decorrentes estão nos documentos acima: estados de carregando e de erro do "Mostrar mais" (lembrete para Bianca Volpato no Suricato, para 2026-11-02), mudanças de contrato para a ordenação, detalhes de UX do rascunho, conflito da `RN-ORG-169` e da `RN-ORG-170` com a ordem alfabética, e registro na Especificação de UX/UI — Vínculos.
