---
tipo: feature
status: rascunho
identificador: FEAT-USER-001
modulo: usuarios
area: produto
atualizado_em: 2026-10-02
aprovado_por:
aprovado_em:
tags:
  - tipo/feature
  - status/rascunho
  - modulo/usuarios
  - area/produto
---

# FEAT-USER-001 — Pré-cadastro de usuário

## Objetivo

Permitir iniciar o cadastro de uma pessoa com os dados mínimos de contato, telefone e e-mail, antes do cadastro completo.

## Atores

- Gestor ou gerente da unidade, que inicia o pré-cadastro, conforme a seção 14 do Mapa do Módulo (status: em revisão).
- Recursos Humanos e Administrador.

## Pré-condições

- O colaborador está autenticado e tem permissão para criar pré-cadastros.

## Fluxo principal

1. O colaborador informa o nome, o telefone e o e-mail da pessoa e a propriedade, o setor e o cargo indicados.
2. O sistema valida os dados obrigatórios e a unicidade do e-mail.
3. O pré-cadastro é registrado, e o registro fica no histórico.
4. O pré-cadastro segue para o cadastro completo, na [FEAT-USER-002 — Cadastro de usuário com documentos](feat-user-002-cadastro-de-usuario-com-documentos.md).

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| E-mail já usado por outro usuário ou pré-cadastro | Ver pendência |
| Campo obrigatório ausente | O pré-cadastro não é registrado, e o colaborador vê o campo a corrigir |
| Propriedade, setor ou cargo inativos | Não aparecem para seleção |

## Regras relacionadas

| Regra | Aplicação nesta feature |
| --- | --- |
| `RB-GCA-085-C`, `RB-GCA-089-C`, `RB-GCA-090-B` e `RB-GCA-095-D` | Pré-cadastros em andamento bloqueiam a inativação de propriedade, setor e cargo, conforme as [Regras de negócio de Estrutura Organizacional](../../estrutura-organizacional/regras-de-negocio.md) (status: em revisão) |
| `RB-GCA-099-D` | Setor e cargo indicados precisam estar ativos e compatíveis |

## Estados e validações

| Elemento | Comportamento |
| --- | --- |
| Dados mínimos | Nome, telefone e e-mail, conforme a lista de funcionalidades de 2026-10-02 |
| Lotação indicada | Propriedade, setor e cargo, conforme a seção 9.1 do Mapa do Módulo (status: em revisão) |

## Critérios de aceite

- [ ] Um pré-cadastro com nome, telefone, e-mail e lotação válidos é registrado.
- [ ] Um pré-cadastro sem campo obrigatório não é registrado, e o campo é indicado.
- [ ] Propriedade, setor e cargo inativos não aparecem para seleção.
- [ ] O registro do pré-cadastro aparece no histórico, com responsável e data.

## Referências

- [Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../../../05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md), seções 6.5, 7, 9.1, 11.1 e 14 (status: em revisão)
- [Modelo de Dados Conceitual Inicial](../../../02-arquitetura/diagramas/modelo-de-dados-conceitual-inicial.md), seções 6.1 e 6.2 (status: em revisão)
- [TASK-DOC-032 — Definir as funcionalidades de Usuários, Estrutura Organizacional e Arquivos, incluindo a busca](../../../09-tasks/documentacao/task-doc-032-definir-funcionalidades-de-usuarios-estrutura-e-arquivos.md)

## Pendências

> **PENDENTE:** definir as etapas do pré-cadastro. O Mapa do Módulo prevê rascunho, envio ao RH, análise, devolução para ajuste, aprovação e reprovação; a lista de funcionalidades de 2026-10-02 não traz a aprovação pelo RH. É o conflito C2 do inventário da TASK-DOC-032.

> **PENDENTE:** definir os campos obrigatórios do pré-cadastro. O telefone não aparece em nenhuma fonte além da lista de 2026-10-02.

> **PENDENTE:** definir o tratamento de e-mail duplicado. `RN-AUTH-02` está pendente.

> **PENDENTE:** o contrato do Serviço de Usuários não existe. Ele é tratado na [TASK-DOC-030](../../../09-tasks/documentacao/task-doc-030-elaborar-contrato-openapi-de-usuarios.md).
