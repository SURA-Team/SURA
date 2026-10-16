---
tipo: feature
status: aprovado
identificador: FEAT-USER-009
modulo: usuarios
area: produto
atualizado_em: 2026-10-16
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-16
tags:
  - tipo/feature
  - status/aprovado
  - modulo/usuarios
  - area/produto
---

# FEAT-USER-009 — Gestão de perfis de acesso

## Objetivo

Permitir criar, listar e consultar perfis de acesso, sem limite de quantidade, e ver as permissões de cada perfil.

## Atores

- Administrador.
- Serviço de Usuários, no braço de Perfis e Permissões.

## Pré-condições

- O colaborador está autenticado e tem permissão para gerir perfis.

## Fluxo principal

1. O colaborador abre a lista de perfis em Vínculos → Perfis, com filtro, conforme a [FEAT-ORG-008 — Vínculos](../../estrutura-organizacional/features/feat-org-008-vinculos.md).
2. Para criar, o colaborador escolhe "adicionar perfil", na lista de Vínculos → Perfis ou nos perfis do cargo em Vínculos → Cargos, e informa o nome e a descrição do perfil.
3. O sistema cria o perfil, ainda sem permissões, e registra no histórico.
4. Ao abrir o perfil em Vínculos → Perfis, o colaborador vê as permissões vinculadas, com o escopo de cada uma, e as edita conforme a [FEAT-USER-010](feat-user-010-vinculo-de-permissoes-ao-perfil.md).

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| Nome já usado por outro perfil | Ver pendência |
| Colaborador sem permissão | A gestão de perfis não é exibida |

## Regras relacionadas

| Regra | Aplicação nesta feature |
| --- | --- |
| ADR-007, revisão de 2026-10-02 | Perfis pertencem ao Serviço de Usuários e são cadastráveis sem limite |
| ADR-013, revisão de 2026-10-02 | Código de perfil estável e em minúsculas; `admin` existe desde a instalação |

## Estados e validações

| Elemento | Comportamento |
| --- | --- |
| Perfil `admin` | Existe desde a instalação, sem cadastro |
| Perfil novo | Nasce sem permissões |
| Código do perfil | Estável, em minúsculas, e é o valor que vai para o token |

## Critérios de aceite

- [ ] Um perfil novo é criado e aparece na lista.
- [ ] Um perfil novo nasce sem permissões.
- [ ] O perfil `admin` aparece na lista em uma instalação nova, sem cadastro manual.
- [ ] O detalhe do perfil mostra as permissões vinculadas, com o escopo de cada uma.
- [ ] A criação do perfil fica registrada no histórico.
- [ ] A lista de perfis e as permissões de cada perfil ficam em Vínculos → Perfis, e "adicionar perfil" leva ao cadastro de perfil.

## Referências

- [ADR-007 — Modelo de autorização](../../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md)
- [ADR-013 — Identidade e papéis na autenticação](../../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md)
- [TASK-USER-004 — Manter perfis e expô-los à Auth API](../../../09-tasks/backend/task-user-004-manter-perfis-e-expor-a-auth-api.md)
- [FEAT-ORG-008 — Vínculos](../../estrutura-organizacional/features/feat-org-008-vinculos.md)
- [Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../../../05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md), seções 6.2, 9.3 e 11.5 (status: em revisão)

## Pendências

> **PENDENTE:** definir se o nome e o código do perfil são únicos, como o código é formado e se nome e descrição podem ser editados.

> **PENDENTE:** definir se um perfil pode ser inativado ou excluído, e se o perfil `admin` pode ser alterado.
