---
tipo: feature
status: aprovado
identificador: FEAT-USER-012
modulo: usuarios
area: produto
atualizado_em: 2026-12-15
tags:
  - tipo/feature
  - status/aprovado
  - modulo/usuarios
  - area/produto
---

# FEAT-USER-012 — Convite de funcionário

## Objetivo

Permitir que quem tem a permissão de convite cadastre um novo funcionário enviando um convite pelo aplicativo, sem participação do RH. O convite define o vínculo oficial e a data de admissão, e o próprio funcionário completa os dados pessoais depois do primeiro acesso.

Esta feature substitui, junto com a [FEAT-USER-013](feat-user-013-autocadastro-no-primeiro-acesso.md) e a [FEAT-AUTH-009](../../autenticacao-e-acessos/features/feat-auth-009-primeiro-acesso-com-senha-temporaria.md), a [FEAT-USER-001](feat-user-001-pre-cadastro-de-usuario.md), a [FEAT-USER-002](feat-user-002-cadastro-de-usuario-com-documentos.md) e a [FEAT-USER-003](feat-user-003-link-de-acesso.md), conforme a decisão do Tech Lead de 2026-10-06 registrada na [TASK-DOC-041](../../../09-tasks/documentacao/task-doc-041-atualizar-acervo-para-cadastro-por-convite.md).

## Atores

- Colaborador com a permissão de convite, que envia, acompanha, reenvia e cancela o convite. Exemplos: gerente de hotel, gerente de setor da sede, direção e administrador, conforme os perfis configurados. Não existem perfis padrão além do `admin`.
- Convidado, que recebe os e-mails.
- Autenticação e Acessos, que gera a senha temporária e envia o e-mail de primeiro acesso, conforme o [ADR-026](../../../02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md).
- Estrutura Organizacional, que fornece propriedades, setores e cargos.

## Pré-condições

- O colaborador está autenticado e tem a permissão de convite.
- A propriedade, o setor e o cargo escolhidos estão ativos e são compatíveis entre si.

## Fluxo principal

1. O colaborador abre o convite de funcionário.
2. O sistema apresenta propriedade, setor e cargo limitados ao escopo da permissão do colaborador. O que o escopo fixa aparece preenchido e travado. Por exemplo, o gerente de hotel tem a propriedade fixa e escolhe setor e cargo; o gerente de um setor da sede tem a propriedade e o setor fixos e escolhe o cargo.
3. O colaborador informa o e-mail, a propriedade, o setor, o cargo e a data de admissão.
4. Quando o ano da data de admissão é diferente do ano atual, o sistema mostra um aviso simples com o ano selecionado, por exemplo "O ano selecionado é 2026. Confirmar?", e só segue depois da confirmação.
5. O sistema valida os dados, registra o usuário com a situação **convidado** e registra o convite com quem convidou e a data.
6. O convidado recebe dois e-mails: um com o link de download do aplicativo e outro de primeiro acesso, com a senha temporária válida por 24 horas.
7. O convite aparece na lista de convites pendentes de quem convidou.
8. O envio fica registrado no histórico do usuário.

Depois disso, o convidado faz o primeiro acesso pela [FEAT-AUTH-009](../../autenticacao-e-acessos/features/feat-auth-009-primeiro-acesso-com-senha-temporaria.md) e completa os dados pela [FEAT-USER-013](feat-user-013-autocadastro-no-primeiro-acesso.md).

### Reenvio

1. Quem convidou abre um convite com a situação convidado ou convite expirado e pede o reenvio.
2. O sistema invalida a senha temporária anterior, gera uma nova, válida por 24 horas, e reenvia os dois e-mails.
3. O reenvio fica registrado no histórico.

### Cancelamento

1. Quem convidou abre um convite com a situação convidado ou convite expirado e pede o cancelamento.
2. O sistema invalida a senha temporária, encerra as sessões abertas com ela e registra a situação **convite cancelado**.
3. O cancelamento fica registrado no histórico.

O cancelamento do convite expirado permite encerrá-lo e convidar de novo com outros dados, sem reenviar um convite com dados errados. Decisão do Tech Lead de 2026-10-08.

### Novo convite para um e-mail cancelado

1. Quem tem a permissão de convite envia um novo convite para o e-mail de um convite cancelado, pelo fluxo principal.
2. O sistema reaproveita o mesmo usuário: ele volta à situação **convidado**, com o novo vínculo oficial e a nova data de admissão, e o e-mail continua único (`RN-AUTH-02`).
3. Os dois e-mails são enviados, com uma nova senha temporária válida por 24 horas.
4. O novo convite fica registrado no histórico do usuário, que preserva o convite cancelado.

Um convite pode ter sido cancelado por engano ou por uma situação passageira, e o acesso pode ser liberado depois. Decisão do Tech Lead de 2026-10-08.

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| E-mail de um usuário ativo ou em cadastro pendente | O convite não é enviado, e a mensagem informa que já existe um usuário com este e-mail |
| E-mail com convite pendente | O convite não é enviado, e a mensagem informa que já existe um convite pendente e orienta a reenviá-lo |
| E-mail de um convite cancelado | O convite é aceito, e o mesmo usuário volta à situação convidado, conforme "Novo convite para um e-mail cancelado" |
| E-mail de um usuário inativo | O convite não é enviado, e a mensagem informa que o e-mail pertence a um usuário inativo. Quem tem a permissão de reativação verifica o motivo da inativação e reativa o usuário pelo fluxo próprio, e não pelo convite |
| E-mail em formato inválido | O convite não é enviado, e o campo é indicado |
| Campo obrigatório ausente | O convite não é enviado, e o campo ausente é indicado |
| Propriedade, setor ou cargo fora do escopo da permissão | O convite não é enviado |
| Setor não ativo na propriedade ou cargo que não pertence ao setor | O convite não é enviado, e o colaborador é informado da incompatibilidade |
| Data de admissão futura ou anterior a 01/01/2000 | O convite não é enviado, e o campo é indicado |
| Aviso do ano não confirmado | O convite não é enviado, e o colaborador volta a editar a data |
| Falha na emissão da senha ou no envio do e-mail | O convite não é apresentado como enviado, e o colaborador pode tentar de novo sem gerar convite duplicado, conforme o ADR-026 |
| Convite não usado em 24 horas | A situação passa a **convite expirado**, e quem convidou pode reenviá-lo |
| Reenvio ou cancelamento de convite em outra situação | A ação não é permitida |

## Regras relacionadas

| Regra | Aplicação nesta feature |
| --- | --- |
| `RN-AUTH-01` | A situação convidado permite o login com a senha temporária, conforme o ADR-026 |
| `RN-AUTH-02` | O e-mail de login é único; o convite é recusado para e-mail já usado, exceto o de um convite cancelado, que reaproveita o mesmo usuário |
| ADR-007 | A permissão de convite é própria e tem escopo de propriedade ou de setor; as travas do formulário seguem esse escopo |
| ADR-026 | Responsabilidades, senha temporária, reenvio, cancelamento e expiração |

## Estados e validações

| Campo | Obrigatoriedade | Validação |
| --- | --- | --- |
| E-mail | Obrigatório | Formato válido; não pode pertencer a um usuário nem a um convite pendente, exceto o de um convite cancelado |
| Propriedade | Obrigatória | Ativa e dentro do escopo da permissão |
| Setor | Obrigatório | Ativo na propriedade e dentro do escopo da permissão |
| Cargo | Obrigatório | Pertence ao setor |
| Data de admissão | Obrigatória | De 01/01/2000 até hoje; aviso de confirmação quando o ano é diferente do atual |

| Situação | Significado | Ações de quem convidou |
| --- | --- | --- |
| Convidado | Senha temporária enviada e ainda não usada | Reenviar ou cancelar |
| Convite expirado | Senha temporária vencida sem uso | Reenviar ou cancelar |
| Convite cancelado | Convite encerrado por quem convidou | Nenhuma; o e-mail pode receber um novo convite |
| Cadastro pendente | Senha trocada; autocadastro ainda não concluído | Nenhuma nesta feature |
| Ativo | Autocadastro concluído | Nenhuma nesta feature |

A data de admissão aparece no perfil do usuário somente para leitura. Só quem tem a permissão de editar usuários a corrige, com registro no histórico, conforme a [FEAT-USER-004](feat-user-004-consulta-e-edicao-de-usuarios.md). Por enquanto, ela é só registrada e não define o início do vínculo.

## Critérios de aceite

- [ ] Um convite com e-mail, propriedade, setor, cargo e data de admissão válidos registra o usuário com a situação convidado e envia os dois e-mails.
- [ ] O convite não pede nenhum outro dado além de e-mail, propriedade, setor, cargo e data de admissão.
- [ ] O formulário mostra travados os campos que o escopo da permissão fixa, e um convite para propriedade ou setor fora do escopo é recusado.
- [ ] Um convite com e-mail de usuário ativo, de usuário em cadastro pendente, de convite pendente ou de usuário inativo é recusado, com a mensagem correspondente a cada caso.
- [ ] Uma data de admissão futura ou anterior a 01/01/2000 é recusada.
- [ ] Uma data de admissão com ano diferente do atual exige a confirmação do aviso antes do envio.
- [ ] O reenvio invalida a senha temporária anterior e envia uma nova, válida por 24 horas.
- [ ] O cancelamento leva o convite à situação convite cancelado, e a senha temporária deixa de funcionar.
- [ ] Um convite na situação convite expirado pode ser cancelado.
- [ ] Um novo convite para o e-mail de um convite cancelado é aceito e leva o mesmo usuário à situação convidado, com o novo vínculo e a nova data de admissão.
- [ ] Um convite não usado em 24 horas passa à situação convite expirado e pode ser reenviado.
- [ ] Envio, reenvio, cancelamento e expiração ficam registrados no histórico, com responsável e data.

## Referências

- [ADR-026 — Convite e credencial temporária](../../../02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md) (status: Aceito)
- [ADR-007 — Modelo de autorização](../../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md)
- [ADR-025 — Dados de usuário na autenticação](../../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md)
- [Contrato OpenAPI de Usuários](../../../04-contratos/openapi/usuarios.openapi.yaml), operação `getInvitationOptions`: propriedades, setores e cargos no escopo da permissão de convite e o que esse escopo trava ([SPEC-019 — Opções de filtro do servidor](../../../../specs/019-opcoes-de-filtro-do-servidor/spec.md))
- [Regras de negócio de Autenticação e Acessos](../../autenticacao-e-acessos/regras-de-negocio.md), `RN-AUTH-01` e `RN-AUTH-02`
- [FEAT-USER-006 — Inativação de usuário](feat-user-006-inativacao-de-usuario.md)
- [TASK-DOC-041 — Atualizar o acervo para o cadastro de funcionários por convite](../../../09-tasks/documentacao/task-doc-041-atualizar-acervo-para-cadastro-por-convite.md)

## Pendências

> **PENDENTE:** definir o nome da permissão de convite e da permissão de reativação no contrato de Usuários, na subtask 041.4 da TASK-DOC-041.

> **PENDENTE:** especificar a reativação de usuário inativo. Nenhuma feature trata dela; a [FEAT-USER-006](feat-user-006-inativacao-de-usuario.md) cobre só a inativação. A lista restritiva, que pode impedir a reativação, também está pendente nela.

> **PENDENTE:** definir se, além de quem convidou, outros colaboradores com a permissão de convite no mesmo escopo podem ver, reenviar e cancelar o convite.

> **PENDENTE:** definir a origem do link de download do aplicativo usado no e-mail, que depende da [TASK-INFRA-012](../../../09-tasks/infraestrutura/task-infra-012-contratar-contas-das-lojas-de-aplicativo.md).
