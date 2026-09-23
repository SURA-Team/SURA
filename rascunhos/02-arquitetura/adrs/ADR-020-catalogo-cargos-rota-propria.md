---
tipo: adr
status: rascunho
identificador: ADR-020
decisao: proposto
modulo: estrutura-organizacional
area: arquitetura
atualizado_em: 2026-09-23
aprovado_por:
aprovado_em:
tags:
  - tipo/adr
  - status/rascunho
  - decisao/proposto
  - modulo/estrutura-organizacional
  - area/arquitetura
---

# ADR-020 — Catálogo de cargos em rota própria

| Campo | Valor |
|---|---|
| Status | Proposto |
| Data | 2026-09-23 |
| Decisores | Eduardo Kipper |

## Contexto

O contrato anterior incluía os cargos dentro de `/sectors/form-options`, acoplando o catálogo ao formulário de setores e impedindo busca, filtro e paginação próprios.

Havia ainda uma colisão de vocabulário: o mesmo termo `role` designava tanto o cargo organizacional quanto o papel de autorização.

## Decisão

### Rota própria e vocabulário

Os cargos passam a ter rota própria, com filtro opcional `sectorType`. `/sectors/form-options` mantém apenas os valores próprios do setor.

O termo `role` fica reservado ao **papel de autorização** em todo o SURA. O cargo organizacional usa `jobTitle`:

| Elemento | Contrato de origem | Contrato vigente |
|---|---|---|
| Rota do catálogo | `GET /roles` | `GET /job-titles` |
| Cargos do setor no cadastro | `roleIds` | `jobTitleIds` |
| Cargos resolvidos do setor | `roles` | `jobTitles` |
| Contagem na propriedade | `rolesCount` | `jobTitlesCount` |

### Propriedade e ciclo de vida

O catálogo pertence a **Estrutura Organizacional**, que pelo [ADR-007](../../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) já é o proprietário de papéis, permissões, setores, propriedades e vínculos.

O módulo expõe o **ciclo completo**: consultar, cadastrar, editar, ativar, inativar e excluir cargo, cobrindo o que a [matriz de permissões de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/matriz-de-permissoes.md) já prevê. Isso elimina a divergência entre a matriz, que previa as seis ações, e o contrato, que expunha apenas a consulta.

### Permissões, paginação e busca

| Item | Definição |
|---|---|
| Leitura | Exige `structures.jobTitles.read` |
| Mutações | Exigem permissões próprias por ação |
| Paginação | Por número de página e tamanho |
| Ordenação | Por nome |
| Busca | Por trecho do nome |
| Filtro | `sectorType`, opcional |

## Consequências

- Mantém catálogos com responsabilidades distintas e permite evoluir busca e paginação de cargos sem tocar em setores;
- o formulário de setores passa a fazer uma chamada adicional, em troca de poder filtrar cargos pelo tipo selecionado;
- a renomeação de `role` para `jobTitle` exige alteração do frontend e das telas que já consumiam o mock, e é mudança de contrato público;
- `role` e `jobTitle` passam a ter o **mesmo dono**, Estrutura Organizacional, o que torna a distinção de vocabulário mais necessária, e não menos: dois conceitos vizinhos no mesmo módulo são exatamente os que se confundem;
- exigir `structures.jobTitles.read` para a leitura significa que um usuário sem essa permissão não consegue preencher o formulário de setor. A permissão precisa acompanhar quem cadastra setores;
- expor o ciclo completo amplia o escopo de implementação do módulo em relação ao contrato atual, que tinha apenas a consulta;
- a distinção entre cargo e papel precisa ser registrada no glossário do vault, previsto em `docs/00-governanca/glossario.md` e ainda inexistente. Sua criação é entrega própria.

## Alternativas consideradas

Sobre a rota:

- **Lista única dentro de `form-options`:** rejeitada pelo acoplamento entre catálogo e formulário;
- **Lista filtrada dentro de `form-options`:** rejeitada por manter a mesma responsabilidade misturada.

Sobre o vocabulário:

- **Manter `GET /roles` para cargos:** rejeitada por criar dois significados para o mesmo identificador público;
- **Renomear o papel de autorização para `profile`:** rejeitada por exigir alteração das claims do JWT e do `auth-api` já implementado;
- **Separar por prefixo, como `GET /org/roles`:** rejeitada por manter a ambiguidade do termo na leitura do código.

Sobre o ciclo de vida:

- **Somente leitura por ora, com o ciclo completo depois:** rejeitada por manter a matriz de permissões prevendo ações que a API não oferece;
- **Somente leitura sempre, com carga administrativa fora da API:** rejeitada por exigir processo manual a cada novo cargo e por contrariar a matriz;
- **Ciclo completo em contrato administrativo separado:** rejeitada por criar dois contratos para o mesmo recurso.

Sobre paginação e leitura:

- **Leitura liberada a qualquer usuário autenticado:** evitaria que a falta de uma permissão quebre o preenchimento de formulário, e foi preterida por expor o catálogo organizacional inteiro a todos;
- **Sem paginação, com filtro no cliente:** rejeitada por deixar de funcionar quando a rede tiver centenas de cargos;
- **Paginação por cursor:** preterida por ser menos natural para um catálogo que a interface mostra com índice de páginas.

## Critérios de revisão

Reavaliar a exigência de `structures.jobTitles.read` na leitura se ela mostrar-se um obstáculo ao preenchimento de formulários por perfis legítimos. Reavaliar a paginação por página se o catálogo crescer a ponto de sofrer com inserções durante a navegação.

## Referências

- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), operações `getSectorFormOptions` e `listRoles`;
- [Matriz de permissões de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/matriz-de-permissoes.md);
- [Regras de negócio de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md), quanto à relação entre cargo e tipo de setor;
- [ADR-007 — Modelo de autorização](../../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md);
- [ADR-013 — Identidade e papéis na autenticação](../../../docs/02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md);
- [ADR-017 — Presença multivalorada e vínculo atômico de setores](ADR-017-presenca-e-vinculo-setores.md);
- [Convenções do vault Obsidian](../../../docs/00-governanca/convencoes-do-vault-obsidian.md).

---

**Área:** [Arquitetura](../../../docs/00-governanca/areas/area-arquitetura.md) · **Módulo:** [Estrutura Organizacional](../../../docs/00-governanca/areas/modulo-estrutura-organizacional.md)
