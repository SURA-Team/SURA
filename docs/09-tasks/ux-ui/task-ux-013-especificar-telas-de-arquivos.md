---
tipo: task
status: aprovado
identificador: TASK-UX-013
execucao: concluida
modulo: arquivos
area: ux-ui
atualizado_em: 2026-10-13
aprovado_por: Bianca Volpato
aprovado_em: 2026-10-13
tags:
  - tipo/task
  - status/aprovado
  - area/ux-ui
  - modulo/arquivos
  - execucao/concluida
---

# TASK-UX-013 — Especificar as telas de Arquivos do MVP

## Objetivo

Produzir a especificação de UX/UI das telas de envio, pré-visualização e busca de arquivos do MVP, para orientar a Task de frontend.

## Contexto

Categoria: UX/UI. Módulo: Arquivos.

Fazem parte do recorte do MVP a [FEAT-ARQ-001 — Envio de arquivo com detalhes](../../03-modulos/arquivos/features/feat-arq-001-envio-de-arquivo.md), a [FEAT-ARQ-002 — Pré-visualização de arquivo](../../03-modulos/arquivos/features/feat-arq-002-pre-visualizacao-de-arquivo.md) e a [FEAT-ARQ-007 — Busca de arquivos](../../03-modulos/arquivos/features/feat-arq-007-busca-de-arquivos.md).

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-ux-013-telas-de-arquivos`
- **Branch base:** `main`

## O que deve ser feito (escopo)

- Especificar o envio de arquivo com detalhes, incluindo o acompanhamento da verificação até a liberação ou a recusa;
- especificar a pré-visualização, inclusive para arquivo em verificação e sem permissão;
- especificar a busca com filtros;
- registrar, por tela, os estados aplicáveis: carregando, vazio, nenhum resultado, erro, sem permissão, em verificação, recusado e acesso expirado;
- referenciar cada frame do Figma por link e os componentes do Design System pelo nome.

## O que não deve ser feito (fora do escopo)

- Alteração, exclusão, pastas, etiquetas, histórico e permissões por pasta, cujo recorte é `posterior`;
- reproduzir propriedades visuais do Figma ou do Design System;
- decidir regras de negócio em aberto nas Feature Specs.

## Regras e referências

- Feature Specs listadas no contexto;
- [ADR-023 — Verificação de conteúdo e antimalware dos arquivos](../../02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md), quanto à situação em verificação;
- [Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../../05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md), seções 6.3, 6.4, 16 e 17 (status: em revisão);
- [TASK-UX-010 — Disponibilizar no repositório as referências do Figma e os wireframes](task-ux-010-disponibilizar-referencias-do-figma-no-repositorio.md);
- [Referências do Figma](../../05-experiencia-do-usuario/figma/referencias-do-figma.md), [Inventário de wireframes](../../05-experiencia-do-usuario/figma/inventario-de-wireframes.md) e [Design System do SURA](../../05-experiencia-do-usuario/design-system/design-system-do-sura.md).

## Dependências

- Feature Specs do MVP aprovadas;
- frames das telas de Arquivos desenhados no Figma, disponíveis na seção ARQUIVOS / Mobile do Inventário de wireframes (ARQ 01 a ARQ 03.1);

## Entregáveis

Especificação de UX/UI em `rascunhos/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-arquivos.md`, com destino em `docs/05-experiencia-do-usuario/especificacoes/`.

Desbloqueia: [TASK-ARQ-005](../frontend/task-arq-005-telas-de-arquivos.md).

## Critérios de aceite

- [x] Cada tela do escopo tem fluxo, estados, validações e mensagens especificados.
- [x] Cada tela cita o link do frame correspondente no Figma.
- [x] O arquivo em verificação tem estado próprio, distinto do arquivo liberado.
- [x] A recusa de arquivo, por tipo, tamanho ou verificação, tem mensagem especificada para cada motivo.
- [x] Os componentes são citados pelo nome do Design System, sem valores visuais copiados.

## Pendências

> **PENDENTE:** o [Inventário de wireframes](../../05-experiencia-do-usuario/figma/inventario-de-wireframes.md) tem frames de Arquivos para a lista e os estados dela, o envio em três etapas e a pré-visualização (ARQ 01 a ARQ 03.1). Identificar as telas e os estados do escopo que não têm frame próprio, como em verificação, recusado, sem permissão e acesso expirado, e registrá-los para desenho antes da aprovação desta especificação.

> **PENDENTE:** os detalhes obrigatórios do envio e os tipos aceitos além de fotos ainda não foram definidos e afetam as telas.
