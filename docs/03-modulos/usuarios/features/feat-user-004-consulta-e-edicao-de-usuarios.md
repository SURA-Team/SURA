---
tipo: feature
status: aprovado
identificador: FEAT-USER-004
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
| Alteração do e-mail | O novo e-mail passa a valer no login ou na renovação seguintes, conforme o [ADR-025](../../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md) |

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

## Pendências

> **PENDENTE:** definir quais campos são editáveis e por quem.

> **PENDENTE:** definir o escopo de cada perfil na consulta. A Matriz de permissões marca as consultas como condicionais, com a observação "Definir escopo da consulta".
