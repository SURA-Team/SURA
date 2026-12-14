---
tipo: feature
status: aprovado
identificador: FEAT-USER-004
modulo: usuarios
area: produto
atualizado_em: 2026-12-14
tags:
  - tipo/feature
  - status/aprovado
  - modulo/usuarios
  - area/produto
---

# FEAT-USER-004 — Consulta e edição de usuários

## Objetivo

Permitir listar os usuários e consultar o detalhe de um usuário.

No MVP, nenhum usuário edita os dados de outro. Cada pessoa altera os próprios dados pela [FEAT-USER-014 — Dados do próprio perfil](feat-user-014-dados-do-proprio-perfil.md). A regra vem da decisão DOC-072 de Eduardo Kipper, de 2026-11-06, registrada na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes) e no [ADR-034 — Edição de usuário por terceiros e reativação no MVP](../../../02-arquitetura/adrs/ADR-034-edicao-de-usuario-por-terceiros-e-reativacao-no-mvp.md). O nome da feature foi mantido para preservar as referências.

## Atores

- Colaborador com a permissão de consulta, conforme o perfil configurado (ADR-007). Não existem perfis padrão além do `admin`, e o RH é um perfil como os demais, por decisão de Eduardo Kipper de 2026-10-06.
- Demais perfis, que consultam conforme o escopo da [Matriz de permissões de Estrutura Organizacional](../../estrutura-organizacional/matriz-de-permissoes.md) (status: em revisão).

## Pré-condições

- O colaborador está autenticado e tem a permissão da ação.

## Fluxo principal

1. O colaborador abre a lista de usuários, que mostra primeiro os ativos.
2. O colaborador abre o detalhe, que mostra dados cadastrais, situação, vínculo oficial, gestor, perfis e documentos.

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| Colaborador fora do escopo do usuário | O usuário não aparece na lista e não pode ser aberto |
| Colaborador sem a permissão de dados pessoais (`users.personalData.read`) | O CPF, o e-mail e o telefone de outro usuário aparecem mascarados (DOC-072, DEC-072 q5 e [ADR-055 — Mascaramento de dados pessoais em Usuários](../../../02-arquitetura/adrs/ADR-055-mascaramento-de-dados-pessoais-em-usuarios.md)); o endereço e os documentos não aparecem. A própria pessoa vê os próprios dados completos |
| Correção de nome, sobrenome, CPF, e-mail, telefone ou data de admissão de outro usuário | Não existe no MVP (DOC-072). O próprio usuário altera os dados que a FEAT-USER-014 permite |
| Mudança de lotação, situação ou gestor | Não é feita por esta feature: lotação e situação mudam pela [FEAT-USER-005](feat-user-005-transferencia-de-usuario.md) e pela [FEAT-USER-006](feat-user-006-inativacao-de-usuario.md), conforme o ADR-016, e o gestor é derivado da estrutura (`RN-ORG-113`) |
| Usuário inativo | Pode ser reativado pela [FEAT-USER-015 — Reativação de usuário](feat-user-015-reativacao-de-usuario.md) |

## Regras relacionadas

| Regra | Aplicação nesta feature |
| --- | --- |
| ADR-016 | Lotação e situação não mudam por edição genérica: usam a [FEAT-USER-005](feat-user-005-transferencia-de-usuario.md) e a [FEAT-USER-006](feat-user-006-inativacao-de-usuario.md) |
| `RN-ORG-161` a `RN-ORG-171` | Situação atual primeiro, histórico separado e inativos por filtro, conforme as [Regras de negócio de Estrutura Organizacional](../../estrutura-organizacional/regras-de-negocio.md) |
| `RN-ORG-113` | O gestor é derivado da estrutura e não é cadastrado |

## Estados e validações

| Elemento | Comportamento |
| --- | --- |
| Estados da tela | Carregando, lista vazia, nenhum resultado, erro e sem permissão, conforme a seção 17 do Mapa do Módulo (status: em revisão). O estado "alteração salva" não se aplica no MVP, porque não há edição de outro usuário |
| CPF, e-mail e telefone de outro usuário | Completos para quem tem `users.personalData.read`; mascarados para os demais, nos formatos do ADR-055 |

## Critérios de aceite

- [ ] A lista mostra os usuários ativos e só mostra inativos com o filtro de situação.
- [ ] O detalhe mostra dados cadastrais, situação, vínculo oficial, gestor e perfis.
- [ ] Sem `users.personalData.read`, o detalhe de outro usuário mostra o CPF, o e-mail e o telefone mascarados e não mostra endereço nem documentos.
- [ ] O detalhe não oferece a edição dos dados de outro usuário.
- [ ] Um colaborador fora do escopo não consegue abrir o usuário.

## Referências

- [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md)
- [ADR-025 — Dados de usuário na autenticação](../../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md)
- [ADR-034 — Edição de usuário por terceiros e reativação no MVP](../../../02-arquitetura/adrs/ADR-034-edicao-de-usuario-por-terceiros-e-reativacao-no-mvp.md)
- [Contrato OpenAPI de Usuários](../../../04-contratos/openapi/usuarios.openapi.yaml), operações `listUsers` e `getUser`
- [Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../../../05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md), seções 6.5, 11.3, 16 e 17 (status: em revisão)
- [TASK-DOC-072 — Decidir a edição de usuário por terceiros e a reativação](../../../09-tasks/documentacao/task-doc-072-decidir-a-edicao-e-a-reativacao-de-usuario.md)

## Pendências

Nenhuma. O formato da máscara, o campo da resposta e quem a aplica foram decididos no [ADR-055 — Mascaramento de dados pessoais em Usuários](../../../02-arquitetura/adrs/ADR-055-mascaramento-de-dados-pessoais-em-usuarios.md).

O escopo da consulta segue a [Matriz de Permissões — Usuários](../matriz-de-permissoes.md): `users.users.read` aceita `property` e `sector`. A avaliação está na seção "Avaliação do escopo nas operações" do [ADR-007 — Modelo de autorização](../../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), implementada pela [SPEC-020 — Escopo das permissões no backend e no aplicativo](../../../../specs/020-escopo-de-permissoes/spec.md).
