---
tipo: task
status: aprovado
identificador: TASK-DOC-080
area: documentacao
atualizado_em: 2026-10-28
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-28
tags:
  - tipo/task
  - status/aprovado
  - area/documentacao
---

# TASK-DOC-080 — Corrigir a higiene do acervo

## Objetivo

Eliminar do acervo os rascunhos que estão na `main`, os links para os mapas de área descontinuados e os textos de status que não correspondem aos blocos de propriedades.

## Contexto

Categoria: documentação. Sem módulo específico. Origem: levantamento de impactos da revisão de telas de 2026-10-28, conferido em `origin/main` (c43e045).

- A `main` contém `rascunhos/02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md` e `rascunhos/04-contratos/openapi/usuarios.openapi.yaml`, contra a regra de que, na `main`, `rascunhos/` guarda só o próprio README.
- 63 arquivos de `docs/` e o `README.md` da raiz têm links para `00-governanca/areas/`, mapas descontinuados.
- Textos de status obsoletos:
  - [Convenções do vault Obsidian](../../../docs/00-governanca/convencoes-do-vault-obsidian.md), seção 4: diz que nenhum documento está `aprovado`;
  - [Referências do Figma — SURA](../../../docs/05-experiencia-do-usuario/figma/referencias-do-figma.md), linha 78: diz que as Convenções do vault estão `em-revisao`;
  - [Tasks do SURA](../../../docs/09-tasks/README.md), linha 84: mostra a TASK-DOC-016 como `rascunho`, mas ela está `aprovado`.
- A [FEAT-ORG-008 — Vínculos](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md) não tem a tag `area/produto`, embora tenha `area: produto`.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-080-higiene-do-acervo`
- **Branch base:** `main`
- **Responsável:** PENDENTE

## Escopo

- Levar a quem aprova cada documento a decisão sobre os dois rascunhos da `main`: promover, com a aprovação registrada, ou remover;
- remover os links para `00-governanca/areas/`; nos documentos `aprovado`, por nova versão em `rascunhos/`, conforme o [Fluxo de alteração do acervo](../../../docs/00-governanca/fluxo-de-alteracao-do-acervo.md);
- corrigir os três textos de status obsoletos;
- acrescentar a tag `area/produto` à FEAT-ORG-008, edição no lugar permitida pela regra 5 do [AGENTS.md](../../../AGENTS.md).

## Fora do escopo

- Alterar conteúdo dos documentos além dos links, das tags e dos textos de status citados;
- recriar os mapas de área.

## Regras e referências

- [AGENTS.md](../../../AGENTS.md), seção "Acervo e elaboração";
- [Convenções do vault Obsidian](../../../docs/00-governanca/convencoes-do-vault-obsidian.md), seções 4, 6 e 7;
- [Fluxo de alteração do acervo](../../../docs/00-governanca/fluxo-de-alteracao-do-acervo.md).

## Dependências

- Decisão humana sobre os dois rascunhos da `main`;
- nenhuma outra; pode começar já.

## Critérios de aceite

- [ ] Na branch, `rascunhos/` contém só o próprio README e as novas versões criadas por esta Task; os dois arquivos citados foram promovidos com aprovação registrada ou removidos por decisão registrada no pull request.
- [ ] `git grep "00-governanca/areas/" -- docs README.md` não retorna resultado, considerando as novas versões em `rascunhos/` no lugar dos documentos `aprovado`.
- [ ] A seção 4 das Convenções do vault, a linha 78 de Referências do Figma e a linha da TASK-DOC-016 em Tasks do SURA estão coerentes com os blocos de propriedades.
- [ ] A FEAT-ORG-008 tem a tag `area/produto`.
- [ ] As novas versões de documentos `aprovado` estão submetidas ao autor para aprovação.

## Pendências

> **PENDENTE:** decisão sobre `rascunhos/02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md` e `rascunhos/04-contratos/openapi/usuarios.openapi.yaml` na `main`: promover ou remover.
