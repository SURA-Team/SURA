# ADR-007 — Modelo de autorização

- Status: Proposto
- Data: 2026-09-21
- Decisores: Produto, Tech Lead, Segurança e responsáveis por Autenticação, Usuários e Estrutura Organizacional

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
> - tempo máximo para uma alteração ou revogação produzir efeito;
> - comportamento em indisponibilidade da fonte de autorização;
> - requisitos de auditoria para concessão, alteração, uso e revogação de acesso.

## Consequências

- O modelo escolhido determina contratos entre Autenticação, Usuários, Estrutura Organizacional e serviços consumidores;
- Centralizar toda decisão simplifica a governança, mas cria dependência crítica e possível latência;
- Distribuir a decisão preserva autonomia dos domínios, mas exige política e dados consistentes;
- Claims no token reduzem consultas, mas podem permanecer desatualizados até expiração ou revogação;
- A granularidade das permissões afeta administração, auditoria e evolução das funcionalidades.

## Alternativas consideradas

- **RBAC por perfis e permissões:** associa operações a papéis estáveis e é simples de administrar quando as variações são limitadas;
- **RBAC com escopo organizacional:** combina perfil com propriedade, setor ou outro limite de atuação;
- **ABAC ou modelo híbrido:** considera atributos do usuário, recurso e contexto, oferecendo flexibilidade com maior complexidade de política e teste;
- **Autorização totalmente centralizada:** um serviço decide todas as operações, com maior acoplamento e criticidade;
- **Política central e decisão no serviço de domínio:** compartilha definições e mantém a validação próxima ao recurso, exigindo distribuição consistente de dados ou políticas.

## Critérios para decisão

- casos de uso e matriz de acesso aprovados por Produto;
- necessidade de escopo por propriedade, setor, cargo ou vínculo;
- frequência e urgência de revogações;
- disponibilidade e latência esperadas;
- capacidade de auditar por que uma operação foi permitida ou negada;
- simplicidade de administração para a equipe responsável.

## Referências

- [HLD geral do SURA](../hld/hld-geral-sura.md)
- [Overview de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/README.md)
- [Requisitos funcionais](../../03-modulos/autenticacao-e-acessos/requisitos-funcionais.md)
- [ADR-005 — Ciclo de vida dos tokens e sessões](ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md)
