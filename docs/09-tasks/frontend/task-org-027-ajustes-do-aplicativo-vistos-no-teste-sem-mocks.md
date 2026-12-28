---
tipo: task
status: aprovado
identificador: TASK-ORG-027
modulo: estrutura-organizacional
area: frontend
execucao: concluida
atualizado_em: 2026-10-23
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-23
tags:
  - tipo/task
  - status/aprovado
  - area/frontend
  - modulo/estrutura-organizacional
  - execucao/concluida
---

# TASK-ORG-027 — Ajustes do aplicativo de Estrutura vistos no teste sem mocks

## Objetivo

Corrigir dois comportamentos das telas de Estrutura Organizacional encontrados no teste de 2026-10-22 num Android: os botões de rodapé escondidos sob a barra de navegação do sistema e o filtro "Situação: Todas" da lista de cargos, que não traz os inativos.

## Contexto

Categoria: frontend. Módulo: Estrutura Organizacional.

**Rodapé sob a barra de navegação.** Num Galaxy S24 com a navegação de três botões, o "Concluir" do cadastro de propriedade e o "Adicionar foto" da edição ficaram sob a barra do sistema. Tocar no botão acionou o "Início" do Android e tirou o aplicativo da tela. A seção 9 da [Especificação de UX/UI — Estrutura Organizacional](../../05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md) trata de acessibilidade e responsividade.

**Filtro "Todas".** A seção 7.1 da especificação oferece "Situação" com "Todas", "Ativas" e "Inativas". Na `dev` do `sura-app`, "Todas" omite `status` em `listJobTitles` (`src/app/job-titles/index.jsx`), e o contrato diz que, com `status` omitido, "os inativos não são devolvidos". Assim, "Todas" mostra só os ativos. O contrato aceita uma situação por vez, então não há como pedir as duas numa chamada (ver Pendências).

## Repositório e branch

- **Repositório:** [`SURA-Team/sura-app`](https://github.com/SURA-Team/sura-app)
- **Branch de trabalho:** `feature/task-org-027-ajustes-do-teste-sem-mocks`
- **Branch base:** `dev`
- **Responsável:** Eduardo Kipper

## Escopo

- Fazer os rodapés de ação das telas de Estrutura Organizacional respeitarem a área segura inferior do aparelho, com a navegação por gestos e com a de três botões;
- conferir o mesmo problema nos demais rodapés de formulário que usam o mesmo componente e corrigi-los juntos;
- ajustar o filtro "Situação" da lista de cargos conforme a decisão registrada na pendência abaixo.

## Fora do escopo

- Mudança no contrato de `listJobTitles`;
- propriedades visuais, que ficam no Figma e no Design System.

## Regras e referências

- [Especificação de UX/UI — Estrutura Organizacional](../../05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), seções 5.2, 5.4, 7.1 e 9;
- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), parâmetro `status` de `listJobTitles`;
- documentação versionada do Expo SDK 57, para a área segura.

## Critérios de aceite

- [x] Num Android com navegação de três botões, o "Concluir" do cadastro de propriedade e o "Adicionar foto" da edição ficam acima da barra do sistema e respondem ao toque.
- [ ] Com a navegação por gestos, os mesmos botões continuam visíveis e acessíveis.
- [ ] Os demais rodapés de formulário que usam o mesmo componente passam no mesmo teste.
- [x] O filtro "Situação" da lista de cargos devolve o que o rótulo escolhido promete, conforme a decisão da pendência.

## Pendências

> **PENDENTE:** a navegação por gestos e os demais rodapés de formulário não foram testados no Android. Com a navegação de três botões, o teste de 2026-10-23 confirmou o "Concluir", o "Adicionar foto" e o fim das listas acima da barra do sistema. Eduardo Kipper aprovou a conclusão em 2026-10-23 com esses dois critérios em aberto. A entrega está em [sura-app#45](https://github.com/SURA-Team/sura-app/pull/45) e [sura-app#48](https://github.com/SURA-Team/sura-app/pull/48).

A decisão do filtro "Todas" foi tomada por Bianca Volpato em 2026-10-23, na seção 4.1 da [Especificação de UX/UI — Estrutura Organizacional](../../05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md) (docs-sura#193): o filtro oferece "Ativas", que é o padrão e omite `status`, e "Inativas". A mesma regra vale para as listas de propriedades e de setores.
