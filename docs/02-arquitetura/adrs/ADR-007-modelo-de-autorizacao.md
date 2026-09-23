---
tipo: adr
status: em-revisao
identificador: ADR-007
decisao: proposto
modulo: autenticacao-e-acessos
area: arquitetura
atualizado_em: 2026-09-22
aprovado_por:
aprovado_em:
tags:
  - tipo/adr
  - status/em-revisao
  - decisao/proposto
  - modulo/autenticacao-e-acessos
  - area/arquitetura
---

# ADR-007 — Modelo de autorização

| Campo | Valor |
|---|---|
| Status | Proposto |
| Data | 2026-09-21 |
| Decisores | PENDENTE |

> **PENDENTE:** definir os responsáveis pela decisão.

## Contexto

O documento legado utiliza de forma sobreposta os conceitos de perfil, permissão, cargo e hierarquia organizacional. O HLD atribui ao serviço de Autenticação e Acessos o controle de perfis e permissões e também exige que cada serviço valide a autorização de suas operações.

O documento legado `Protótipo de Alto Nível` (HLD do módulo, versão 1.0 de 05/03/2026) coloca a gestão detalhada de perfis e permissões fora do módulo de Autenticação, modela `User`, `Role`, `Permission`, `UserRole` e `RolePermission` e sugere manter o módulo de Perfis como fonte de verdade, com espelhamento controlado no banco da Auth API e cache em Redis. Essa sugestão diverge da atribuição feita pelo HLD geral e não possui evidência de aprovação.

Ainda não está definido quem mantém a fonte de verdade, como os vínculos organizacionais influenciam decisões, quais dados podem constar no token e como alterações passam a valer.

## Decisão

### Decisão parcial

As permissões **podem ser condicionais a um escopo**. A [matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md) distingue permissão irrestrita (`P`) de permissão condicional (`C`), esta dependente de "próprio usuário, equipe, setor, propriedade, cadeia de gestão".

Por isso, `GET /me/permissions` retorna objetos com `code` e `scope` opcional, e não uma lista de códigos, conforme o [ADR-019](ADR-019-respostas-autorizacao.md) e o [contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml).

O termo `role` designa exclusivamente papel de autorização; cargo organizacional usa `jobTitle`, conforme o [ADR-020](ADR-020-catalogo-cargos-rota-propria.md). O vocabulário de papéis está no [ADR-013](ADR-013-identidade-e-papeis-na-autenticacao.md).

### Itens ainda não decididos

> **PENDENTE:** definir o vocabulário do escopo das permissões condicionais. A matriz cita "próprio usuário, equipe, setor, propriedade e cadeia de gestão", mas mantém "Definir escopo da consulta" como observação em cada ação condicional, sem fechar o modelo.

> **PENDENTE:** aprovar:
>
> - módulo proprietário de cada conceito e dos vínculos entre usuário e acesso;
> - responsabilidade do módulo de Autenticação e de cada serviço de domínio;
> - dados de autorização incluídos no access token e dados consultados em tempo de requisição;
> - comportamento de revogação quando perfis, permissões ou vínculos forem alterados.

> **PENDENTE:** definir como a hierarquia e a cadeia de gestão, tratadas como área própria na matriz, participam da avaliação do escopo.

## Consequências

> **PENDENTE:** registrar as consequências da decisão aprovada para os contratos entre Autenticação, Usuários, Estrutura Organizacional e os serviços consumidores.

## Alternativas consideradas

Alternativas apresentadas pelo HLD legado do módulo:

- **Fonte de verdade externa:** a Auth API consulta perfis e permissões no módulo de Perfis por API ou cache.
- **Espelhamento no banco da Auth API:** a Auth API mantém cópia sincronizada, com melhor desempenho e maior complexidade. É a opção sugerida pela fonte legada, com cache em Redis.

> **PENDENTE:** registrar a avaliação a partir dos [casos de uso de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/casos-de-uso.md) e da [matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md), hoje disponíveis no repositório.

## Referências

- [HLD do módulo de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/hld-do-modulo.md)
- [ADR-009 — Redis para limite de requisições e cache](ADR-009-redis-para-limite-de-requisicoes-e-cache.md)
- [HLD geral do SURA](../hld/hld-geral-sura.md)
- [Overview de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/README.md)
- [Requisitos funcionais de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/requisitos-funcionais.md)
- [ADR-005 — Ciclo de vida dos tokens e sessões](ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md)

---

**Área:** [Arquitetura](../../00-governanca/areas/area-arquitetura.md) · **Módulo:** [Autenticação e Acessos](../../00-governanca/areas/modulo-autenticacao-e-acessos.md)
