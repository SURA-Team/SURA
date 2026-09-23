---
tipo: adr
status: aprovado
identificador: ADR-007
decisao: aceito
modulo:
  - autenticacao-e-acessos
  - estrutura-organizacional
area: arquitetura
atualizado_em: 2026-09-23
aprovado_por: Eduardo Kipper
aprovado_em: 2026-09-23
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - modulo/autenticacao-e-acessos
  - modulo/estrutura-organizacional
  - area/arquitetura
---

# ADR-007 — Modelo de autorização

| Campo | Valor |
|---|---|
| Status | Aceito |
| Data | 2026-09-23 |
| Decisores | Eduardo Kipper |

## Contexto

A fonte legada usava de forma sobreposta os conceitos de perfil, permissão, cargo e hierarquia organizacional. A [seção 5.3 do HLD geral do SURA](../hld/hld-geral-sura.md#53-microsserviços) atribuía ao módulo de Autenticação e Acessos o controle de perfis e permissões; o HLD legado do módulo colocava essa gestão fora da Autenticação, com espelhamento na Auth API.

A [matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md) distingue permissão irrestrita (`P`) de permissão condicional (`C`), esta dependente de "próprio usuário, equipe, setor, propriedade, cadeia de gestão", e trata hierarquia como área própria. O mesmo módulo já detém cargos, setores, propriedades e vínculos organizacionais — os elementos de que o escopo condicional depende.

## Decisão

### Propriedade dos dados

**Estrutura Organizacional é proprietária de papel (`role`), permissão e dos vínculos entre usuário e acesso**, junto dos cargos, setores, propriedades e vínculos que já detém.

A Auth API **não** é proprietária desses dados. Ela os consulta em Estrutura Organizacional e os expõe ao restante do SURA.

### Resolução em tempo de requisição

- A Auth API consulta Estrutura Organizacional e mantém o resultado em cache no Redis, conforme o [ADR-009](ADR-009-redis-para-limite-de-requisicoes-e-cache.md);
- os serviços de domínio consultam a **Auth API**, nunca Estrutura Organizacional diretamente;
- Estrutura Organizacional não recebe a carga de autorização de todas as requisições do sistema, e existe um único ponto de cache e de invalidação;
- cada serviço continua validando a autorização da operação que executa, como exige a [seção 7 do HLD geral do SURA](../hld/hld-geral-sura.md#7-segurança-e-lgpd). A validação do JWT na entrada não substitui essa verificação.

### Dados no access token

O access token carrega apenas `roles`, conforme o [ADR-005](ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md). Permissões **não** vão no token: como podem ser condicionais a escopo, e o escopo depende do recurso acessado, elas não cabem em claim estática.

### Escopo das permissões condicionais

Uma permissão é irrestrita ou condicional a um escopo. O vocabulário de escopo é uma enumeração fechada de cinco valores, derivada da matriz de permissões:

| Valor | Significado |
|---|---|
| `self` | Apenas o próprio usuário |
| `team` | A equipe do usuário |
| `sector` | O setor do usuário |
| `property` | A propriedade do usuário |
| `managementChain` | A cadeia de gestão abaixo do usuário |

A hierarquia e a cadeia de gestão participam da avaliação por meio de `managementChain`: é Estrutura Organizacional, dona da hierarquia, quem resolve quais registros pertencem à cadeia de um usuário.

Acrescentar um valor ao vocabulário exige alteração de contrato e novo ADR.

### Indisponibilidade

Quando a permissão não puder ser resolvida — falha de Estrutura Organizacional, do Redis ou da própria consulta —, a operação é impedida com HTTP 503, em modo *fail closed*. É o mesmo comportamento já registrado no contrato para o limite de requisições.

### Invalidação

Mudança de papel, de permissão ou de vínculo invalida imediatamente o cache de autorização do usuário afetado. Permissões passam a valer na requisição seguinte; papéis, por viverem no token, valem na renovação, conforme o ADR-005.

## Consequências

- A [seção 5.3 do HLD geral do SURA](../hld/hld-geral-sura.md#53-microsserviços) passa a estar incorreta ao atribuir perfis e permissões à Autenticação, e precisa ser corrigida conforme a [TASK-DOC-019](../../09-tasks/documentacao/task-doc-019-corrigir-hlds-conforme-adr-005-e-adr-007.md);
- Estrutura Organizacional deixa de ser apenas cadastro e passa a ser dependência de segurança do SURA inteiro, com disponibilidade e monitoramento compatíveis;
- a emissão do token no login depende de uma chamada a Estrutura Organizacional para obter `roles`, o que coloca esse serviço no caminho do login;
- o modo *fail closed* significa que uma indisponibilidade de Estrutura Organizacional interrompe operações autorizadas em todo o sistema — é a escolha deliberada de negar em vez de arriscar autorizar indevidamente;
- a estratégia de invalidação do cache precisa alcançar todos os usuários afetados por uma mudança de perfil, não apenas o usuário editado;
- `GET /auth/me/permissions` devolve objetos com `code` e `scope` opcional, conforme o [ADR-019](ADR-019-respostas-autorizacao.md), e o aplicativo pode antecipar restrições sem esperar um HTTP 403;
- o termo `role` fica reservado ao papel de autorização em todo o SURA; cargo organizacional usa `jobTitle`, conforme o [ADR-020](ADR-020-catalogo-cargos-rota-propria.md). Os dois conceitos passam a ter o mesmo dono, o que torna a distinção de vocabulário ainda mais necessária.

## Alternativas consideradas

- **Autenticação e Acessos como proprietária:** é o que a seção 5.3 do HLD geral registrava, e foi preterida porque o escopo condicional depende de setor, propriedade e cadeia de gestão, que pertencem a Estrutura Organizacional — manter a permissão longe desses dados obrigaria a replicá-los ou a consultá-los a cada avaliação;
- **Módulo próprio de Perfis e Permissões, consultado por API pela Auth API:** rejeitado por criar um módulo cujo conteúdo é inseparável dos vínculos organizacionais;
- **Módulo próprio com espelhamento no banco da Auth API:** sugestão da fonte legada, rejeitada por exigir sincronização e invalidação corretas entre dois bancos, contra a propriedade de dados do [ADR-001](ADR-001-persistencia-por-microsservico.md);
- **Cada serviço consultando Estrutura Organizacional diretamente:** rejeitado por concentrar carga nesse serviço e obrigar cada módulo a manter cache e invalidação próprios;
- **API Gateway resolvendo e injetando permissões:** rejeitado por contrariar a exigência de que cada serviço valide a autorização da própria operação;
- **Permissões dentro do access token:** rejeitado por incompatibilidade com escopo condicional e por expor o vocabulário de permissões em token de longa circulação;
- **`scope` como texto livre:** rejeitado por não oferecer vocabulário estável entre módulos, que foi o problema de origem do ADR-020;
- **Sem `scope` no contrato:** rejeitado por devolver ao aplicativo apenas códigos, fazendo-o descobrir restrição somente ao receber HTTP 403.

## Critérios de revisão

Reavaliar se a carga de autorização sobre Estrutura Organizacional exigir separação, se o modo *fail closed* mostrar-se incompatível com a disponibilidade esperada, ou se surgir necessidade de escopo fora dos cinco valores definidos.

## Referências

- [HLD geral do SURA](../hld/hld-geral-sura.md), seções 5.3 e 7;
- [HLD do módulo de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/hld-do-modulo.md);
- [Matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md);
- [Casos de uso de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/casos-de-uso.md);
- [Requisitos funcionais de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/requisitos-funcionais.md), `RF-AUTH-09` e `RF-AUTH-21`;
- [ADR-001 — Persistência por microsserviço](ADR-001-persistencia-por-microsservico.md);
- [ADR-005 — Ciclo de vida dos tokens e sessões](ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md);
- [ADR-009 — Redis para limite de requisições e cache](ADR-009-redis-para-limite-de-requisicoes-e-cache.md);
- [ADR-013 — Identidade e papéis na autenticação](ADR-013-identidade-e-papeis-na-autenticacao.md);
- [ADR-019 — Respostas e erros de autorização](ADR-019-respostas-autorizacao.md);
- [ADR-020 — Catálogo de cargos em rota própria](ADR-020-catalogo-cargos-rota-propria.md);
- [TASK-AUTH-018 — Resolver permissões em Estrutura Organizacional com cache e fail closed](../../09-tasks/backend/task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md).

---

**Área:** [Arquitetura](../../00-governanca/areas/area-arquitetura.md) · **Módulo:** [Autenticação e Acessos](../../00-governanca/areas/modulo-autenticacao-e-acessos.md) · [Estrutura Organizacional](../../00-governanca/areas/modulo-estrutura-organizacional.md)
