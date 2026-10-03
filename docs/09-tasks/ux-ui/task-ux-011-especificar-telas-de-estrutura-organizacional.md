---
tipo: task
status: aprovado
identificador: TASK-UX-011
execucao:
modulo: estrutura-organizacional
area: ux-ui
atualizado_em: 2026-10-03
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-03
tags:
  - tipo/task
  - status/aprovado
  - area/ux-ui
  - modulo/estrutura-organizacional
---

# TASK-UX-011 — Especificar as telas de Estrutura Organizacional do MVP

## Objetivo

Produzir a especificação de UX/UI das telas de propriedades, setores e cargos do MVP, com estados, validações e referências do Figma, para orientar as Tasks de frontend.

## Contexto

Categoria: UX/UI. Módulo: Estrutura Organizacional.

Fazem parte do recorte do MVP a [FEAT-ORG-001](../../03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md), a [FEAT-ORG-002](../../03-modulos/estrutura-organizacional/features/feat-org-002-vinculo-de-setores-a-propriedade.md), a [FEAT-ORG-003](../../03-modulos/estrutura-organizacional/features/feat-org-003-cadastro-e-manutencao-de-setores.md), a [FEAT-ORG-004](../../03-modulos/estrutura-organizacional/features/feat-org-004-vinculo-de-cargos-ao-setor.md), a parte de catálogo da [FEAT-ORG-005](../../03-modulos/estrutura-organizacional/features/feat-org-005-catalogo-de-cargos.md) e a [FEAT-ORG-007](../../03-modulos/estrutura-organizacional/features/feat-org-007-busca-na-estrutura-organizacional.md). Os [Fluxos principais do usuário de Estrutura Organizacional](../../05-experiencia-do-usuario/userflows/fluxos-principais-do-usuario-estrutura-organizacional.md) já descrevem a navegação.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-ux-011-telas-de-estrutura-organizacional`
- **Branch base:** `main`

## O que deve ser feito (escopo)

- Especificar as telas de lista, cadastro, detalhe, edição e inativação de propriedade, incluindo a foto e os setores vinculados;
- especificar as telas de lista, cadastro, detalhe, edição e inativação de setor, incluindo o vínculo de cargos e a exportação do relatório;
- especificar as telas do catálogo de cargos;
- especificar a busca e os filtros de cada lista;
- registrar, por tela, os estados aplicáveis: carregando, vazio, nenhum resultado, erro, sem permissão, confirmação, alteração salva e conflito de edição concorrente;
- referenciar cada frame do Figma por link e os componentes do Design System pelo nome.

## O que não deve ser feito (fora do escopo)

- Histórico, ocupantes do cargo e transferência ou inativação de usuários pela propriedade, cujo recorte é `posterior`;
- reproduzir propriedades visuais do Figma ou do Design System, conforme o [Guia para agentes de IA](../../00-governanca/guia-para-agentes-de-ia.md#51-responsabilidades-documentais);
- decidir regras de negócio em aberto nas Feature Specs.

## Regras e referências

- Feature Specs listadas no contexto;
- [Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../../05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md), seções 16 e 17 (status: em revisão);
- [TASK-UX-010 — Disponibilizar no repositório as referências do Figma e os wireframes](task-ux-010-disponibilizar-referencias-do-figma-no-repositorio.md);
- [Referências do Figma](../../05-experiencia-do-usuario/figma/referencias-do-figma.md), [Inventário de wireframes](../../05-experiencia-do-usuario/figma/inventario-de-wireframes.md) e [Design System do SURA](../../05-experiencia-do-usuario/design-system/design-system-do-sura.md).

## Dependências

- Feature Specs do MVP aprovadas;
- acesso aos arquivos do Figma e às referências da TASK-UX-010.

## Entregáveis

Especificação de UX/UI em `rascunhos/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md`, com destino em `docs/05-experiencia-do-usuario/especificacoes/`.

Desbloqueia: [TASK-ORG-012](../frontend/task-org-012-telas-de-propriedades.md) e [TASK-ORG-013](../frontend/task-org-013-telas-de-setores-e-cargos.md).

## Critérios de aceite

- [ ] Cada tela do escopo tem fluxo, estados, validações e mensagens especificados.
- [ ] Cada tela cita o link do frame correspondente no Figma.
- [ ] Os componentes são citados pelo nome do Design System, sem valores visuais copiados.
- [ ] O conflito de edição concorrente tem comportamento especificado, conforme o ADR-017.
- [ ] A inativação de propriedade bloqueada por usuários vinculados tem mensagem especificada.
- [ ] Cada regra citada usa o identificador da Feature Spec ou da regra de negócio.

## Pendências

> **PENDENTE:** o [Inventário de wireframes](../../05-experiencia-do-usuario/figma/inventario-de-wireframes.md) tem frames de Propriedades (PROP 01 a 05), Setores (SET 01 a 04) e Cargos (CARG 01 a 04). Identificar as telas e os estados do escopo que não têm frame correspondente, como confirmações e estados de erro, e registrá-los para desenho antes da aprovação desta especificação.

> **PENDENTE:** as decisões em aberto nas Feature Specs, como campos obrigatórios e modelo do vínculo de cargos, afetam as telas e devem ser resolvidas antes da aprovação desta especificação.
