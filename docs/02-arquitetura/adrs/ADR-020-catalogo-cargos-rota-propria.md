---
tipo: adr
status: em-revisao
identificador: ADR-020
decisao: proposto
modulo: estrutura-organizacional
area: arquitetura
atualizado_em: 2026-09-22
aprovado_por:
aprovado_em:
tags:
  - tipo/adr
  - status/em-revisao
  - decisao/proposto
  - modulo/estrutura-organizacional
  - area/arquitetura
---

# ADR-020 — Catálogo de cargos em rota própria

| Campo     | Valor                        |
| --------- | ---------------------------- |
| Status    | Proposto                     |
| Data      | 2026-09-22                   |
| Decisores | Tech Lead, produto e backend |

## Contexto

O contrato anterior incluía cargos em `/sectors/form-options`, acoplando o catálogo de cargos ao formulário de setores e dificultando busca e filtragem próprias.

## Decisão

Expor cargos em rota própria, com filtro opcional `sectorType`. `/sectors/form-options` permanecerá responsável apenas pelos valores próprios do setor.

O termo `role` fica reservado ao papel de autorização em todo o SURA. O catálogo de cargos usa o termo `jobTitle`:

| Elemento | Contrato de origem | Contrato vigente |
|---|---|---|
| Rota do catálogo | `GET /roles` | `GET /job-titles` |
| Cargos do setor no cadastro | `roleIds` | `jobTitleIds` |
| Cargos resolvidos do setor | `roles` | `jobTitles` |
| Contagem na propriedade | `rolesCount` | `jobTitlesCount` |

### Itens ainda não decididos

> **PENDENTE:** aprovar a decisão proposta acima.

> **PENDENTE:** definir o módulo proprietário do catálogo de cargos e registrar a decisão no Overview e no HLD do módulo de Estrutura Organizacional, ainda inexistentes em `docs/03-modulos/`.

> **PENDENTE:** conciliar o catálogo somente de leitura com a [matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md), que prevê cadastrar, editar, ativar, inativar e excluir cargo, consultar seus ocupantes e vinculá-lo ao setor. O contrato expõe apenas a consulta.

> **PENDENTE:** documentar a relação entre cargo e `sectorType` a partir das [regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md).

> **PENDENTE:** definir a permissão exigida, a paginação, a ordenação e a busca do catálogo, citadas como motivação da decisão.

## Consequências

### Positivas

- Mantém catálogos com responsabilidades distintas;
- permite evoluir paginação e busca de cargos sem alterar setores;
- possibilita filtrar cargos pelo tipo selecionado.

### Negativas e riscos

- O formulário fará uma chamada adicional;
- a origem definitiva do catálogo de cargos deve ser refletida no HLD do módulo;
- a renomeação de `role` para `jobTitle` exige alteração do frontend e das telas que já consumiam o mock.

## Alternativas consideradas

- **Lista única em `form-options`:** rejeitada pelo acoplamento;
- **Lista filtrada em `form-options`:** rejeitada por manter a mesma responsabilidade misturada;
- **Manter `GET /roles` para cargos:** rejeitada por criar dois significados para o mesmo identificador público;
- **Renomear o papel de autorização para `profile`:** rejeitada por exigir alteração das claims do JWT e do `auth-api` já implementado;
- **Separar por prefixo, como `GET /org/roles`:** rejeitada por manter a ambiguidade do termo na leitura do código.

## Referências

- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), operações `getSectorFormOptions` e `listRoles` (contrato de API do SURA 1.0.0, seções 7.4 e 7.5);
- [ADR-013 — Identidade e papéis na autenticação](ADR-013-identidade-e-papeis-na-autenticacao.md);
- [ADR-017 — Presença multivalorada e vínculo atômico de setores](ADR-017-presenca-e-vinculo-setores.md).

> **PENDENTE:** registrar `cargo` e `papel` no glossário previsto em `docs/00-governanca/glossario.md`, ainda não criado, para sustentar a distinção entre os dois conceitos.

---

**Área:** [Arquitetura](../../00-governanca/areas/area-arquitetura.md) · **Módulo:** [Estrutura Organizacional](../../00-governanca/areas/modulo-estrutura-organizacional.md)
