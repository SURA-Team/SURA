---
tipo: task
status: rascunho
identificador: TASK-UX-018
modulo: estrutura-organizacional
area: ux-ui
atualizado_em: 2026-10-23
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
  - area/ux-ui
  - modulo/estrutura-organizacional
---

# TASK-UX-018 — Especificar a reativação e o preenchimento do endereço pelo CEP em Estrutura Organizacional

## Objetivo

Acrescentar à [Especificação de UX/UI — Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md) e às [Mensagens de Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-estrutura-organizacional.md) dois comportamentos que faltaram no teste manual de 2026-10-22: reativar cargo, setor e propriedade inativos, e preencher o endereço da propriedade a partir do CEP.

## Contexto

Categoria: UX/UI. Módulo: Estrutura Organizacional.

**Reativação.** A especificação tem as seções de inativação (5.5, 6.5 e 7.5) e nenhuma de reativação. As regras preveem a reativação de propriedade (`RN-ORG-10`), setor (`RN-ORG-70`) e cargo (`RN-ORG-83`), sem restaurar vínculos (`RN-ORG-27`, `RN-ORG-71` e `RN-ORG-87`), nas [Regras de negócio de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão). O cargo já tem `activateJobTitle` no contrato; setor e propriedade entram pela [TASK-DOC-047](../documentacao/task-doc-047-registrar-reativacao-de-setor-e-propriedade-no-contrato.md).

**CEP.** A seção 5.2 lista "CEP; Estado; Cidade; Endereço completo" na etapa de endereço do cadastro de propriedade, sem consulta do CEP. O [ADR-027 — Consulta de endereço por CEP com ViaCEP](../../../docs/02-arquitetura/adrs/ADR-027-consulta-de-endereco-por-cep-com-viacep.md) e a operação `lookupAddressByPostalCode` do contrato de Usuários foram desenhados para o autocadastro, e a [Especificação de UX/UI — Usuários](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md) já descreve esse comportamento lá. A equipe esperava o mesmo no cadastro de propriedade.

## Repositório e branch

- **Repositório:** [`SURA-Team/docs-sura`](https://github.com/SURA-Team/docs-sura)
- **Branch de trabalho:** `ux/task-ux-018-reativacao-e-cep-em-estrutura`
- **Branch base:** `main`
- **Responsável:** PENDENTE

## Escopo

- Seções de reativação de propriedade, setor e cargo: onde a ação aparece (detalhe do item inativo), confirmação, sucesso, bloqueios e erros do contrato, permissão e o aviso de que vínculos não são restaurados;
- na etapa de endereço do cadastro e da edição de propriedade, o preenchimento pelo CEP: quando a consulta é disparada, quais campos são preenchidos e travados, o preenchimento manual quando o endereço não é encontrado, e como `street` e `district` da consulta compõem o "Endereço completo" (`addressLine`);
- os textos novos nas Mensagens de Estrutura Organizacional, concordando a situação com o gênero, como o documento já define;
- os frames que faltam desenhar, na seção 11 da especificação.

## Fora do escopo

- Propriedades visuais, que ficam no Figma e no Design System;
- o contrato, na TASK-DOC-047, e a consulta do CEP no backend, na [TASK-USER-016](../backend/task-user-016-consultar-endereco-por-cep.md);
- a implementação no aplicativo.

## Dependências e entregáveis

- Depende da TASK-DOC-047 para os códigos de erro e a permissão da reativação de setor e propriedade;
- entrega a especificação e as mensagens atualizadas, com a seção 12 (critérios de validação) acrescida dos casos novos.

## Regras e referências

- [Especificação de UX/UI — Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), seções 5.2, 5.4, 5.5, 6.5, 7.5, 8, 11 e 12;
- [Mensagens de Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-estrutura-organizacional.md);
- [Especificação de UX/UI — Usuários](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md), consulta do CEP no autocadastro, como referência de comportamento;
- [ADR-027 — Consulta de endereço por CEP com ViaCEP](../../../docs/02-arquitetura/adrs/ADR-027-consulta-de-endereco-por-cep-com-viacep.md);
- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), `activateJobTitle`, e [Contrato OpenAPI — Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml), `lookupAddressByPostalCode`.

## Critérios de aceite

- [ ] A especificação tem uma seção de reativação para propriedade, setor e cargo, com ação, confirmação, sucesso, erros do contrato e permissão.
- [ ] Cada reativação informa que os vínculos anteriores não são restaurados, com a regra citada por identificador.
- [ ] A seção 5.2 descreve a consulta do CEP, os campos preenchidos, o preenchimento manual quando o endereço não é encontrado e a composição de `addressLine`.
- [ ] As Mensagens de Estrutura Organizacional trazem os textos de confirmação, sucesso e erro da reativação e o texto do CEP não encontrado.
- [ ] A seção 11 lista os frames da reativação e do CEP que ainda não existem no Figma.

## Pendências

> **PENDENTE:** confirmar que o preenchimento pelo CEP entra no cadastro de propriedade. O ADR-027 trata do autocadastro; usar a mesma consulta para a propriedade é uma decisão de Produto e de UX.

> **PENDENTE:** o contrato de Estrutura guarda o endereço em um só campo (`addressLine`), sem bairro, e a consulta devolve `street` e `district` separados. Definir a composição.
