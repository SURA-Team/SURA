---
tipo: feature
status: aprovado
identificador: FEAT-USER-010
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

# FEAT-USER-010 — Vínculo de permissões ao perfil

## Objetivo

Permitir escolher quais permissões cada perfil concede e com qual escopo.

## Atores

- Administrador.
- Serviços do SURA, que registram as próprias permissões.

## Pré-condições

- O perfil existe, conforme a [FEAT-USER-009 — Gestão de perfis de acesso](feat-user-009-gestao-de-perfis.md).
- As permissões foram registradas pelos serviços que as declaram.

## Fluxo principal

1. O colaborador abre o perfil em Vínculos → Perfis, conforme a [FEAT-ORG-008 — Vínculos](../../estrutura-organizacional/features/feat-org-008-vinculos.md). As permissões do perfil são editadas só nessa tela.
2. O sistema mostra as permissões registradas, agrupadas pelo módulo que as declarou.
3. O colaborador marca as permissões e define, para cada uma, se é irrestrita ou condicional a um dos escopos que ela aceita, conforme o [ADR-030](../../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md).
4. O sistema salva o vínculo e registra no histórico do perfil.
5. Os usuários do perfil passam a ter as novas permissões na requisição seguinte.

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| Colaborador sem permissão | O vínculo não pode ser alterado |
| Permissão ainda não registrada por nenhum serviço | Não aparece para seleção; não há cadastro manual de permissão |
| Perfil `admin` | As permissões são exibidas sem edição, porque o `admin` tem todas as permissões registradas (ADR-030) |

## Regras relacionadas

| Regra | Aplicação nesta feature |
| --- | --- |
| ADR-007, revisão de 2026-10-02 | Cada serviço registra as próprias permissões; o perfil só as vincula; a mudança vale na requisição seguinte para todos os usuários do perfil |
| ADR-007 | Escopo: `self`, `team`, `sector`, `property` ou `managementChain` |

## Estados e validações

| Elemento | Comportamento |
| --- | --- |
| Escopo | Irrestrito ou um dos cinco valores do ADR-007 |
| Efeito | Imediato, na requisição seguinte dos usuários do perfil |

## Critérios de aceite

- [ ] A tela mostra apenas permissões registradas pelos serviços.
- [ ] Uma permissão vinculada como condicional guarda o escopo escolhido.
- [ ] Só é possível escolher um dos cinco escopos do ADR-007.
- [ ] Depois de salvar, um usuário do perfil passa a ter a nova permissão na requisição seguinte.
- [ ] A alteração fica registrada no histórico do perfil, com o antes e o depois.
- [ ] As permissões do perfil só são editadas em Vínculos → Perfis, e as do `admin` não são editáveis.

## Referências

- [ADR-007 — Modelo de autorização](../../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md)
- [ADR-019 — Respostas e erros de autorização](../../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md)
- [TASK-USER-004 — Manter perfis e expô-los à Auth API](../../../09-tasks/backend/task-user-004-manter-perfis-e-expor-a-auth-api.md)
- [FEAT-ORG-008 — Vínculos](../../estrutura-organizacional/features/feat-org-008-vinculos.md)
- [Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../../../05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md), seções 6.2 e 9.3 (status: em revisão)

## Pendências

> **PENDENTE:** o mecanismo pelo qual a Auth API fica sabendo da mudança, para invalidar o cache, não está definido. A pendência está na [TASK-DOC-031](../../../09-tasks/documentacao/task-doc-031-registrar-papeis-e-permissoes-no-contrato-de-estrutura.md).

> **PENDENTE:** conciliar a abrangência por propriedades das regras de Estrutura Organizacional (`) com os cinco escopos do ADR-007.
