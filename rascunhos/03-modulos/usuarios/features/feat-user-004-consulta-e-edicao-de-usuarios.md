---
tipo: feature
status: rascunho
identificador: FEAT-USER-004
modulo: usuarios
area: produto
atualizado_em: 2026-11-09
aprovado_por:
aprovado_em:
tags:
  - tipo/feature
  - status/rascunho
  - modulo/usuarios
  - area/produto
---

# FEAT-USER-004 — Consulta e edição de usuários

## Objetivo

Permitir listar os usuários, consultar o detalhe de um usuário e editar seus dados cadastrais.

## Atores

- Colaborador com a permissão correspondente, conforme o perfil configurado (ADR-007). Não existem perfis padrão além do `admin`, e o RH é um perfil como os demais, por decisão de Eduardo Kipper de 2026-10-06, que consulta e edita.
- Demais perfis, que consultam conforme o escopo da [Matriz de permissões de Estrutura Organizacional](../../estrutura-organizacional/matriz-de-permissoes.md) (status: em revisão).

## Pré-condições

- O colaborador está autenticado e tem a permissão da ação.

## Fluxo principal

1. O colaborador abre a lista de usuários, que mostra primeiro os ativos.
2. O colaborador abre o detalhe, que mostra dados cadastrais, situação, vínculo oficial, gestor, perfis e documentos.
3. O colaborador edita os dados cadastrais e salva.
4. A edição fica registrada no histórico do usuário.

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| Colaborador fora do escopo do usuário | O usuário não aparece na lista e não pode ser aberto |
| Tentativa de mudar lotação ou situação pela edição | Não é permitida; transferência e inativação têm features próprias |
| Tentativa de mudar o gestor pela edição | Não é permitida; o gestor é derivado da estrutura (`RN-ORG-113`) e muda só quando mudam a lotação ou os responsáveis |
| Alteração do e-mail | O novo e-mail passa a valer no login ou na renovação seguintes, conforme o [ADR-025](../../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md) |

> Fonte: decisão tomada pelo agente de IA em 2026-11-05, por instrução de Guilherme Fischer, registrada na [TASK-DOC-072](../../../09-tasks/documentacao/task-doc-072-decidir-a-edicao-e-a-reativacao-de-usuario.md). Opções consideradas: (a) a edição de outro usuário não altera lotação (propriedade, setor e cargo), situação nem gestor, que mudam pela transferência ([FEAT-USER-005](feat-user-005-transferencia-de-usuario.md)), pela inativação ([FEAT-USER-006](feat-user-006-inativacao-de-usuario.md)) e pela estrutura (`RN-ORG-113`); (b) a edição altera esses dados. Escolhida: (a). Motivo: confirma o [ADR-016](../../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md), a linha acima desta tabela a `RN-ORG-113` das [Regras de negócio de Estrutura Organizacional](../../estrutura-organizacional/regras-de-negocio.md) (status: em revisão) e o `getUser` do [Contrato OpenAPI de Usuários](../../../04-contratos/openapi/usuarios.openapi.yaml), que deriva o gestor da estrutura no momento da consulta, já seguidos pelos frames USR 05 e USR 05.1, sem criar operação, permissão ou campo. Os demais dados da edição dependem das decisões pendentes abaixo.

## Regras relacionadas

| Regra | Aplicação nesta feature |
| --- | --- |
| ADR-016 | Lotação e situação não mudam por edição genérica: usam a [FEAT-USER-005](feat-user-005-transferencia-de-usuario.md) e a [FEAT-USER-006](feat-user-006-inativacao-de-usuario.md) |
| ` | Situação atual primeiro, histórico separado e inativos por filtro, conforme as [Regras de negócio de Estrutura Organizacional](../../estrutura-organizacional/regras-de-negocio.md) (status: em revisão) |

## Estados e validações

| Elemento | Comportamento |
| --- | --- |
| Estados da tela | Carregando, lista vazia, nenhum resultado, erro, sem permissão e alteração salva, conforme a seção 17 do Mapa do Módulo (status: em revisão) |

## Critérios de aceite

- [ ] A lista mostra os usuários ativos e só mostra inativos com o filtro de situação.
- [ ] O detalhe mostra dados cadastrais, situação, vínculo oficial, gestor e perfis.
- [ ] A edição de um dado cadastral é salva e fica registrada no histórico, com valor anterior e novo.
- [ ] A edição não permite alterar lotação nem situação.
- [ ] Um colaborador fora do escopo não consegue abrir o usuário.

## Referências

- [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md)
- [ADR-025 — Dados de usuário na autenticação](../../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md)
- [Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../../../05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md), seções 6.5, 11.3, 16 e 17 (status: em revisão)
- [TASK-DOC-072 — Decidir a edição de usuário por terceiros e a reativação](../../../09-tasks/documentacao/task-doc-072-decidir-a-edicao-e-a-reativacao-de-usuario.md)

## Pendências

> **PENDENTE:** decidir se a edição de outro usuário entra no MVP ou fica no recorte `posterior`, conforme a [TASK-DOC-072](../../../09-tasks/documentacao/task-doc-072-decidir-a-edicao-e-a-reativacao-de-usuario.md). A [Especificação de UX/UI — Usuários](../../../05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md) (seções 1, 4.2 e 10) a coloca no recorte `posterior`, e o [Contrato OpenAPI de Usuários](../../../04-contratos/openapi/usuarios.openapi.yaml) não tem a operação, mas `updateMyProfile` e `User.admissionDate` remetem a correção de dados a esta feature. Pergunta 1, da rodada 1, da [página de decisões da TASK-DOC-072](https://claude.ai/artifact/B4LxYdb46xGL9Ey9u9di8r). Responsável: Eduardo Kipper.

> **PENDENTE:** se a edição entrar no MVP, definir a permissão e o alcance de quem edita, os dados de contato e de nome editáveis, a regra de correção do CPF, da data de admissão e do e-mail (inclusive o efeito na Auth API), o controle de concorrência e o registro do valor anterior e novo na auditoria sem dados pessoais em texto claro. Perguntas 5 a 8 e 11, da rodada 2, da [página de decisões da TASK-DOC-072](https://claude.ai/artifact/B4LxYdb46xGL9Ey9u9di8r). Responsável: Eduardo Kipper.

> **PENDENTE:** definir se o CPF mascarado da edição é produzido pelo servidor ou pelo aplicativo, com a avaliação de LGPD citada, e quem faz essa avaliação. Perguntas 3 (rodada 1) e 9 (rodada 2) da [página de decisões da TASK-DOC-072](https://claude.ai/artifact/B4LxYdb46xGL9Ey9u9di8r). Responsável: Eduardo Kipper.

> **PENDENTE:** definir o escopo de cada perfil na consulta. A Matriz de permissões marca as consultas como condicionais, com a observação "Definir escopo da consulta".
