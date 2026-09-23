---
tipo: adr
status: rascunho
identificador: ADR-016
decisao: proposto
modulo:
  - estrutura-organizacional
  - usuarios
area: arquitetura
atualizado_em: 2026-09-23
aprovado_por:
aprovado_em:
tags:
  - tipo/adr
  - status/rascunho
  - decisao/proposto
  - modulo/estrutura-organizacional
  - modulo/usuarios
  - area/arquitetura
---

# ADR-016 — Mutações de colaboradores no Serviço de Usuários

| Campo | Valor |
|---|---|
| Status | Proposto |
| Data | 2026-09-23 |
| Decisores | Eduardo Kipper |

## Contexto

O contrato derivado do frontend propunha mover e inativar colaboradores por rotas de propriedades, como `/properties/{id}/linked-users`. Essas operações alteram o ciclo de vida e a lotação do **usuário**, não a entidade propriedade.

O [ADR-001](../../../docs/02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md) estabelece que só o serviço proprietário escreve em seu banco, e que integrações entre domínios ocorrem por API.

## Decisão

### Responsabilidade

Movimentação e inativação de colaboradores são executadas pelo **Serviço de Usuários**. Estrutura Organizacional pode consultar vínculos e contagens, mas não expõe rotas de mutação sobre usuários.

### Rotas

| Operação | Rota |
|---|---|
| Transferência de propriedade ou de setor | `POST /users/{id}/transfer` |
| Encerramento do vínculo | `POST /users/{id}/inactivate` |

Operações explícitas, e não campos de um `PATCH` genérico: a intenção fica no próprio endereço, o que simplifica a permissão por ação e produz evento de auditoria óbvio, nas categorias do [ADR-008](../../../docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md). O formato acompanha `POST /properties/{id}/inactivate`, que Estrutura Organizacional já usa.

### Vínculos e contagens

Estrutura Organizacional obtém vínculos e contagens de colaboradores por **consulta síncrona** à API de Usuários, com cache de vida curta. Nada é replicado: o dono do dado segue sendo a única fonte.

A chamada obedece à [seção 5.4 do HLD geral do SURA](../../../docs/02-arquitetura/hld/hld-geral-sura.md#54-comunicação-entre-serviços), com timeout, retentativa apenas por ser leitura idempotente, e circuit breaker.

### Efeito sobre o acesso

A inativação do usuário revoga imediatamente todas as suas sessões e refresh tokens, conforme o [ADR-005](../../../docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) e `RN-AUTH-03`, que exige situação compatível para a renovação.

### Relação com a matriz de permissões

A [matriz de permissões de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/matriz-de-permissoes.md) posiciona "Transferir Usuário de Propriedade", "Transferir Usuário de Setor" e "Encerrar Vínculo Organizacional" como ações da área de Estrutura Organizacional. Essa divergência é de **agrupamento funcional, não de responsabilidade**: a matriz organiza por função de negócio, e quem executa a mutação é o dono do dado.

A matriz recebe nota explicando onde cada operação acontece. As permissões continuam sendo as da matriz; o serviço que as verifica é o de Usuários.

## Consequências

- Mantém o dono do dado responsável pela mutação, e evita regras de ciclo de vida de usuário duplicadas em Estrutura Organizacional;
- a interface passa a consumir mais de um domínio para montar a tela de colaboradores de uma propriedade;
- listagens de Estrutura Organizacional dependem da disponibilidade do Serviço de Usuários: indisponível, a contagem não é resolvida, e a tela precisa lidar com isso sem quebrar;
- a consulta síncrona com cache curto evita documentar origem e estratégia de replicação, que a [seção 6.1 do HLD geral](../../../docs/02-arquitetura/hld/hld-geral-sura.md#61-dados-relacionais) exigiria de dado replicado;
- as contagens exibidas podem estar defasadas pelo tempo de vida do cache, que precisa ser curto o bastante para não confundir o usuário;
- a inativação derrubar sessões significa que desligar alguém tem efeito imediato no acesso, e não em até 15 minutos;
- o módulo Usuários ainda não possui documentação em `docs/03-modulos/`. Registrar ali os limites confirmados por esta decisão é entrega própria.

## Alternativas consideradas

Sobre a responsabilidade:

- **Mutação pelas rotas de propriedade:** rejeitada por atribuir a escrita a quem não é dono do dado;
- **Reverter para Estrutura Organizacional, seguindo a matriz:** alinharia documento e contrato sem nota, e foi rejeitada por colocar regra de ciclo de vida do usuário em outro módulo, contra o ADR-001;
- **Estrutura Organizacional como fachada, orquestrando o Serviço de Usuários:** rejeitada por criar acoplamento direto e duas camadas de autorização para a mesma ação;
- **Dividir por operação, com transferência em Estrutura e inativação em Usuários:** rejeitada por fazer o vínculo do usuário ser escrito por dois serviços diferentes.

Sobre as rotas:

- **`PATCH /users/{id}` alterando lotação e situação como campos:** rejeitada por perder a intenção — transferir um colaborador e corrigir o nome dele passariam pela mesma operação e permissão;
- **Recurso de vínculo próprio, com `PUT /users/{id}/assignment`:** preterida por exigir modelar o vínculo como entidade antes de o módulo existir;
- **Endpoint genérico de situação:** rejeitada por fazer a autorização depender do valor no corpo, e não da operação.

Sobre vínculos e contagens:

- **Réplica atualizada periodicamente:** preterida por exibir número defasado e exigir documentar origem e estratégia de atualização;
- **Réplica atualizada por evento:** rejeitada por depender de mensageria, que a seção 5.4 do HLD deixa fora da arquitetura inicial;
- **Composição no aplicativo, chamando os dois serviços:** rejeitada por fazer cada tela conhecer a topologia dos serviços.

## Critérios de revisão

Reavaliar a consulta síncrona se a carga sobre o Serviço de Usuários ou a latência das listagens de Estrutura Organizacional tornarem a réplica necessária. Nesse caso, a origem e a estratégia de atualização precisarão ser documentadas conforme a seção 6.1 do HLD geral.

## Referências

- [ADR-001 — Persistência por microsserviço](../../../docs/02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md);
- [ADR-005 — Ciclo de vida dos tokens e sessões](../../../docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md);
- [ADR-007 — Modelo de autorização](../../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md);
- [ADR-008 — Retenção e integridade da auditoria](../../../docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md);
- [HLD geral do SURA](../../../docs/02-arquitetura/hld/hld-geral-sura.md), seções 5.3, 5.4 e 6.1;
- [Matriz de permissões de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/matriz-de-permissoes.md);
- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), operação `listPropertyLinkedUsers`;
- [Regras de negócio de Autenticação e Acessos](../../../docs/03-modulos/autenticacao-e-acessos/regras-de-negocio.md), `RN-AUTH-01` e `RN-AUTH-03`.

---

**Área:** [Arquitetura](../../../docs/00-governanca/areas/area-arquitetura.md) · **Módulo:** [Estrutura Organizacional](../../../docs/00-governanca/areas/modulo-estrutura-organizacional.md) · [Usuários](../../../docs/00-governanca/areas/modulo-usuarios.md)
