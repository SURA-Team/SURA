---
tipo: adr
status: aprovado
identificador: ADR-027
decisao: aceito
modulo:
  - usuarios
  - estrutura-organizacional
area: arquitetura
atualizado_em: 2026-12-04
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - modulo/usuarios
  - modulo/estrutura-organizacional
  - area/arquitetura
---

# ADR-027 — Consulta de endereço por CEP com ViaCEP

| Campo | Valor |
|---|---|
| Status | Aceito |
| Data | 2026-10-06; revisão de 2026-10-23 (cache, limite e ambiente local); revisão de 2026-11-17 (propriedade) |
| Decisores | Tech Lead; executor da [TASK-DOC-058](../../09-tasks/documentacao/task-doc-058-endereco-da-propriedade-e-busca-por-cep.md), quanto à permissão da consulta da propriedade (revisão de 2026-11-17) |
| Decisão no Suricato | `DOC-058`, pergunta q2, na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes) (revisão de 2026-11-17) |

## Contexto

No autocadastro do primeiro acesso, o convidado informa o CEP, e o endereço deve ser preenchido automaticamente, conforme a decisão do Tech Lead de 2026-10-06 registrada na [TASK-DOC-041](../../09-tasks/documentacao/task-doc-041-atualizar-acervo-para-cadastro-por-convite.md). A mesma decisão escolheu o ViaCEP, por ser gratuito, e pediu um ADR para a integração.

O ViaCEP é um serviço público, gratuito e sem chave de acesso. A consulta é feita por `GET https://viacep.com.br/ws/{cep}/json/` e devolve logradouro, bairro, cidade e UF. Para um CEP inexistente, ele devolve `"erro": true`. Número e complemento do imóvel não fazem parte da resposta. O serviço não oferece acordo de nível de serviço e pode bloquear clientes que façam consultas em volume.

O cadastro e a edição de propriedade também preenchem o endereço pelo CEP, conforme a seção 5.2.1 da [Especificação de UX/UI de Estrutura Organizacional](../../05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md). Pela decisão DOC-058 do Suricato, pergunta q2, do Tech Lead, de 2026-11-06, é o Serviço de Estrutura Organizacional quem consulta o ViaCEP nesse caso.

É a primeira integração do SURA com um serviço externo de terceiros na internet. A [seção 5.4 do HLD geral do SURA](../hld/hld-geral-sura.md#54-comunicação-entre-serviços) exige timeout, retentativa em leituras idempotentes e circuit breaker nas chamadas entre serviços.

## Decisão

### Consulta pelo backend

O aplicativo não chama o ViaCEP diretamente. O **Serviço de Usuários** expõe uma consulta de endereço por CEP, protegida por autenticação, e é ele quem chama o ViaCEP. Assim:

- timeout, retentativa e circuit breaker seguem a seção 5.4 do HLD geral;
- o provedor pode ser trocado sem publicar uma nova versão do aplicativo;
- o aplicativo fala só com o gateway de API, como as demais rotas.

Na propriedade, o **Serviço de Estrutura Organizacional** expõe a mesma consulta, `lookupPropertyAddressByPostalCode` (`GET /properties/address-lookup`), com as mesmas regras deste ADR, e é ele quem chama o ViaCEP (DOC-058, q2). A consulta do Serviço de Usuários continua servindo ao autocadastro e ao perfil do usuário.

### Permissão da consulta da propriedade

A consulta da propriedade exige `structures.properties.create` **ou** `structures.properties.update`: basta uma das duas, porque ela serve ao cadastro e à edição. Decisão do executor da [TASK-DOC-058](../../09-tasks/documentacao/task-doc-058-endereco-da-propriedade-e-busca-por-cep.md) de 2026-11-17. É decisão de mão única pelo [ADR-032 — Quem decide e como se aprova](ADR-032-quem-decide-e-como-se-aprova.md), porque amplia o que as duas permissões autorizam, embora nenhuma permissão nova seja criada.

- As duas permissões não aceitam escopo ("Nenhum" na [Matriz de Permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md)): quem tem uma delas consulta o CEP para qualquer propriedade. Como a consulta não lê nem grava dado de propriedade, isso não expõe dado de nenhuma.
- É a primeira operação dos contratos que aceita uma permissão ou outra (`x-sura-permissao` com "ou"). O resolvedor de permissões do `org-api` precisa aceitar a combinação, o que é parte da [TASK-ORG-051](../../09-tasks/backend/task-org-051-endereco-estruturado-e-busca-de-cep-da-propriedade.md).
- Alternativa considerada: permissão própria para a consulta. Não escolhida porque só quem cadastra ou edita propriedade precisa dela, e a permissão nova entraria no catálogo sem uso separado.

### Validação e resposta

- O CEP é aceito com 8 dígitos, com ou sem hífen. Um formato inválido é recusado com HTTP 400, sem chamar o ViaCEP, conforme o [ADR-011 — Validação HTTP 400 segura e estrita](ADR-011-validacao-http-400-segura-e-estrita.md).
- A resposta traz logradouro, bairro, cidade e UF, em camelCase, conforme o [ADR-010 — camelCase nos contratos públicos](ADR-010-camel-case-contratos-publicos.md).
- Somente o CEP é enviado ao ViaCEP. Nenhum dado pessoal do usuário sai do SURA nessa chamada.

### Falha, indisponibilidade e CEP não encontrado

Quando o ViaCEP não responde dentro do timeout, está com o circuito aberto, recusa a consulta por excesso de requisições, não pode ser alcançado por falta de internet ou não encontra o CEP, a consulta informa ao aplicativo que o endereço não foi encontrado automaticamente. O usuário então **preenche o endereço manualmente**, e nem o autocadastro nem o cadastro ou a edição de propriedade ficam bloqueados. A consulta de CEP é uma ajuda ao preenchimento, e não uma validação obrigatória.

### Cache

O Serviço de Usuários **não guarda as respostas em cache**, e a consulta não depende do Redis. O mesmo vale para o Serviço de Estrutura Organizacional, na consulta da propriedade (revisão de 2026-11-17). Decisão do Tech Lead de 2026-10-23, que substitui a de 2026-10-22 (cache de 7 dias).

### Limite de consultas

A consulta **não tem limite próprio** de consultas por usuário: vale só o limite do próprio ViaCEP. Quando o ViaCEP recusa a consulta por excesso, a resposta é a mesma do endereço não encontrado, e o usuário preenche o endereço manualmente. Decisão do Tech Lead de 2026-10-23, que substitui a de 2026-10-22 (30 consultas por minuto). Vale também para a consulta da propriedade, no Serviço de Estrutura Organizacional (revisão de 2026-11-17).

### Ambiente local

Por decisão do Tech Lead de 2026-10-22 (TASK-USER-016), o ambiente local chama o **ViaCEP real**. Os testes automatizados não saem para a internet: usam um dublê do transporte HTTP. Não existe implementação simulada do ViaCEP selecionável por configuração, o que também atende ao limite 1 do [ADR-021 — Mocks de dependências entre serviços](ADR-021-mocks-de-dependencias-entre-servicos.md).

O ViaCEP é **opcional**: sem internet ou com o ViaCEP fora do ar, a consulta responde que o endereço não foi encontrado, e o aplicativo só não preenche o endereço automaticamente, sem bloquear o cadastro. Por isso, a composição local continua funcionando sem conexão, como pede o [ADR-022 — Ambiente de desenvolvimento local](ADR-022-ambiente-de-desenvolvimento-local.md), e não existe critério de resposta fixa sem internet (decisão do Tech Lead de 2026-10-23). A consulta de CEP é a única que tenta sair para a internet no ambiente local.

## Consequências

- O contrato do Serviço de Usuários ganha a consulta de endereço por CEP, e o do Serviço de Estrutura Organizacional, a da propriedade (revisão de 2026-11-17).
- O Serviço de Usuários e o Serviço de Estrutura Organizacional passam a precisar de saída para a internet em homologação e produção. Isso precisa constar na rede dos ambientes ([TASK-INFRA-008](../../09-tasks/infraestrutura/task-infra-008-provisionar-a-rede-dos-ambientes.md)).
- Uma indisponibilidade do ViaCEP não impede o autocadastro, mas obriga o preenchimento manual.
- O ambiente local precisa de internet só para o preenchimento automático pelo CEP; sem ela, o preenchimento é manual.
- Sem cache nem limite próprio, todo o volume de consultas chega ao ViaCEP, que pode recusar ou bloquear o serviço que consulta; nesse caso, o preenchimento é manual.
- Os dois serviços repetem a mesma integração. Se o ViaCEP for trocado, a troca vale para os dois.
- Sem acordo de nível de serviço, a disponibilidade do preenchimento automático depende de um terceiro.
- O endereço gravado é o que o usuário confirmar no formulário, e não necessariamente o que o ViaCEP devolveu.

## Alternativas consideradas

- **Aplicativo consulta o ViaCEP diretamente:** é mais simples, mas foi rejeitada porque cada dispositivo chamaria o terceiro sem timeout e sem circuit breaker padronizados, e porque a troca de provedor exigiria nova versão do aplicativo.
- **BrasilAPI:** também é gratuita e agrega mais de uma fonte de CEP. Foi preterida porque a decisão de 2026-10-06 escolheu o ViaCEP. Permanece como substituta, já que a consulta pelo backend permite a troca sem afetar o aplicativo.
- **Serviço pago com acordo de nível de serviço, como o dos Correios:** rejeitado porque exige contrato, e a consulta de CEP não é crítica, já que existe o preenchimento manual.
- **Sem preenchimento automático:** rejeitada pela decisão de 2026-10-06.
- **Propriedade consulta pelo Serviço de Usuários:** é o que o aplicativo faz hoje, e continua assim até a TASK-ORG-051 entregar a consulta no Serviço de Estrutura Organizacional e o aplicativo trocar a chamada. Foi substituída pela DOC-058 (q2), para que a propriedade não dependa de outro serviço no próprio cadastro.

## Pendências

> **PENDENTE:** definir se número e complemento do endereço são obrigatórios no autocadastro. A decisão fica na FEAT-USER-013, conforme a pendência P-03 da TASK-DOC-041.

## Referências

- [TASK-DOC-041 — Atualizar o acervo para o cadastro de funcionários por convite](../../09-tasks/documentacao/task-doc-041-atualizar-acervo-para-cadastro-por-convite.md);
- [ADR-009 — Redis para limite de requisições e cache](ADR-009-redis-para-limite-de-requisicoes-e-cache.md);
- [ADR-010 — camelCase nos contratos públicos](ADR-010-camel-case-contratos-publicos.md);
- [ADR-011 — Validação HTTP 400 segura e estrita](ADR-011-validacao-http-400-segura-e-estrita.md);
- [ADR-021 — Mocks de dependências entre serviços](ADR-021-mocks-de-dependencias-entre-servicos.md);
- [ADR-022 — Ambiente de desenvolvimento local](ADR-022-ambiente-de-desenvolvimento-local.md);
- [HLD geral do SURA](../hld/hld-geral-sura.md), seção 5.4;
- [TASK-DOC-058 — Definir o endereço da propriedade e a busca por CEP](../../09-tasks/documentacao/task-doc-058-endereco-da-propriedade-e-busca-por-cep.md).
