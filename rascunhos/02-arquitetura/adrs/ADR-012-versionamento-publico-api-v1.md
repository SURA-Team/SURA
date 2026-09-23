---
tipo: adr
status: rascunho
identificador: ADR-012
decisao: proposto
area: arquitetura
atualizado_em: 2026-09-23
aprovado_por:
aprovado_em:
tags:
  - tipo/adr
  - status/rascunho
  - decisao/proposto
  - area/arquitetura
---

# ADR-012 — Versionamento em /api/v1

| Campo | Valor |
|---|---|
| Status | Proposto |
| Data | 2026-09-23 |
| Decisores | Eduardo Kipper |

## Contexto

As rotas atuais do `auth-api` são expostas sem versão. O SURA terá múltiplos clientes — aplicativo React Native e o futuro desktop — e seis serviços conversando entre si, o que torna necessário evoluir contratos sem substituir todas as integrações ao mesmo tempo.

A [seção 5.4 do HLD geral do SURA](../../../docs/02-arquitetura/hld/hld-geral-sura.md#54-comunicação-entre-serviços) previa versionamento interno iniciando por `/v1`, diferente do prefixo público, sem definir a relação entre os dois.

## Decisão

### Prefixo único

**`/api/v1` é o prefixo de versão em todo o SURA**, público e interno.

| Superfície | Caminho |
|---|---|
| Rotas públicas, pelo API Gateway | `/api/v1/auth/login` |
| APIs REST internas entre serviços | `/api/v1/...` |
| API WebSocket do Chat | `/api/v1/...` |

Uma convenção só, aplicada da mesma forma em qualquer chamada, sem reescrita de caminho pelo gateway e sem traduzir prefixo entre o que é externo e o que é interno.

O WebSocket segue a mesma regra: a versão fica no caminho da conexão, visível em log, em trace e em reprodução manual, e evolui junto com as rotas REST.

### Migração e descontinuação

**Corte único, sem período de compatibilidade.** As rotas atuais sem prefixo deixam de existir, e não são mantidas como alias. A migração é feita junto com a de `camelCase` do [ADR-010](ADR-010-camel-case-contratos-publicos.md), em uma única alteração coordenada de backend e cliente.

Uma versão `/api/v2` só passará a existir quando houver mudança incompatível que a justifique. Quando isso ocorrer, a política de descontinuação de `/api/v1` — prazo e forma de aviso — será decidida naquele momento, com consumidores reais conhecidos. Não há versão a descontinuar hoje.

## Consequências

- A [seção 5.4 do HLD geral do SURA](../../../docs/02-arquitetura/hld/hld-geral-sura.md#54-comunicação-entre-serviços) passa a estar incorreta ao prever `/v1` interno, e precisa ser reescrita;
- o prefixo único **acopla a versão pública à interna**: subir para `/api/v2` em qualquer superfície passa a ser uma decisão do sistema inteiro, e não de um serviço. É o custo aceito em troca de ter uma convenção só;
- o endereço deixa de indicar, por si, se a chamada veio de fora ou de outro serviço. Essa distinção passa a depender da rede e da autenticação, não do caminho;
- o `auth-api` e o aplicativo precisam ser implantados de forma coordenada, já que não há convivência entre rotas antigas e novas;
- a regra de implantação do [ADR-011](ADR-011-validacao-http-400-segura-e-estrita.md) — backend antes do cliente, campo novo sempre opcional — é o que permite evoluir dentro de `/api/v1` sem criar `/api/v2` a cada acréscimo;
- o contrato WebSocket do Chat, ainda não elaborado, já nasce com o prefixo definido.

## Alternativas consideradas

Sobre o prefixo:

- **Interno `/v1` e público `/api/v1`, independentes:** é o que o HLD geral previa, e foi preterida por exigir que cada desenvolvedor saiba qual prefixo usar conforme a origem da chamada, e por obrigar o gateway a reescrever caminho;
- **APIs internas sem versão:** rejeitada por deixar as integrações entre serviços sem rede de segurança para mudança incompatível;
- **Versão em cabeçalho HTTP no caminho interno:** rejeitada por tornar a versão invisível em log, em trace e na reprodução manual de uma chamada.

Sobre o WebSocket:

- **Versão negociada no handshake:** rejeitada pelo mesmo motivo do cabeçalho — versão pouco visível;
- **Versão por evento do protocolo:** rejeitada por permitir várias versões convivendo na mesma conexão;
- **Deixar o WebSocket sem versão até o contrato do Chat existir:** rejeitada por adiar uma decisão que já pode ser tomada.

Sobre a migração:

- **Sem versão no caminho:** rejeitada pela dificuldade de introduzir mudança incompatível depois;
- **Versão por serviço:** rejeitada por permitir versões públicas fragmentadas;
- **Compatibilidade por prazo ou alias permanente:** rejeitadas pelos mesmos motivos registrados no ADR-010, com o qual esta migração é feita em conjunto.

## Critérios de revisão

Reavaliar o acoplamento entre versão pública e interna se algum serviço precisar de mudança incompatível em ritmo próprio. Definir a política de descontinuação quando `/api/v2` for efetivamente necessária.

## Referências

- [Convenções dos contratos OpenAPI](../../../docs/04-contratos/openapi/README.md);
- [HLD geral do SURA](../../../docs/02-arquitetura/hld/hld-geral-sura.md), seções 5.2 e 5.4;
- [HLD do módulo de Autenticação e Acessos, seção 7](../../../docs/03-modulos/autenticacao-e-acessos/hld-do-modulo.md#7-interfaces);
- [ADR-010 — camelCase nos contratos públicos](ADR-010-camel-case-contratos-publicos.md);
- [ADR-011 — Validação HTTP 400 segura e estrita](ADR-011-validacao-http-400-segura-e-estrita.md);
- [ADR-014 — Recuperação de senha com código de seis dígitos](../../../docs/02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md), cujos caminhos dependem deste prefixo;
- [TASK-DOC-017 — Atualizar o contrato OpenAPI de Autenticação e Acessos](../../09-tasks/documentacao/task-doc-017-atualizar-contrato-openapi-autenticacao.md).

---

**Área:** [Arquitetura](../../../docs/00-governanca/areas/area-arquitetura.md)
