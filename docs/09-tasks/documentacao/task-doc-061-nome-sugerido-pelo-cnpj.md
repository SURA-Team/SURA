---
tipo: task
status: aprovado
identificador: TASK-DOC-061
execucao: concluida
modulo: estrutura-organizacional
area: documentacao
atualizado_em: 2026-11-09
aprovado_por: Henrique Gravi
aprovado_em: 2026-11-10
tags:
  - tipo/task
  - status/aprovado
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

- **Manter ou remover:** manter o preenchimento automático do nome e do endereço pelo CNPJ. Registro na FEAT-ORG-001 e na especificação, seção 5.2.2.
- **Provedor e custo:** a BrasilAPI, gratuita e sem acordo de nível de serviço; por isso, a consulta não é obrigatória, e sim um auxílio assíncrono. Registro no [ADR-033 — Consulta de empresa por CNPJ com a BrasilAPI](../../../docs/02-arquitetura/adrs/ADR-033-consulta-de-empresa-por-cnpj-com-brasilapi.md), `Proposto`, e na operação `lookupCompanyByDocument` do contrato de Estrutura Organizacional.

O timeout segue a seção 5.4 do HLD geral, como no ADR-027. Nome sugerido (nome fantasia ou, sem ele, a razão social), cache, limite, ambiente local e a permissão `structures.properties.create` são propostas do ADR-033 e do contrato, para aprovação do decisor.

## Pendências

> **PENDENTE:** o que prevalece quando o endereço sugerido pelo CNPJ e o preenchido pelo CEP forem diferentes. Registro na especificação, seção 5.2.2, e na TASK-DOC-058.

> **PENDENTE:** validação jurídica, sob a LGPD, do uso do nome e do endereço vindos do provedor. Registro no ADR-033.

> **PENDENTE:** incluir `COMPANY_NOT_FOUND` no catálogo do ADR-019.

> **PENDENTE:** textos e estados da consulta nas Mensagens e nos frames PROP 02.1 e PROP 02.2. Registro na seção 11 da especificação.
