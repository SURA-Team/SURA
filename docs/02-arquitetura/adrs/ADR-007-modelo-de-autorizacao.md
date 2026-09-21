# ADR-007 — Modelo de autorização

- Status: Proposto
- Data: 2026-09-21

> **PENDENTE:** definir os responsáveis pela decisão.

## Contexto

O documento legado utiliza de forma sobreposta os conceitos de perfil, permissão, cargo e hierarquia organizacional. O HLD atribui ao serviço de Autenticação e Acessos o controle de perfis e permissões e também exige que cada serviço valide a autorização de suas operações.

Ainda não está definido quem mantém a fonte de verdade, como os vínculos organizacionais influenciam decisões, quais dados podem constar no token e como alterações passam a valer.

## Decisão

> **PENDENTE:** aprovar:
>
> - modelo de autorização, incluindo a relação entre perfis, permissões, cargos, propriedades e setores;
> - módulo proprietário de cada conceito e dos vínculos entre usuário e acesso;
> - responsabilidade do módulo de Autenticação e de cada serviço de domínio;
> - dados de autorização incluídos no access token e dados consultados em tempo de requisição;
> - comportamento de revogação quando perfis, permissões ou vínculos forem alterados.

## Consequências

> **PENDENTE:** registrar as consequências da decisão aprovada para os contratos entre Autenticação, Usuários, Estrutura Organizacional e os serviços consumidores.

## Alternativas consideradas

> **PENDENTE:** registrar somente as alternativas efetivamente avaliadas a partir dos casos de uso e da matriz de acesso aprovados.

## Referências

- [HLD geral do SURA](../hld/hld-geral-sura.md)
- [Overview de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/README.md)
- [Requisitos funcionais](../../03-modulos/autenticacao-e-acessos/requisitos-funcionais.md)
- [ADR-005 — Ciclo de vida dos tokens e sessões](ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md)
