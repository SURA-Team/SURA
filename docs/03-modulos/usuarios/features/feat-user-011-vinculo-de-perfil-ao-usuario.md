---
tipo: feature
status: aprovado
identificador: FEAT-USER-011
modulo: usuarios
area: produto
atualizado_em: 2026-10-07
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-07
tags:
  - tipo/feature
  - status/aprovado
  - modulo/usuarios
  - area/produto
---

# FEAT-USER-011 — Vínculo de perfil ao usuário

## Objetivo

Permitir atribuir um ou mais perfis de acesso a um usuário e retirá-los.

## Atores

- Administrador.
- Colaborador com a permissão de vincular perfil, que pode ser restrita, conforme a seção 14 do Mapa do Módulo (status: em revisão). O RH é um perfil configurável como os demais, por decisão de Eduardo Kipper de 2026-10-06.

## Pré-condições

- O usuário e os perfis existem.

## Fluxo principal

1. O colaborador abre o usuário e escolhe os perfis.
2. O sistema salva o vínculo e registra no histórico do usuário.
3. As permissões dos perfis passam a valer na requisição seguinte, e os códigos dos perfis entram no token na renovação seguinte.

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| Retirada do último perfil do usuário | Ver pendência |
| Colaborador sem permissão para atribuir o perfil | O vínculo não é alterado |

## Regras relacionadas

| Regra | Aplicação nesta feature |
| --- | --- |
| `RN-AUTH-12` | Todo usuário precisa ter ao menos um perfil válido, conforme as [Regras de negócio de Autenticação e Acessos](../../autenticacao-e-acessos/regras-de-negocio.md) |
| ADR-007, revisão de 2026-10-02 | O vínculo entre usuário e perfil pertence ao Serviço de Usuários |
| ADR-013 e ADR-005 | Os códigos dos perfis vão no token e valem na renovação, com defasagem de até 15 minutos; permissões valem na requisição seguinte |

## Estados e validações

| Elemento | Comportamento |
| --- | --- |
| Quantidade | O usuário pode ter vários perfis |
| Efeito | Permissões imediatas; códigos de perfil no token na renovação |

## Critérios de aceite

- [ ] Um perfil atribuído aparece no detalhe do usuário.
- [ ] Depois da atribuição, o usuário passa a ter as permissões do perfil na requisição seguinte.
- [ ] Depois da renovação do acesso, o código do perfil aparece nos papéis do usuário.
- [ ] A atribuição e a retirada de perfil ficam registradas no histórico do usuário.

## Referências

- [ADR-007 — Modelo de autorização](../../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md)
- [ADR-013 — Identidade e papéis na autenticação](../../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md)
- [ADR-005 — Ciclo de vida dos tokens e sessões](../../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md)
- [TASK-USER-004 — Manter perfis e expô-los à Auth API](../../../09-tasks/backend/task-user-004-manter-perfis-e-expor-a-auth-api.md)
- [Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../../../05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md), seções 11.3, 11.5 e 14 (status: em revisão)

## Pendências

> **PENDENTE:** definir se é possível retirar o último perfil do usuário, diante de `RN-AUTH-12`.

> **PENDENTE:** definir quem pode atribuir o perfil `admin` e o que significa a atribuição "restrita" prevista na seção 14 do Mapa do Módulo.
