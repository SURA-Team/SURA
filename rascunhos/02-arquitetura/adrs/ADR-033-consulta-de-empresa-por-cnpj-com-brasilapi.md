---
tipo: adr
status: rascunho
identificador: ADR-033
decisao: proposto
modulo: estrutura-organizacional
area: arquitetura
atualizado_em: 2026-11-09
aprovado_por: Eduardo Kipper
aprovado_em: 2026-11-11
tags:
  - tipo/adr
  - status/rascunho
  - decisao/proposto
  - modulo/estrutura-organizacional
  - area/arquitetura
---

# ADR-033 — Consulta de empresa por CNPJ com a BrasilAPI

| Campo | Valor |
|---|---|
| Status | Proposto |
| Data | 2026-11-09 |
| Decisores | Eduardo Kipper |

## Contexto

O frame PROP 02.1 do cadastro de propriedade diz "Informe o CNPJ e preenchemos o nome". O [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml) não tem consulta de CNPJ, e nenhum documento aprovado define uma integração com provedor externo para isso. O ponto foi levado ao PO na [TASK-DOC-061 — Definir o nome sugerido pelo CNPJ](../../09-tasks/documentacao/task-doc-061-nome-sugerido-pelo-cnpj.md).

Por decisão de Eduardo Kipper de 2026-11-06, registrada na TASK-DOC-061:

- o cadastro de propriedade **mantém** o preenchimento automático do **nome e do endereço** pelo CNPJ;
- o provedor é a **BrasilAPI**, que é gratuita, mas não oferece acordo de nível de serviço;
- por isso, a consulta **não é obrigatória**: é um auxílio assíncrono ao preenchimento.

A consulta de endereço por CEP do [ADR-027 — Consulta de endereço por CEP com ViaCEP](ADR-027-consulta-de-endereco-por-cep-com-viacep.md) já resolveu o mesmo problema para um provedor gratuito sem acordo de nível de serviço. Este ADR segue o mesmo modelo, e os pontos que a decisão de 2026-11-06 não cobre vão como proposta, para aprovação do decisor.

## Decisão

### Consulta pelo backend

O aplicativo não chama a BrasilAPI diretamente. O **Serviço de Estrutura Organizacional** expõe a consulta de empresa por CNPJ e é ele quem chama a BrasilAPI, como no ADR-027. Assim:

- timeout, retentativa em leitura e circuit breaker seguem a [seção 5.4 do HLD geral do SURA](../hld/hld-geral-sura.md#54-comunicação-entre-serviços);
- o provedor pode ser trocado sem publicar uma nova versão do aplicativo;
- o aplicativo fala só com o API Gateway, como nas demais rotas.

### Validação e resposta

- O CNPJ é aceito com 14 dígitos, com ou sem máscara. Um formato inválido é recusado com HTTP 400, sem chamar a BrasilAPI, conforme o [ADR-011 — Validação HTTP 400 segura e estrita](ADR-011-validacao-http-400-segura-e-estrita.md). A regra do dígito verificador é a da TASK-DOC-062 e da TASK-ORG-055.
- A resposta traz o nome sugerido e as partes do endereço (CEP, UF, cidade, logradouro, número, complemento e bairro), em camelCase, conforme o [ADR-010 — camelCase nos contratos públicos](ADR-010-camel-case-contratos-publicos.md). O aplicativo compõe `addressLine` como no preenchimento pelo CEP.
- Somente o CNPJ é enviado à BrasilAPI.

### Falha, indisponibilidade e CNPJ não encontrado

Quando a BrasilAPI não responde dentro do timeout, está com o circuito aberto, recusa a consulta por excesso de requisições, não pode ser alcançada por falta de internet ou não encontra o CNPJ, a consulta responde que a empresa não foi encontrada automaticamente. O colaborador **preenche o nome e o endereço manualmente**, e o cadastro não fica bloqueado. Esse é o "auxílio, e não consulta obrigatória" da decisão de 2026-11-06.

### Proposta para os pontos não decididos

Os itens abaixo repetem as escolhas do ADR-027 e precisam da aprovação do decisor:

- **Nome sugerido:** o nome fantasia da empresa; sem nome fantasia, a razão social.
- **Cache:** sem cache das respostas.
- **Limite de consultas:** sem limite próprio; vale só o limite da BrasilAPI, e uma recusa por excesso equivale a empresa não encontrada.
- **Ambiente local:** chama a BrasilAPI real. Os testes automatizados não saem para a internet e usam um dublê do transporte HTTP, conforme o limite 1 do [ADR-021 — Mocks de dependências entre serviços](ADR-021-mocks-de-dependencias-entre-servicos.md). Sem internet, a consulta responde que a empresa não foi encontrada, e a composição local continua funcionando sem conexão, como pede o [ADR-022 — Ambiente de desenvolvimento local](ADR-022-ambiente-de-desenvolvimento-local.md).

### Dados pessoais (LGPD)

- O CNPJ é dado de pessoa jurídica e é público no cadastro da Receita Federal. Só ele sai do SURA nessa chamada.
- A resposta do provedor pode trazer dados de pessoas físicas, como o quadro de sócios. O Serviço de Estrutura Organizacional usa só o nome e o endereço da empresa: descarta o restante, não grava a resposta e não a escreve em log.
- Em empresa individual, a razão social pode conter o nome de uma pessoa. O nome sugerido só é gravado se o colaborador o confirmar no cadastro.

> **PENDENTE:** validação jurídica, sob a LGPD, do uso do nome e do endereço vindos do provedor no cadastro de propriedade.

## Consequências

- O contrato de Estrutura Organizacional ganha a consulta de empresa por CNPJ.
- O Serviço de Estrutura Organizacional passa a precisar de saída para a internet em homologação e produção. Isso precisa constar na rede dos ambientes ([TASK-INFRA-008](../../09-tasks/infraestrutura/task-infra-008-provisionar-a-rede-dos-ambientes.md)).
- Uma indisponibilidade da BrasilAPI não impede o cadastro, mas obriga o preenchimento manual.
- Sem acordo de nível de serviço, a disponibilidade do preenchimento automático depende de um terceiro.
- O nome e o endereço gravados são os que o colaborador confirmar no formulário, e não necessariamente os que a BrasilAPI devolveu.
- O código de erro da empresa não encontrada precisa entrar no catálogo do [ADR-019 — Respostas e erros de autorização](ADR-019-respostas-autorizacao.md).

## Alternativas consideradas

- **Remover o preenchimento pelo CNPJ:** rejeitada pela decisão de 2026-11-06, que manteve a função.
- **Provedor pago com acordo de nível de serviço:** rejeitado pela decisão de 2026-11-06, que escolheu a BrasilAPI, gratuita. A consulta não é crítica, porque existe o preenchimento manual.
- **Aplicativo consulta a BrasilAPI diretamente:** rejeitada pelo mesmo motivo do ADR-027: cada dispositivo chamaria o terceiro sem timeout e sem circuit breaker padronizados, e a troca de provedor exigiria nova versão do aplicativo.
- **Consulta obrigatória antes de salvar:** rejeitada pela decisão de 2026-11-06, porque o provedor não tem acordo de nível de serviço.

## Pendências

> **PENDENTE:** definir o que prevalece quando o endereço vindo do CNPJ e o endereço vindo do CEP ([ADR-027](ADR-027-consulta-de-endereco-por-cep-com-viacep.md) e seção 5.2.1 da Especificação de UX/UI de Estrutura Organizacional) forem diferentes. Registro na Especificação de UX/UI de Estrutura Organizacional e na [TASK-DOC-058](../../09-tasks/documentacao/task-doc-058-endereco-da-propriedade-e-busca-por-cep.md).

## Referências

- [TASK-DOC-061 — Definir o nome sugerido pelo CNPJ](../../09-tasks/documentacao/task-doc-061-nome-sugerido-pelo-cnpj.md);
- [TASK-ORG-054 — Implementar a consulta de CNPJ](../../09-tasks/backend/task-org-054-consulta-de-cnpj.md);
- [ADR-027 — Consulta de endereço por CEP com ViaCEP](ADR-027-consulta-de-endereco-por-cep-com-viacep.md);
- [ADR-010 — camelCase nos contratos públicos](ADR-010-camel-case-contratos-publicos.md);
- [ADR-011 — Validação HTTP 400 segura e estrita](ADR-011-validacao-http-400-segura-e-estrita.md);
- [ADR-021 — Mocks de dependências entre serviços](ADR-021-mocks-de-dependencias-entre-servicos.md);
- [ADR-022 — Ambiente de desenvolvimento local](ADR-022-ambiente-de-desenvolvimento-local.md);
- [HLD geral do SURA](../hld/hld-geral-sura.md), seção 5.4.
