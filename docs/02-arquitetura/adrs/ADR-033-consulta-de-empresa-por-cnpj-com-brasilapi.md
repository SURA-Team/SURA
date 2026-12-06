---
tipo: adr
status: aprovado
identificador: ADR-033
decisao: aceito
modulo: estrutura-organizacional
area: arquitetura
atualizado_em: 2026-12-04
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - modulo/estrutura-organizacional
  - area/arquitetura
---

# ADR-033 — Consulta de empresa por CNPJ com a BrasilAPI

| Campo | Valor |
|---|---|
| Status | Aceito |
| Data | 2026-11-09 |
| Decisores | Eduardo Kipper |

## Contexto

O frame PROP 02.1 do cadastro de propriedade diz "Informe o CNPJ e preenchemos o nome". O [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml) não tem consulta de CNPJ, e nenhum documento aprovado define uma integração com provedor externo para isso. O ponto foi levado ao PO na [TASK-DOC-061 — Definir o nome sugerido pelo CNPJ](../../09-tasks/documentacao/task-doc-061-nome-sugerido-pelo-cnpj.md).

Por decisão de Eduardo Kipper de 2026-11-06, registrada na decisão DOC-061 da aba Decisões do Suricato:

- o cadastro de propriedade **mantém** o preenchimento automático pelo CNPJ;
- o provedor é a **BrasilAPI**, que é gratuita, mas não oferece acordo de nível de serviço;
- por isso, a consulta **não é obrigatória**: é um auxílio assíncrono ao preenchimento.

Por decisão de Eduardo Kipper de 2026-11-11, na revisão do [SURA-Team/docs-sura#244](https://github.com/SURA-Team/docs-sura/pull/244):

- o **CEP decide o endereço**, porque os campos que ele preenche já ficam bloqueados ([ADR-027 — Consulta de endereço por CEP com ViaCEP](ADR-027-consulta-de-endereco-por-cep-com-viacep.md));
- a consulta por CNPJ **sugere só o nome**: o nome fantasia ou, sem ele, a razão social;
- a sugestão preenche o nome **somente quando o campo está vazio** e nunca sobrescreve o que o colaborador digitou.

O ADR-027 já resolveu o mesmo problema para um provedor gratuito sem acordo de nível de serviço. Este ADR segue o mesmo modelo.

## Decisão

### Consulta pelo backend

O aplicativo não chama a BrasilAPI diretamente. O **Serviço de Estrutura Organizacional** expõe a consulta de empresa por CNPJ e é ele quem chama a BrasilAPI, como no ADR-027. Assim:

- timeout, retentativa em leitura e circuit breaker seguem a [seção 5.4 do HLD geral do SURA](../hld/hld-geral-sura.md#54-comunicação-entre-serviços);
- o provedor pode ser trocado sem publicar uma nova versão do aplicativo;
- o aplicativo fala só com o gateway de API, como nas demais rotas.

A rota segue o formato da consulta por CEP, e a consulta exige a permissão `structures.properties.create`, porque só serve ao cadastro de propriedade.

### Validação e resposta

- O CNPJ é aceito com 14 caracteres, só com números ou no formato com letras da Receita Federal (decisão DOC-062, q2), com ou sem máscara. Um formato inválido é recusado com HTTP 400, sem chamar a BrasilAPI, conforme o [ADR-011 — Validação HTTP 400 segura e estrita](ADR-011-validacao-http-400-segura-e-estrita.md). O formato e a regra do dígito verificador são os da [SPEC-021 — Validação de CNPJ, CEP e telefone](../../../specs/021-validacao-de-cnpj-cep-e-telefone/spec.md), que substituiu a TASK-DOC-062 e a TASK-ORG-055.
- A resposta traz só o CNPJ consultado e o nome sugerido, em camelCase, conforme o [ADR-010 — camelCase nos contratos públicos](ADR-010-camel-case-contratos-publicos.md). O endereço não faz parte da resposta.
- O nome sugerido é o nome fantasia da empresa; sem nome fantasia, a razão social.
- Somente o CNPJ é enviado à BrasilAPI.

### Preenchimento no cadastro

- A sugestão preenche o nome da propriedade somente quando o campo está vazio. O que o colaborador já digitou nunca é substituído, mesmo que a resposta chegue depois.
- O endereço é preenchido só pelo CEP, como no ADR-027.

### Falha, indisponibilidade e CNPJ não encontrado

Quando a BrasilAPI não responde dentro do timeout, está com o circuito aberto, recusa a consulta por excesso de requisições, não pode ser alcançada por falta de internet ou não encontra o CNPJ, a consulta responde que a empresa não foi encontrada automaticamente. O colaborador **preenche o nome manualmente**, e o cadastro não fica bloqueado. Esse é o "auxílio, e não consulta obrigatória" da decisão de 2026-11-06.

### Cache, limite e ambiente local

Como no ADR-027, com o de acordo de Eduardo Kipper de 2026-11-11:

- **Cache:** sem cache das respostas.
- **Limite de consultas:** sem limite próprio; vale só o limite da BrasilAPI, e uma recusa por excesso equivale a empresa não encontrada.
- **Ambiente local:** chama a BrasilAPI real. Os testes automatizados não saem para a internet e usam um dublê do transporte HTTP, conforme o limite 1 do [ADR-021 — Mocks de dependências entre serviços](ADR-021-mocks-de-dependencias-entre-servicos.md). Sem internet, a consulta responde que a empresa não foi encontrada, e a composição local continua funcionando sem conexão, como pede o [ADR-022 — Ambiente de desenvolvimento local](ADR-022-ambiente-de-desenvolvimento-local.md).

### Dados pessoais (LGPD)

- O CNPJ é dado de pessoa jurídica e é público no cadastro da Receita Federal. Só ele sai do SURA nessa chamada.
- A resposta do provedor pode trazer dados de pessoas físicas, como o quadro de sócios. O Serviço de Estrutura Organizacional usa só o nome fantasia e a razão social: descarta o restante, não grava a resposta e não a escreve em log.
- Em empresa individual, a razão social pode conter o nome de uma pessoa. O nome sugerido só é gravado se o colaborador o confirmar no cadastro.

## Consequências

- O contrato de Estrutura Organizacional ganha a consulta de empresa por CNPJ.
- O Serviço de Estrutura Organizacional passa a precisar de saída para a internet em homologação e produção. Isso precisa constar na rede dos ambientes ([TASK-INFRA-008](../../09-tasks/infraestrutura/task-infra-008-provisionar-a-rede-dos-ambientes.md)).
- Uma indisponibilidade da BrasilAPI não impede o cadastro, mas obriga o preenchimento manual do nome.
- Sem acordo de nível de serviço, a disponibilidade do preenchimento automático depende de um terceiro.
- O nome gravado é o que o colaborador confirmar no formulário, e não necessariamente o que a BrasilAPI devolveu.
- Como o endereço vem só do CEP, não existe conflito entre duas fontes de endereço.
- O código de erro da empresa não encontrada precisa entrar no catálogo do [ADR-019 — Respostas e erros de autorização](ADR-019-respostas-autorizacao.md).

## Alternativas consideradas

- **Remover o preenchimento pelo CNPJ:** rejeitada pela decisão de 2026-11-06, que manteve a função.
- **Provedor pago com acordo de nível de serviço:** rejeitado pela decisão de 2026-11-06, que escolheu a BrasilAPI, gratuita. A consulta não é crítica, porque existe o preenchimento manual.
- **Aplicativo consulta a BrasilAPI diretamente:** rejeitada pelo mesmo motivo do ADR-027: cada dispositivo chamaria o terceiro sem timeout e sem circuit breaker padronizados, e a troca de provedor exigiria nova versão do aplicativo.
- **Consulta obrigatória antes de salvar:** rejeitada pela decisão de 2026-11-06, porque o provedor não tem acordo de nível de serviço.
- **Sugerir também o endereço pelo CNPJ:** rejeitada pela decisão de 2026-11-11. Os campos preenchidos pelo CEP ficam bloqueados, e duas fontes de endereço exigiriam uma regra para decidir qual prevalece.
- **Substituir o nome que o colaborador já digitou:** rejeitada pela decisão de 2026-11-11, porque a resposta pode chegar depois da digitação e apagaria o que o colaborador escreveu.

## Referências

- [TASK-DOC-061 — Definir o nome sugerido pelo CNPJ](../../09-tasks/documentacao/task-doc-061-nome-sugerido-pelo-cnpj.md);
- [TASK-ORG-054 — Implementar a consulta de CNPJ](../../09-tasks/backend/task-org-054-consulta-de-cnpj.md);
- [ADR-027 — Consulta de endereço por CEP com ViaCEP](ADR-027-consulta-de-endereco-por-cep-com-viacep.md);
- [ADR-010 — camelCase nos contratos públicos](ADR-010-camel-case-contratos-publicos.md);
- [ADR-011 — Validação HTTP 400 segura e estrita](ADR-011-validacao-http-400-segura-e-estrita.md);
- [ADR-021 — Mocks de dependências entre serviços](ADR-021-mocks-de-dependencias-entre-servicos.md);
- [ADR-022 — Ambiente de desenvolvimento local](ADR-022-ambiente-de-desenvolvimento-local.md);
- [HLD geral do SURA](../hld/hld-geral-sura.md), seção 5.4.
