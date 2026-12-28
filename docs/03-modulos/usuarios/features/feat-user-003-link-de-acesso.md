---
tipo: feature
status: obsoleto
identificador: FEAT-USER-003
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

# FEAT-USER-003 — Link de acesso para o novo usuário

> **Obsoleta desde 2026-10-06.** A liberação de acesso pelo RH foi substituída pelo cadastro por convite, conforme a [TASK-DOC-041](../../../09-tasks/documentacao/task-doc-041-atualizar-acervo-para-cadastro-por-convite.md). O envio do acesso está na [FEAT-USER-012 — Convite de funcionário](feat-user-012-convite-de-funcionario.md), e o primeiro acesso na [FEAT-AUTH-009 — Primeiro acesso com senha temporária](../../autenticacao-e-acessos/features/feat-auth-009-primeiro-acesso-com-senha-temporaria.md). Este documento é mantido apenas por histórico.

## Objetivo

Enviar ao novo usuário um acesso temporário ao SURA e o link para baixar o aplicativo, para que ele faça o primeiro acesso.

## Atores

- Recursos Humanos ou Administrador, que liberam o acesso.
- Novo usuário, que recebe o link.
- Autenticação e Acessos, que guarda a credencial, conforme o [ADR-025](../../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md).

## Pré-condições

- O cadastro do usuário foi concluído, conforme a [FEAT-USER-002 — Cadastro de usuário com documentos](feat-user-002-cadastro-de-usuario-com-documentos.md).

## Fluxo principal

1. O colaborador libera o acesso do usuário.
2. O sistema gera um acesso temporário.
3. O usuário recebe o acesso temporário e o link para baixar o aplicativo.
4. O usuário faz o primeiro acesso com o acesso temporário.

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| Acesso temporário expirado | Ver pendência |
| Usuário com situação que impede o acesso | O login é recusado, conforme `RN-AUTH-01` |
| Falha no envio | Ver pendência |

## Regras relacionadas

| Regra | Aplicação nesta feature |
| --- | --- |
| `RN-AUTH-01` | O login exige situação compatível do usuário, conforme as [Regras de negócio de Autenticação e Acessos](../../autenticacao-e-acessos/regras-de-negocio.md) |
| ADR-025 | A senha é guardada e verificada só pela Auth API; o Serviço de Usuários não a recebe |
| ADR-014 | A recuperação de senha usa código por e-mail; SMS está fora do escopo |

## Estados e validações

| Elemento | Comportamento |
| --- | --- |
| Credencial | Guardada só na Auth API |

## Critérios de aceite

- [ ] Ao liberar o acesso, o usuário recebe o acesso temporário e o link de download do aplicativo.
- [ ] O usuário consegue fazer o primeiro acesso com o acesso temporário.
- [ ] O Serviço de Usuários não guarda nem recebe a senha do usuário.

## Referências

- [ADR-025 — Dados de usuário na autenticação](../../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md)
- [ADR-014 — Recuperação de senha com código de seis dígitos](../../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md)
- [Regras de negócio de Autenticação e Acessos](../../autenticacao-e-acessos/regras-de-negocio.md), `RN-AUTH-01`
- [TASK-DOC-032 — Definir as funcionalidades de Usuários, Estrutura Organizacional e Arquivos, incluindo a busca](../../../09-tasks/documentacao/task-doc-032-definir-funcionalidades-de-usuarios-estrutura-e-arquivos.md), item "Enviar link de acesso"

## Pendências

> **PENDENTE:** nenhuma fonte trata de acesso temporário, primeiro acesso ou envio do link do aplicativo. Precisam ser definidos o canal de envio, a validade do acesso temporário, a troca obrigatória de senha no primeiro acesso e o reenvio.

> **PENDENTE:** definir o módulo dono. A credencial é da Auth API pelo ADR-025, mas o envio parte do cadastro de usuário, e o ADR-025 só prevê consultas e revogação entre os dois serviços.

> **PENDENTE:** a entrega de 23/10/2026 é no ambiente local; um envio por e-mail ou mensagem precisaria de mock, conforme a [TASK-INFRA-007](../../../09-tasks/infraestrutura/task-infra-007-definir-o-servico-de-envio-de-e-mail.md), que ainda escolhe o serviço de e-mail.
