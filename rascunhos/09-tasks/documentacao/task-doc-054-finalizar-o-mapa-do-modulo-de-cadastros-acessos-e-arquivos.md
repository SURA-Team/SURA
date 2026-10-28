---
tipo: task
status: rascunho
identificador: TASK-DOC-054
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
  - status/rascunho
  - area/documentacao
  - modulo/estrutura-organizacional
  - modulo/usuarios
  - modulo/arquivos
---

# TASK-DOC-054 — Finalizar o Mapa do módulo Gestão de cadastros, acessos e arquivos

## Objetivo

Revisar o [Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../../../docs/05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md) (status: em revisão) até que reflita a navegação da REVIEW TELAS e tenha as pendências resolvidas ou encaminhadas, para que possa ser submetido à autora para aprovação.

## Contexto

Categoria: revisão de documento. Módulos: Estrutura Organizacional, Usuários e Arquivos. Origem: levantamento de impactos da revisão de telas de 2026-10-28.

Situação do documento:

- o status é `em-revisao`, mas `aprovado_por` e `aprovado_em` estão preenchidos (Bianca Volpato, 2026-10-15);
- a nota "Fontes ainda não incorporadas" está obsoleta: cita o ADR-026 e o ADR-027 como propostos, e ambos já estão aprovados;
- há 9 `PENDENTE`;
- o sitemap não inclui o menu Vínculos (frame VINC 01 da REVIEW TELAS, seções `2541:*` do arquivo Figma `3MlgOKlfzupVt9GX9dqxdw`).

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-054-mapa-do-modulo-de-cadastros`
- **Branch base:** `main`
- **Responsável:** PENDENTE

## Escopo

- Editar o documento no lugar, mantendo `status: em-revisao`;
- incluir o menu Vínculos e a navegação revisada da REVIEW TELAS, conforme a [FEAT-ORG-008 — Vínculos](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md) e o [Fluxo do Usuário — Vínculos](../../../docs/05-experiencia-do-usuario/userflows/fluxo-de-vinculos.md);
- atualizar a nota de fontes conforme o status atual do [ADR-026 — Convite e credencial temporária](../../../docs/02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md) e do [ADR-027 — Consulta de endereço por CEP com ViaCEP](../../../docs/02-arquitetura/adrs/ADR-027-consulta-de-endereco-por-cep-com-viacep.md);
- resolver cada um dos 9 `PENDENTE` com fonte, ou apontá-lo para a task deste lote que decide o assunto (por exemplo, TASK-DOC-071, TASK-DOC-072 e TASK-DOC-076);
- apresentar à autora a incoerência entre status e aprovação: ela reaprova a versão revisada, ou os campos de aprovação são esvaziados até nova aprovação, por decisão dela;
- submeter a revisão à autora para aprovação, sem preencher `aprovado_por` nem `aprovado_em`.

## Fora do escopo

- As decisões de Vínculos, Usuários e Arquivos, nas TASK-DOC-071, TASK-DOC-072 e TASK-DOC-076;
- a atualização das referências do Figma nas especificações, na TASK-DOC-077.

## Regras e referências

- [FEAT-ORG-008 — Vínculos](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md);
- [Especificação de UX/UI — Vínculos](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-vinculos.md);
- [Fluxo do Usuário — Vínculos](../../../docs/05-experiencia-do-usuario/userflows/fluxo-de-vinculos.md);
- [Referências do Figma — SURA](../../../docs/05-experiencia-do-usuario/figma/referencias-do-figma.md).

## Dependências

- TASK-DOC-071 (Vínculos), TASK-DOC-072 (edição por terceiros e reativação de usuário) e TASK-DOC-076 (Arquivos), que decidem parte dos `PENDENTE`.

## Critérios de aceite

- [ ] O sitemap inclui o menu Vínculos e as telas de navegação da REVIEW TELAS, com links para os frames.
- [ ] A nota de fontes reflete o status atual do ADR-026 e do ADR-027.
- [ ] Cada um dos 9 `PENDENTE` está resolvido, com fonte, ou aponta para a task deste lote que o decide.
- [ ] Status e aprovação estão coerentes, conforme a escolha da autora: reaprovação registrada por ela ou campos de aprovação vazios.
- [ ] A revisão foi submetida à autora, e nenhum campo de aprovação foi preenchido pela IA.

## Pendências

> **PENDENTE:** confirmar com a UX que a REVIEW TELAS substitui as seções antigas do Figma, decisão tratada na TASK-DOC-077.
