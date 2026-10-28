---
tipo: task
status: aprovado
identificador: TASK-ORG-040
modulo: estrutura-organizacional
area: frontend
atualizado_em: 2026-10-28
aprovado_por: Bianca Volpato
aprovado_em: 2026-10-28
tags:
  - tipo/task
  - status/aprovado
  - area/frontend
  - modulo/estrutura-organizacional
---

# TASK-ORG-040 — Atualizar o relatório de setores conforme a revisão de telas

## Objetivo

Atualizar no aplicativo a tela do relatório de setores, com a geração e a falha, para ficar igual aos frames revisados na página REVIEW TELAS do Figma.

## Contexto

Categoria: frontend. Módulo: Estrutura Organizacional.

A [TASK-ORG-013](../../../docs/09-tasks/frontend/task-org-013-telas-de-setores-e-cargos.md) implementou as telas de setores no aplicativo. Depois disso, as telas foram revisadas no Figma, na página **REVIEW TELAS**, [seção SETORES → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-11127). Esta Task leva ao aplicativo a revisão destas telas:

- [SET 05 · Relatório de setores](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-13166)
- [SET 05.1 · Relatório — Gerando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-13228)
- [SET 05.2 · Relatório — Falha ao gerar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-13294)

## Repositório e branch

- **Repositório:** `SURA-Team/sura-app`
- **Branch de trabalho:** `feature/task-org-040-atualizar-o-relatorio-de-setores`
- **Branch base:** `dev`

## O que deve ser feito (escopo)

- Tabela com cada setor, a quantidade de hotéis e sedes e de colaboradores, e o total;
- botão **Gerar relatório** e a data da última atualização dos dados;
- estados de relatório sendo gerado e de falha ao gerar.

## O que não deve ser feito (fora do escopo)

- Mudanças no contrato ou no backend.

## Regras e referências

- Frames revisados na página REVIEW TELAS do Figma, listados no contexto;
- [Especificação de UX/UI — Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md);
- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml);
- [Regras de negócio de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md).

## Requisitos técnicos

- Reaproveitar os serviços, o mock de cliente e os componentes já criados na [TASK-ORG-013](../../../docs/09-tasks/frontend/task-org-013-telas-de-setores-e-cargos.md);
- o código interno do setor não aparece em nenhuma tela (`RN-ORG-66`);
- textos, cores, espaçamentos e componentes conforme os frames;
- barra de ação fixa no rodapé enquanto a tela rola, onde o frame a mostra.

## Dependências

Nenhuma Task bloqueante identificada.

## Critérios de aceite

- [ ] A tela segue o frame SET 05, com a tabela, o total e a data de atualização.
- [ ] **Gerar relatório** mostra o estado do frame SET 05.1 enquanto gera.
- [ ] Uma falha ao gerar aparece como no frame SET 05.2, com a opção de tentar de novo.

## Pendências

Nenhuma.
