---
tipo: feature
status: obsoleto
identificador: FEAT-USER-001
modulo: usuarios
area: produto
atualizado_em: 2026-10-06
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-06
tags:
  - tipo/feature
  - status/obsoleto
  - modulo/usuarios
  - area/produto
---

# FEAT-USER-001 — Pré-cadastro de usuário

> **Obsoleta desde 2026-10-06.** O pré-cadastro enviado ao RH foi substituído pelo cadastro por convite, conforme a [TASK-DOC-041](../../../09-tasks/documentacao/task-doc-041-atualizar-acervo-para-cadastro-por-convite.md). Consulte a [FEAT-USER-012 — Convite de funcionário](feat-user-012-convite-de-funcionario.md). Este documento é mantido apenas por histórico.

## Objetivo

Permitir que o gerente envie ao RH o pré-cadastro de uma pessoa, com os dados mínimos que a identificam e permitem contatá-la, e que o RH acompanhe os pré-cadastros recebidos até fazer o cadastro completo.

## Atores

- Gerente da unidade, que envia o pré-cadastro.
- Recursos Humanos, que analisa o pré-cadastro, solicita os dados cadastrais ao candidato e faz o cadastro.

## Pré-condições

- O colaborador está autenticado e tem permissão para criar pré-cadastros.

## Fluxo principal

1. O gerente informa o nome da pessoa, uma breve descrição dela, o telefone, o e-mail e, se tiver, o CPF, e envia o pré-cadastro ao RH.
2. O sistema valida os dados obrigatórios e registra o pré-cadastro, com o gerente que o enviou e a data.
3. O RH consulta os pré-cadastros recebidos e abre o detalhe de um deles.
4. O RH solicita ao candidato os dados cadastrais.
5. Com os dados recebidos, o RH faz o cadastro completo a partir do pré-cadastro, na [FEAT-USER-002 — Cadastro de usuário com documentos](feat-user-002-cadastro-de-usuario-com-documentos.md).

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
| Decisão de Eduardo Kipper, 2026-10-03 | O gerente envia o pré-cadastro; o RH o analisa, solicita os dados cadastrais ao candidato e faz o cadastro. Não há aprovação, devolução nem reprovação do pré-cadastro |

## Estados e validações

| Campo | Obrigatoriedade | Fonte |
| --- | --- | --- |
| Nome | Obrigatório | Decisão de Eduardo Kipper, 2026-10-02 |
| Breve descrição da pessoa | Obrigatório | Decisão de Eduardo Kipper, 2026-10-02 |
| CPF | Opcional | Decisão de Eduardo Kipper, 2026-10-02 |
| Telefone | Ver pendência | Lista de funcionalidades de 2026-10-02 |
| E-mail | Ver pendência | Lista de funcionalidades de 2026-10-02 |

## Critérios de aceite

- [ ] Um pré-cadastro com nome e breve descrição, enviado pelo gerente, é registrado com o gerente e a data do envio.
- [ ] O RH vê, na lista de pré-cadastros recebidos, o pré-cadastro enviado pelo gerente.
- [ ] O RH abre o detalhe do pré-cadastro e inicia o cadastro completo a partir dele, com os dados do pré-cadastro preenchidos.
- [ ] Um pré-cadastro sem CPF é registrado.
- [ ] Um pré-cadastro com CPF guarda o CPF informado.
- [ ] Um pré-cadastro sem nome ou sem descrição não é registrado, e o campo ausente é indicado.
- [ ] O registro do pré-cadastro aparece no histórico, com responsável e data.

## Referências

- [Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../../../05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md), seções 6.5, 7, 9.1, 11.1 e 14 (status: em revisão)
- [Modelo de Dados Conceitual Inicial](../../../02-arquitetura/diagramas/modelo-de-dados-conceitual-inicial.md), seções 6.1 e 6.2 (status: em revisão)
- [Regras de negócio de Estrutura Organizacional](../../estrutura-organizacional/regras-de-negocio.md), `RN-ORG-16`, `RN-ORG-58`, `RN-ORG-63` e `RN-ORG-100` (status: em revisão)
- [TASK-DOC-032 — Definir as funcionalidades de Usuários, Estrutura Organizacional e Arquivos, incluindo a busca](../../../09-tasks/documentacao/task-doc-032-definir-funcionalidades-de-usuarios-estrutura-e-arquivos.md)

## Pendências

> **PENDENTE:** definir se telefone e e-mail são obrigatórios no pré-cadastro.

> **PENDENTE:** definir a validação do CPF quando informado, como formato e dígitos verificadores, e se o CPF precisa ser único entre usuários e pré-cadastros. Também falta definir o tratamento de e-mail duplicado, porque `RN-AUTH-02` está pendente.

> **PENDENTE:** confirmar se o pré-cadastro indica propriedade, setor e cargo, como prevê a seção 9.1 do Mapa do Módulo. As regras `RN-ORG-16`, `RN-ORG-58`, `RN-ORG-63` e `RN-ORG-100`, que bloqueiam inativações por pré-cadastros em andamento, pressupõem essa indicação.

> **PENDENTE:** definir como o RH solicita os dados cadastrais ao candidato: pelo próprio SURA, por e-mail, por telefone ou fora do sistema.

> **PENDENTE:** definir as situações do pré-cadastro, como recebido, aguardando dados do candidato e cadastrado, e se um pré-cadastro pode ser cancelado.

> **PENDENTE:** o CPF é dado pessoal. Definir quem pode vê-lo e o tratamento exigido pela LGPD.

> **PENDENTE:** o contrato do Serviço de Usuários não existe. Ele é tratado na [TASK-DOC-030](../../../09-tasks/documentacao/task-doc-030-elaborar-contrato-openapi-de-usuarios.md).
