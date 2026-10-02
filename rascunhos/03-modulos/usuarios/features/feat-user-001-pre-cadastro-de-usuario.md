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

Permitir iniciar o cadastro de uma pessoa com os dados mínimos que a identificam e permitem contatá-la, antes do cadastro completo.

## Atores

- Gestor ou gerente da unidade, que inicia o pré-cadastro, conforme a seção 14 do Mapa do Módulo (status: em revisão).
- Recursos Humanos e Administrador.

## Pré-condições

- O colaborador está autenticado e tem permissão para criar pré-cadastros.

## Fluxo principal

1. O colaborador informa o nome da pessoa, uma breve descrição dela, o telefone, o e-mail e, se tiver, o CPF.
2. O sistema valida os dados obrigatórios.
3. O pré-cadastro é registrado, e o registro fica no histórico.
4. O pré-cadastro segue para o cadastro completo, na [FEAT-USER-002 — Cadastro de usuário com documentos](feat-user-002-cadastro-de-usuario-com-documentos.md).

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| Nome ou descrição ausentes | O pré-cadastro não é registrado, e o colaborador vê o campo a corrigir |
| CPF não informado | O pré-cadastro é registrado normalmente |
| CPF informado em formato inválido | Ver pendência |
| E-mail ou CPF já usados por outro usuário ou pré-cadastro | Ver pendência |

## Regras relacionadas

| Regra | Aplicação nesta feature |
| --- | --- |
| Decisão de Eduardo Kipper, 2026-10-02 | O pré-cadastro contém nome, breve descrição da pessoa e CPF opcional |
| Lista de funcionalidades de 2026-10-02 | O pré-cadastro contém telefone e e-mail |

## Estados e validações

| Campo | Obrigatoriedade | Fonte |
| --- | --- | --- |
| Nome | Obrigatório | Decisão de Eduardo Kipper, 2026-10-02 |
| Breve descrição da pessoa | Obrigatório | Decisão de Eduardo Kipper, 2026-10-02 |
| CPF | Opcional | Decisão de Eduardo Kipper, 2026-10-02 |
| Telefone | Ver pendência | Lista de funcionalidades de 2026-10-02 |
| E-mail | Ver pendência | Lista de funcionalidades de 2026-10-02 |

## Critérios de aceite

- [ ] Um pré-cadastro com nome e breve descrição é registrado.
- [ ] Um pré-cadastro sem CPF é registrado.
- [ ] Um pré-cadastro com CPF guarda o CPF informado.
- [ ] Um pré-cadastro sem nome ou sem descrição não é registrado, e o campo ausente é indicado.
- [ ] O registro do pré-cadastro aparece no histórico, com responsável e data.

## Referências

- [Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../../../05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md), seções 6.5, 7, 9.1, 11.1 e 14 (status: em revisão)
- [Modelo de Dados Conceitual Inicial](../../../02-arquitetura/diagramas/modelo-de-dados-conceitual-inicial.md), seções 6.1 e 6.2 (status: em revisão)
- [Regras de negócio de Estrutura Organizacional](../../estrutura-organizacional/regras-de-negocio.md), `RB-GCA-085-C`, `RB-GCA-089-C`, `RB-GCA-090-B` e `RB-GCA-095-D` (status: em revisão)
- [TASK-DOC-032 — Definir as funcionalidades de Usuários, Estrutura Organizacional e Arquivos, incluindo a busca](../../../09-tasks/documentacao/task-doc-032-definir-funcionalidades-de-usuarios-estrutura-e-arquivos.md)

## Pendências

> **PENDENTE:** definir se telefone e e-mail são obrigatórios no pré-cadastro.

> **PENDENTE:** definir a validação do CPF quando informado, como formato e dígitos verificadores, e se o CPF precisa ser único entre usuários e pré-cadastros. Também falta definir o tratamento de e-mail duplicado, porque `RN-AUTH-02` está pendente.

> **PENDENTE:** confirmar se o pré-cadastro indica propriedade, setor e cargo, como prevê a seção 9.1 do Mapa do Módulo. As regras `RB-GCA-085-C`, `RB-GCA-089-C`, `RB-GCA-090-B` e `RB-GCA-095-D`, que bloqueiam inativações por pré-cadastros em andamento, pressupõem essa indicação.

> **PENDENTE:** definir as etapas do pré-cadastro. O Mapa do Módulo prevê rascunho, envio ao RH, análise, devolução para ajuste, aprovação e reprovação; a lista de funcionalidades de 2026-10-02 não traz a aprovação pelo RH. É o conflito C2 do inventário da TASK-DOC-032.

> **PENDENTE:** o CPF é dado pessoal. Definir quem pode vê-lo e o tratamento exigido pela LGPD.

> **PENDENTE:** o contrato do Serviço de Usuários não existe. Ele é tratado na [TASK-DOC-030](../../../09-tasks/documentacao/task-doc-030-elaborar-contrato-openapi-de-usuarios.md).
