---
tipo: adr
status: rascunho
identificador: ADR-013
decisao: proposto
modulo:
  - autenticacao-e-acessos
  - estrutura-organizacional
area: arquitetura
atualizado_em: 2026-09-23
aprovado_por:
aprovado_em:
tags:
  - tipo/adr
  - status/rascunho
  - decisao/proposto
  - modulo/autenticacao-e-acessos
  - modulo/estrutura-organizacional
  - area/arquitetura
---

# ADR-013 — Identidade e papéis na autenticação

| Campo | Valor |
|---|---|
| Status | Proposto |
| Data | 2026-09-23 |
| Decisores | Eduardo Kipper |

## Contexto

O login retornava identificador e e-mail, enquanto `GET /auth/me` retornava identificador e papéis. O aplicativo precisa de um modelo previsível do usuário autenticado e já reconhece `admin`, `hr`, `manager` e `employee`.

O [ADR-007](../../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) resolveu o que faltava para fechar esta decisão: Estrutura Organizacional é proprietária de papel e permissão, o access token carrega apenas `roles`, e o [ADR-005](../../../docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) definiu que mudanças de papel passam a valer na renovação do token.

## Decisão

### Objeto do usuário autenticado

`POST /auth/login` e `GET /auth/me` retornam o **mesmo** objeto `User`, com `id`, `email` e `roles`.

`roles` é sempre uma lista, nunca nula e nunca vazia: `RN-AUTH-12` exige que todo usuário tenha ao menos um perfil válido, e um usuário sem papel não consegue autenticar.

### Raiz do recurso

O usuário autenticado vive sob `/auth/me`:

| Recurso | Caminho |
|---|---|
| Identidade | `GET /auth/me` |
| Permissões | `GET /auth/me/permissions` |

Sob o prefixo do [ADR-012](../../../docs/02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md), os caminhos completos são `/api/v1/auth/me` e `/api/v1/auth/me/permissions`.

### Vocabulário de papéis

Enumeração fechada de sete códigos, estáveis e em minúsculas, cobrindo os perfis avaliados pela [matriz de permissões de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/matriz-de-permissoes.md):

| Perfil na matriz | Código |
|---|---|
| Administrador | `admin` |
| Recursos Humanos | `hr` |
| Gestor | `manager` |
| Usuário | `employee` |
| Suporte | `support` |
| Coordenação | `coordination` |
| Direção | `direction` |

O ator "Sistema" da matriz representa ação automática, não é perfil humano e não recebe código.

`support`, `coordination` e `direction` são confirmados como **papéis de autorização**, e não cargos. O termo `role` fica reservado ao papel de autorização em todo o SURA; cargo organizacional usa `jobTitle`, conforme o [ADR-020](../../../docs/02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md).

Acrescentar um código exige alteração de contrato e novo ADR, ainda que Estrutura Organizacional seja a proprietária dos dados: quem atribui papéis é aquele módulo, mas o vocabulário é contrato público.

### Origem de `roles`

`roles` é lido do access token, onde o [ADR-005](../../../docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) o coloca, e não consultado a cada requisição. Uma mudança de papel passa a valer na renovação seguinte, com defasagem máxima de 15 minutos. Permissões, essas sim, são resolvidas a cada requisição.

## Consequências

- O aplicativo passa a ter um único modelo do usuário autenticado, o que simplifica cache e restauração de sessão;
- a normalização de caixa desaparece do cliente, já que os códigos são sempre minúsculos;
- a enumeração fechada permite ao aplicativo validar o valor recebido e tratar papel desconhecido como erro, e não como caso silencioso;
- em contrapartida, criar um papel novo deixa de ser operação de cadastro e passa a exigir mudança de contrato e implantação — é o preço da estabilidade para o cliente;
- a emissão do token no login depende de obter `roles` em Estrutura Organizacional, conforme o ADR-007;
- a defasagem de até 15 minutos vale apenas para papéis. Rebaixamento de permissão tem efeito imediato, e a inativação do usuário revoga sessões na hora;
- `GET /auth/me` precisa ser registrado na [seção 7 do HLD do módulo de Autenticação e Acessos](../../../docs/03-modulos/autenticacao-e-acessos/hld-do-modulo.md#7-interfaces), onde hoje não consta;
- a entidade `Role` da seção 4 do mesmo HLD mantém o significado de papel de autorização, mas deixa de ser propriedade da Auth API.

## Alternativas consideradas

Sobre o objeto:

- **Preservar respostas diferentes para login e `/auth/me`:** rejeitada pela complexidade no consumidor;
- **Papéis livres, em maiúsculas:** rejeitada por não oferecer vocabulário estável.

Sobre o vocabulário:

- **Somente os quatro códigos do aplicativo:** rejeitada por exigir tratar Suporte, Coordenação e Direção como cargo, contra a matriz de permissões, que os avalia como perfis;
- **Lista aberta, definida por Estrutura Organizacional:** coerente com a propriedade dos dados e rejeitada porque o aplicativo perderia a capacidade de validar o valor recebido;
- **Os sete códigos, com três condicionados à aprovação da matriz:** rejeitada por manter o assunto em aberto.

Sobre a raiz:

- **`/me` e `/me/permissions`:** rejeitada por exigir definir qual serviço responde por uma raiz sem domínio;
- **`/users/me`:** rejeitada por criar dependência do login em outro serviço;
- **Manter `/auth/me` e `/me/permissions` divergentes:** rejeitada por manter duas raízes para o mesmo sujeito.

Sobre a origem de `roles`:

- **Consultar a cada requisição:** rejeitada por acrescentar consulta a algo que o aplicativo usa apenas para montar a interface;
- **Revogar a sessão a cada mudança de papel:** rejeitada por derrubar quem está trabalhando a cada correção de cadastro.

## Critérios de revisão

Reavaliar a enumeração fechada se a criação de papéis passar a ser operação frequente, e reavaliar a leitura a partir do token se a defasagem de 15 minutos mostrar-se inaceitável para algum papel específico.

## Referências

- [Contrato OpenAPI de Autenticação e Acessos](../../../docs/04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), esquema `User`;
- [Matriz de permissões de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/matriz-de-permissoes.md);
- [Regras de negócio de Autenticação e Acessos](../../../docs/03-modulos/autenticacao-e-acessos/regras-de-negocio.md), `RN-AUTH-12`;
- [HLD do módulo de Autenticação e Acessos](../../../docs/03-modulos/autenticacao-e-acessos/hld-do-modulo.md), seções 4 e 7;
- [ADR-005 — Ciclo de vida dos tokens e sessões](../../../docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md);
- [ADR-007 — Modelo de autorização](../../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md);
- [ADR-012 — Versionamento em /api/v1](../../../docs/02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md);
- [ADR-019 — Respostas e erros de autorização](ADR-019-respostas-autorizacao.md);
- [ADR-020 — Catálogo de cargos em rota própria](../../../docs/02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md).

---

**Área:** [Arquitetura](../../../docs/00-governanca/areas/area-arquitetura.md) · **Módulo:** [Autenticação e Acessos](../../../docs/00-governanca/areas/modulo-autenticacao-e-acessos.md) · [Estrutura Organizacional](../../../docs/00-governanca/areas/modulo-estrutura-organizacional.md)
