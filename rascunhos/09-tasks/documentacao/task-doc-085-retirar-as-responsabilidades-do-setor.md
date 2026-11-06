---
tipo: task
status: rascunho
identificador: TASK-DOC-085
modulo: estrutura-organizacional
area: documentacao
atualizado_em: 2026-11-06
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
  - area/documentacao
  - modulo/estrutura-organizacional
---

# TASK-DOC-085 — Retirar as responsabilidades do setor do acervo

## Objetivo

Retirar do acervo de Estrutura Organizacional as responsabilidades do setor, descontinuadas por Eduardo Kipper, e deixar registrado em cada documento afetado que o setor não tem responsável.

## Contexto

Categoria: documentação. Módulo: Estrutura Organizacional. Origem: [TASK-DOC-066 — Definir os bloqueios de inativação e de retirada de vínculo](../../../docs/09-tasks/documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md).

Decisões registradas na página de decisões da TASK-DOC-066:

- Eduardo Kipper, 2026-10-31 (pergunta 6): "Não teremos responsabilidades do setor descritas, foi descontinuado, pode remover da documentação existente." Opção não escolhida: manter as responsabilidades ativas como impedimento da inativação do setor, com pendência de fonte.
- Guilherme Fischer, 2026-11-06: a retirada não é feita na TASK-DOC-066, que fica no escopo original, e passa para esta Task. Opção não escolhida: retirar tudo na TASK-DOC-066.

O assunto aparece hoje, ao menos, nestes documentos de `docs/`:

| Documento | Onde |
| --- | --- |
| [Regras de Negócio — Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (em revisão) | Seção 6 (Responsáveis), `RN-ORG-49`, `RN-ORG-59`, `RN-ORG-64`, `RN-ORG-133` e a tabela de rastreabilidade (`RB-GCA-087-H` e `RB-GCA-108-B`) |
| [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) | `activeResponsibilitiesCount` no 409 de `inactivateSector` |
| [Casos de uso de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/casos-de-uso.md) (em revisão) | "Definir Responsável pelo Setor" |
| [Matriz de permissões de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/matriz-de-permissoes.md) (em revisão) | "Definir Responsável pelo Setor" |
| [Modelo de dados conceitual inicial](../../../docs/02-arquitetura/diagramas/modelo-de-dados-conceitual-inicial.md) | "Responsável pelo setor" |
| [Fluxos principais do usuário — Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/userflows/fluxos-principais-do-usuario-estrutura-organizacional.md) | "Definir ou alterar o responsável pelo setor" |
| [Especificação de UX/UI — Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md) | Edição do responsável |
| [TASK-DOC-046](../../../docs/09-tasks/documentacao/task-doc-046-declarar-contagem-de-vinculos-por-setor.md), [TASK-ORG-035](../../../docs/09-tasks/frontend/task-org-035-atualizar-o-setor-na-propriedade.md), [TASK-ORG-038](../../../docs/09-tasks/frontend/task-org-038-atualizar-o-detalhe-e-a-inativacao-do-setor.md) e [TASK-ORG-060](../../../docs/09-tasks/backend/task-org-060-bloqueios-de-inativacao-e-retirada.md) | Responsável pelo setor ou contagem de responsabilidades |

A lista é ponto de partida, não inventário fechado: a busca completa faz parte do escopo.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-085-retirar-as-responsabilidades-do-setor`
- **Branch base:** `main`
- **Responsável:** Guilherme Fischer

## Escopo

- Buscar em `docs/` todas as menções às responsabilidades do setor e ao responsável pelo setor, inclusive pelas propriedades `modulo` e pelas tags;
- nas Regras de Negócio (em revisão), editadas no lugar, descontinuar as regras que tratam só das responsabilidades do setor, com a decisão e a data, sem reutilizar os identificadores, e ajustar as regras que as citam junto com outros assuntos;
- propor em `rascunhos/`, no caminho espelhado, as novas versões dos documentos `aprovado` afetados, inclusive a retirada de `activeResponsibilitiesCount` do contrato;
- editar no lugar os documentos `em-revisao` afetados;
- listar as Tasks afetadas e o impacto em cada uma, sem alterá-las.

## Fora do escopo

- O responsável da propriedade, que continua existindo;
- a implementação no `org-api`, no `users-api` e no aplicativo;
- os bloqueios de inativação e de retirada, na TASK-DOC-066;
- as Tasks afetadas, que são revistas pela pessoa responsável por cada uma.

## Regras e referências

- `RN-ORG-49`, `RN-ORG-59`, `RN-ORG-64` e `RN-ORG-133`, nas Regras de Negócio — Estrutura Organizacional (em revisão);
- [Convenções do vault Obsidian](../../../docs/00-governanca/convencoes-do-vault-obsidian.md), para as propriedades dos documentos;
- [Fluxo de alteração do acervo](../../../docs/00-governanca/fluxo-de-alteracao-do-acervo.md).

## Dependências

- Resolver o conflito com a TASK-DOC-083 (ver Pendências) antes de alterar documentos.

## Critérios de aceite

- [ ] A busca em `docs/` está registrada no pull request, com a lista de cada documento que cita as responsabilidades do setor ou o responsável pelo setor.
- [ ] Cada regra que trata só das responsabilidades do setor está descontinuada, com a decisão de Eduardo Kipper de 2026-10-31 e sem reutilização do identificador.
- [ ] Nenhum documento de `docs/` ou de `rascunhos/` alterado por esta Task cita responsabilidades do setor como vigentes.
- [ ] O contrato proposto em `rascunhos/` não tem `activeResponsibilitiesCount` e passa na validação OpenAPI.
- [ ] As Tasks afetadas estão listadas, com o impacto em cada uma, e nenhuma foi alterada.
- [ ] O conflito com a TASK-DOC-083 está resolvido, com quem decidiu e a data.
- [ ] Os campos `aprovado_por` e `aprovado_em` dos documentos alterados não foram preenchidos pela IA.

## Pendências

> **PENDENTE (conflito):** a TASK-DOC-083 — Definir os responsáveis de propriedade e de setor, aprovada por Eduardo Kipper em 2026-10-28 e ainda fora da `main` (branch `docs/task-doc-051-matriz-de-permissoes-da-estrutura`), registra que "o setor passa a ter responsáveis", que respondem pelas pastas do setor na sede em Arquivos. A decisão de Eduardo Kipper de 2026-10-31 descontinua as responsabilidades do setor. Confirmar com Eduardo Kipper qual vale e se as duas tratam do mesmo conceito; se valer a de 2026-10-31, a TASK-DOC-083 e a TASK-DOC-082 também precisam ser revistas.
