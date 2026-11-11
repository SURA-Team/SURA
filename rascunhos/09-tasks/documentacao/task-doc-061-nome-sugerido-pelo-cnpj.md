---
tipo: task
status: rascunho
identificador: TASK-DOC-061
execucao: concluida
modulo: estrutura-organizacional
area: documentacao
atualizado_em: 2026-11-11
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
  - execucao/concluida
  - area/documentacao
  - modulo/estrutura-organizacional
---

# TASK-DOC-061 — Definir o nome sugerido pelo CNPJ

## Objetivo

Levar ao PO a decisão de manter ou remover o preenchimento do nome da propriedade a partir do CNPJ e, se mantido, propor o ADR da consulta externa e registrar a operação no contrato de Estrutura Organizacional.

## Contexto

Categoria: documentação. Módulo: Estrutura Organizacional. Origem: levantamento de impactos da revisão de telas de 2026-10-28.

O frame PROP 02.1 da REVIEW TELAS diz "Informe o CNPJ e preenchemos o nome". Não há operação no [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) nem integração externa definida, e a [TASK-ORG-030](../../../docs/09-tasks/frontend/task-org-030-atualizar-o-cadastro-de-propriedade.md) registra o ponto como `PENDENTE`.

Uma consulta a provedor externo envolve escolha de provedor, custo, comportamento em falha e tratamento de dados, e por isso pede ADR, no modelo do [ADR-027 — Consulta de endereço por CEP com ViaCEP](../../../docs/02-arquitetura/adrs/ADR-027-consulta-de-endereco-por-cep-com-viacep.md).

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-061-nome-sugerido-pelo-cnpj`
- **Branch base:** `main`
- **Responsável:** Henrique Gravi

## Escopo

- Levar ao PO a decisão de manter ou remover a funcionalidade e registrá-la, com quem decidiu e a data, na [FEAT-ORG-001 — Cadastro e manutenção de propriedades](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md) e na [Especificação de UX/UI — Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md);
- se mantida, propor um ADR com status `Proposto`, com o próximo número livre — o ADR-031 está reservado para a TASK-DOC-074 —, com provedor, custo, timeout, comportamento sem resposta e avaliação de LGPD, e as alternativas consideradas;
- se mantida, descrever a operação de consulta no contrato, com o comportamento em falha que não bloqueie o cadastro manual;
- propor as novas versões dos documentos `aprovado` em `rascunhos/`, no caminho espelhado.

## Fora do escopo

- Escolher o provedor ou aceitar o ADR; o ADR nasce `Proposto`;
- a implementação, na TASK-ORG-054.

## Regras e referências

- [ADR-027 — Consulta de endereço por CEP com ViaCEP](../../../docs/02-arquitetura/adrs/ADR-027-consulta-de-endereco-por-cep-com-viacep.md), como modelo de integração externa;
- [ADR-021 — Mocks de dependências entre serviços](../../../docs/02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md), para o comportamento no ambiente local;
- [FEAT-ORG-001 — Cadastro e manutenção de propriedades](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md).

## Dependências

- Decisão do PO;
- destrava a TASK-ORG-054 (consulta de CNPJ no backend);
- afeta a Task visual [TASK-ORG-030](../../../docs/09-tasks/frontend/task-org-030-atualizar-o-cadastro-de-propriedade.md), cuja revisão fica na TASK-DOC-079.

## Critérios de aceite

- [x] A decisão de manter ou remover o preenchimento do nome pelo CNPJ está registrada na FEAT-ORG-001 e na especificação, com quem decidiu e a data.
- [x] Se mantida: existe um ADR `Proposto` com provedor, timeout, comportamento sem resposta, avaliação de LGPD e alternativas.
- [x] Se mantida: o contrato descreve a operação de consulta, as respostas de erro e o comportamento quando o provedor não responde.
- [x] Se removida: a especificação registra que o texto do frame PROP 02.1 não será implementado. Não se aplica: a funcionalidade foi mantida.

## Decisões registradas

Por Eduardo Kipper em 2026-11-06:

- **Manter ou remover:** manter o preenchimento automático do nome e do endereço pelo CNPJ. Registro na FEAT-ORG-001 e na especificação, seção 5.2.2. O endereço saiu da sugestão pela decisão de 2026-11-11, abaixo.
- **Provedor e custo:** a BrasilAPI, gratuita e sem acordo de nível de serviço; por isso, a consulta não é obrigatória, e sim um auxílio assíncrono. Registro no [ADR-033 — Consulta de empresa por CNPJ com a BrasilAPI](../../../docs/02-arquitetura/adrs/ADR-033-consulta-de-empresa-por-cnpj-com-brasilapi.md), `Proposto`, e na operação `lookupCompanyByDocument` do contrato de Estrutura Organizacional.

O timeout segue a seção 5.4 do HLD geral, como no ADR-027.

Por Eduardo Kipper em 2026-11-11, na revisão do [SURA-Team/docs-sura#244](https://github.com/SURA-Team/docs-sura/pull/244):

- **Endereço:** o CEP decide o endereço, porque os campos que ele preenche já ficam bloqueados. A consulta por CNPJ não sugere endereço, e a resposta de `lookupCompanyByDocument` traz só o CNPJ e o nome sugerido. Com isso, deixa de existir a divergência entre o endereço do CNPJ e o do CEP. Registro no ADR-033, na FEAT-ORG-001, na especificação, seção 5.2.2, e no contrato.
- **Sobrescrita:** a sugestão preenche o nome somente quando o campo está vazio e nunca sobrescreve o que o colaborador digitou. Registro no ADR-033, na FEAT-ORG-001 e na especificação, seção 5.2.2.
- **Propostas do ADR-033:** de acordo com o nome sugerido (nome fantasia ou, sem ele, a razão social), sem cache e sem limite próprio, BrasilAPI real no ambiente local com dublê nos testes, a permissão `structures.properties.create` e a rota no formato da consulta por CEP.
- **LGPD:** a validação jurídica sai do ADR-033 e passa a ser acompanhada nesta Task.

## Pendências

> **PENDENTE:** validação jurídica, sob a LGPD, do uso do nome vindo do provedor no cadastro de propriedade. Acompanhada nesta Task, fora do ADR-033, por decisão de Eduardo Kipper de 2026-11-11.

> **PENDENTE:** incluir `COMPANY_NOT_FOUND` no catálogo do ADR-019.

> **PENDENTE:** textos e estados da consulta nas Mensagens e nos frames PROP 02.1 e PROP 02.2. Registro na seção 11 da especificação.
