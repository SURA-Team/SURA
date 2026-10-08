---
tipo: adr
status: aprovado
identificador: ADR-027
decisao: proposto
modulo: usuarios
area: arquitetura
atualizado_em: 2026-10-06
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-06
tags:
  - tipo/adr
  - status/aprovado
  - decisao/proposto
  - modulo/usuarios
  - area/arquitetura
---

# ADR-027 — Consulta de endereço por CEP com ViaCEP

| Campo | Valor |
|---|---|
| Status | Proposto |
| Data | 2026-10-06 |
| Decisores | Eduardo Kipper |

## Contexto

No autocadastro do primeiro acesso, o convidado informa o CEP, e o endereço deve ser preenchido automaticamente, conforme a decisão de Eduardo Kipper de 2026-10-06 registrada na [TASK-DOC-041](../../09-tasks/documentacao/task-doc-041-atualizar-acervo-para-cadastro-por-convite.md). A mesma decisão escolheu o ViaCEP, por ser gratuito, e pediu um ADR para a integração.

O ViaCEP é um serviço público, gratuito e sem chave de acesso. A consulta é feita por `GET https://viacep.com.br/ws/{cep}/json/` e devolve logradouro, bairro, cidade e UF. Para um CEP inexistente, ele devolve `"erro": true`. Número e complemento do imóvel não fazem parte da resposta. O serviço não oferece acordo de nível de serviço e pode bloquear clientes que façam consultas em volume.

É a primeira integração do SURA com um serviço externo de terceiros na internet. A [seção 5.4 do HLD geral do SURA](../hld/hld-geral-sura.md#54-comunicação-entre-serviços) exige timeout, retentativa em leituras idempotentes e circuit breaker nas chamadas entre serviços.

## Decisão

### Consulta pelo backend

O aplicativo não chama o ViaCEP diretamente. O **Serviço de Usuários** expõe uma consulta de endereço por CEP, protegida por autenticação, e é ele quem chama o ViaCEP. Assim:

- timeout, retentativa e circuit breaker seguem a seção 5.4 do HLD geral;
- o provedor pode ser trocado sem publicar uma nova versão do aplicativo;
- o aplicativo fala só com o API Gateway, como as demais rotas.

### Validação e resposta

- O CEP é aceito com 8 dígitos, com ou sem hífen. Um formato inválido é recusado com HTTP 400, sem chamar o ViaCEP, conforme o [ADR-011 — Validação HTTP 400 segura e estrita](ADR-011-validacao-http-400-segura-e-estrita.md).
- A resposta traz logradouro, bairro, cidade e UF, em camelCase, conforme o [ADR-010 — camelCase nos contratos públicos](ADR-010-camel-case-contratos-publicos.md).
- Somente o CEP é enviado ao ViaCEP. Nenhum dado pessoal do usuário sai do SURA nessa chamada.

### Falha, indisponibilidade e CEP não encontrado

Quando o ViaCEP não responde dentro do timeout, está com o circuito aberto ou não encontra o CEP, a consulta informa ao aplicativo que o endereço não foi encontrado automaticamente. O usuário então **preenche o endereço manualmente**, e o autocadastro não fica bloqueado. A consulta de CEP é uma ajuda ao preenchimento, e não uma validação obrigatória.

### Cache

O endereço de um CEP é dado público e muda raramente. Por isso, o Serviço de Usuários pode guardar as respostas em cache no Redis do [ADR-009 — Redis para limite de requisições e cache](ADR-009-redis-para-limite-de-requisicoes-e-cache.md), para reduzir o volume de consultas ao ViaCEP e o risco de bloqueio.

### Ambiente local

No ambiente local, o ViaCEP é substituído por um mock com respostas fixas, conforme o [ADR-021 — Mocks de dependências entre serviços](ADR-021-mocks-de-dependencias-entre-servicos.md) e o [ADR-022 — Ambiente de desenvolvimento local](ADR-022-ambiente-de-desenvolvimento-local.md), que exigem um ambiente sem conexão externa.

## Consequências

- O contrato do Serviço de Usuários ganha a consulta de endereço por CEP.
- O Serviço de Usuários passa a precisar de saída para a internet em homologação e produção. Isso precisa constar na rede dos ambientes ([TASK-INFRA-008](../../09-tasks/infraestrutura/task-infra-008-provisionar-a-rede-dos-ambientes.md)).
- Uma indisponibilidade do ViaCEP não impede o autocadastro, mas obriga o preenchimento manual.
- Sem acordo de nível de serviço, a disponibilidade do preenchimento automático depende de um terceiro.
- O endereço gravado é o que o usuário confirmar no formulário, e não necessariamente o que o ViaCEP devolveu.

## Alternativas consideradas

- **Aplicativo consulta o ViaCEP diretamente:** é mais simples, mas foi rejeitada porque cada dispositivo chamaria o terceiro sem timeout e sem circuit breaker padronizados, e porque a troca de provedor exigiria nova versão do aplicativo.
- **BrasilAPI:** também é gratuita e agrega mais de uma fonte de CEP. Foi preterida porque a decisão de 2026-10-06 escolheu o ViaCEP. Permanece como substituta, já que a consulta pelo backend permite a troca sem afetar o aplicativo.
- **Serviço pago com acordo de nível de serviço, como o dos Correios:** rejeitado porque exige contrato, e a consulta de CEP não é crítica, já que existe o preenchimento manual.
- **Sem preenchimento automático:** rejeitada pela decisão de 2026-10-06.

## Pendências

> **PENDENTE:** aprovar a decisão proposta acima.

> **PENDENTE:** definir a validade do cache das respostas de CEP e se a consulta tem limite de requisições por usuário, conforme o ADR-009.

> **PENDENTE:** definir se número e complemento do endereço são obrigatórios no autocadastro. A decisão fica na FEAT-USER-013, conforme a pendência P-03 da TASK-DOC-041.

## Referências

- [TASK-DOC-041 — Atualizar o acervo para o cadastro de funcionários por convite](../../09-tasks/documentacao/task-doc-041-atualizar-acervo-para-cadastro-por-convite.md);
- [ADR-009 — Redis para limite de requisições e cache](ADR-009-redis-para-limite-de-requisicoes-e-cache.md);
- [ADR-010 — camelCase nos contratos públicos](ADR-010-camel-case-contratos-publicos.md);
- [ADR-011 — Validação HTTP 400 segura e estrita](ADR-011-validacao-http-400-segura-e-estrita.md);
- [ADR-021 — Mocks de dependências entre serviços](ADR-021-mocks-de-dependencias-entre-servicos.md);
- [ADR-022 — Ambiente de desenvolvimento local](ADR-022-ambiente-de-desenvolvimento-local.md);
- [HLD geral do SURA](../hld/hld-geral-sura.md), seção 5.4.
