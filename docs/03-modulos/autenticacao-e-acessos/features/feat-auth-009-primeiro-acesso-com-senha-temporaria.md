---
tipo: feature
status: aprovado
identificador: FEAT-AUTH-009
modulo: autenticacao-e-acessos
area: produto
atualizado_em: 2026-10-07
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-07
tags:
  - tipo/feature
  - status/aprovado
  - modulo/autenticacao-e-acessos
  - area/produto
---

# FEAT-AUTH-009 — Primeiro acesso com senha temporária

## Objetivo

Permitir que o funcionário convidado entre no aplicativo pela primeira vez com a senha temporária recebida por e-mail e troque essa senha por uma senha própria antes de usar qualquer outra função.

## Atores

- Convidado, que faz o primeiro acesso.
- Autenticação e Acessos, que verifica a senha temporária e exige a troca, conforme o [ADR-026](../../../02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md).
- Serviço de Usuários, que informa a situação do usuário, conforme o [ADR-025](../../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md).

## Pré-condições

- O convite foi enviado, conforme a [FEAT-USER-012 — Convite de funcionário](../../usuarios/features/feat-user-012-convite-de-funcionario.md).
- O usuário está na situação convidado, e a senha temporária está dentro da validade de 24 horas.

## Fluxo principal

1. O convidado instala o aplicativo pelo link recebido e abre a tela de login.
2. O convidado informa o e-mail e a senha temporária.
3. O sistema verifica a senha, a validade e a situação do usuário e abre uma sessão restrita.
4. O aplicativo informa que a troca de senha é obrigatória e abre a tela de troca de senha com o painel da política de senha, a mesma da TASK-AUTH-020 e da TASK-AUTH-033.
5. O convidado informa a nova senha e a confirmação. A senha temporária usada no login vale como senha atual.
6. O sistema aplica a política de senha do [ADR-006](../../../02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md) e grava a nova senha.
7. A senha temporária deixa de valer, a sessão deixa de ser restrita e as demais sessões abertas com a senha temporária são encerradas.
8. O aplicativo segue para o autocadastro, conforme a [FEAT-USER-013 — Autocadastro no primeiro acesso](../../usuarios/features/feat-user-013-autocadastro-no-primeiro-acesso.md).

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| Senha temporária incorreta | O login é recusado com a mesma resposta de credencial inválida da [FEAT-AUTH-001](feat-auth-001-login-por-email-e-senha.md) |
| Senha temporária correta, mas vencida | O login é recusado com uma mensagem própria, que orienta a pedir um novo convite ao gestor ou a quem cuidou da contratação. Como só aparece com a senha correta, não revela o convite a quem não o recebeu. Decisão de Eduardo Kipper de 2026-10-07 |
| Convite cancelado | O login é recusado com a resposta de credencial inválida |
| O aplicativo fecha antes da troca | O convidado faz login de novo com a mesma senha temporária, enquanto ela estiver válida |
| Tentativa de usar outra função antes da troca | A ação é negada, e o aplicativo volta à troca de senha; só trocar a senha, consultar o próprio usuário e sair são permitidos |
| Nova senha fora da política | A troca não é concluída, e o painel indica os requisitos não atendidos |
| Nova senha diferente da confirmação | A troca não é concluída, e o campo de confirmação é indicado |
| Nova senha igual à senha temporária | A troca não é concluída, e o campo da nova senha é indicado (`RN-AUTH-40`). Decisão de Eduardo Kipper de 2026-10-07 |
| Limite de requisições excedido | Bloqueio temporário, conforme a [FEAT-AUTH-007](feat-auth-007-limite-de-requisicoes-nas-rotas-de-autenticacao.md) |
| Serviço de Usuários indisponível | O login é negado, conforme o ADR-025 |

## Regras relacionadas

| Regra | Aplicação nesta feature |
| --- | --- |
| `RN-AUTH-01` | As situações convidado e cadastro pendente permitem iniciar sessão, conforme o ADR-026 |
| `RF-AUTH-24` | A troca reutiliza a alteração de senha do usuário autenticado |
| ADR-006 | Política de senha aplicada à nova senha |
| ADR-026 | Sessão restrita, validade de 24 horas e invalidação da senha temporária após a troca |

## Estados e validações

| Elemento | Comportamento |
| --- | --- |
| Senha temporária | Válida por 24 horas; pode ser usada em mais de um login até a primeira troca; deixa de valer depois da troca, do reenvio ou do cancelamento |
| Sessão restrita | Só permite trocar a senha, consultar o próprio usuário e sair |
| Nova senha | Segue a política do ADR-006 |
| Situação do usuário | Continua convidado até a troca; passa a cadastro pendente na primeira requisição ao Serviço de Usuários depois da troca, conforme o ADR-026 |

## Critérios de aceite

- [ ] O login com e-mail e senha temporária válidos abre uma sessão e informa que a troca de senha é obrigatória.
- [ ] Antes da troca, qualquer função além de trocar a senha, consultar o próprio usuário e sair é negada.
- [ ] A troca com uma nova senha que atende à política conclui o primeiro acesso, e a senha temporária deixa de funcionar.
- [ ] Uma nova senha fora da política é recusada, e o painel indica os requisitos não atendidos.
- [ ] O login com a senha temporária correta, mas vencida, é recusado com a mensagem que orienta a pedir o reenvio do convite.
- [ ] Uma nova senha igual à senha temporária é recusada.
- [ ] O login com a senha temporária de um convite cancelado é recusado.
- [ ] Dentro das 24 horas e antes da troca, a mesma senha temporária permite um novo login.
- [ ] A senha temporária nunca aparece em resposta, log ou evento de auditoria.
- [ ] O login com a senha temporária e a troca obrigatória geram eventos de auditoria.

## Referências

- [ADR-026 — Convite e credencial temporária](../../../02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md) (status: Proposto)
- [ADR-006 — Proteção e armazenamento de senhas](../../../02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md)
- [ADR-025 — Dados de usuário na autenticação](../../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md)
- [Contrato OpenAPI de Autenticação e Acessos](../../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), operações `login` e `changePassword`
- [Regras de negócio de Autenticação e Acessos](../regras-de-negocio.md), `RN-AUTH-01`
- [TASK-AUTH-032 — Implementar a alteração de senha autenticada](../../../09-tasks/backend/task-auth-032-alterar-senha-autenticada.md)

## Pendências

Nenhuma pendência registrada. O campo `passwordChangeRequired` e os códigos `AUTH_PASSWORD_CHANGE_REQUIRED` e `AUTH_TEMPORARY_PASSWORD_EXPIRED` ficam no contrato de Autenticação e Acessos, conforme o ADR-026.
