---
tipo: ux
status: aprovado
modulo:
  - usuarios
  - autenticacao-e-acessos
area: ux-ui
atualizado_em: 2026-10-23
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-23
tags:
  - tipo/ux
  - status/aprovado
  - modulo/usuarios
  - modulo/autenticacao-e-acessos
  - area/ux-ui
---

# Conteúdo e Mensagens — E-mails do Convite

**S.U.R.A. — Usuários e Autenticação e Acessos**

> **Fontes ainda não incorporadas à `main`:** este conteúdo segue a FEAT-USER-012 e a FEAT-AUTH-009, aprovadas pelo autor no PR #43; o ADR-026, com decisão `proposto` no PR #42; a `RN-AUTH-39` e a seção 9 das mensagens de recuperação e política de senha, no PR #46. Elas só valem como decisão do projeto depois do merge e, até lá, são citadas pelo identificador, sem link.

## 1. Objetivo e escopo

Este documento define o texto do e-mail que o novo funcionário recebe quando é convidado para o SURA, conforme a decisão de Eduardo Kipper de 2026-10-06 registrada na [TASK-DOC-041](../../09-tasks/documentacao/task-doc-041-atualizar-acervo-para-cadastro-por-convite.md).

O convite tem **um único e-mail**, com a senha temporária e o link de download do aplicativo, enviado pela Autenticação e Acessos. A decisão de Eduardo Kipper de 2026-10-23, registrada na [TASK-DOC-048 — Unificar o convite em um e-mail, como no Figma](../../09-tasks/documentacao/task-doc-048-unificar-o-convite-em-um-e-mail.md), substituiu os dois e-mails da versão anterior. O mesmo e-mail é enviado de novo em cada reenvio, com a nova senha temporária (ADR-026).

### Incluído

- Assunto, texto e ações do e-mail;
- dados variáveis inseridos no e-mail;
- regras de conteúdo para proteger a senha temporária.

### Fora do escopo

- Endereço e nome do remetente, que dependem do serviço e do domínio definidos na [TASK-INFRA-007](../../09-tasks/infraestrutura/task-infra-007-definir-o-servico-de-envio-de-e-mail.md);
- layout, cores, logotipo, ordem visual dos blocos e formato HTML do e-mail, que pertencem à tela do e-mail no Figma;
- mensagens exibidas no aplicativo durante o convite, o primeiro acesso e o autocadastro;
- e-mail do código de recuperação de senha.

## 2. Princípios obrigatórios

1. A senha temporária aparece somente no e-mail do convite, e somente no bloco da senha.
2. O e-mail não informa propriedade, setor, cargo, data de admissão nem quem convidou. O convite não tem o nome do convidado, então a saudação não usa nome.
3. O texto não promete prazos além da validade de 24 horas da senha temporária.
4. Os dados variáveis são inseridos pelo sistema e nunca vêm de texto digitado por outra pessoa.
5. A senha temporária não é registrada em log, evento de auditoria ou cópia do e-mail mantida pelo SURA.

### Padrão de UX Writing

Segue o padrão do [Conteúdo e Mensagens — Recuperação e Política de Senha](mensagens-de-recuperacao-e-politica-de-senha.md): frases curtas, voz ativa, fala direta com o usuário e termos "e-mail", "senha" e "aplicativo". O ponto de exclamação fica restrito à saudação de boas-vindas e não é usado em avisos de segurança.

### Base visual

O texto parte da tela do e-mail de boas-vindas enviada pela Bianca Volpato em 2026-10-08, que reúne senha e download em uma única mensagem: [EMAIL 01 · Primeiro acesso — Senha temporária](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2145-1064) (`2145:1064`), conforme o [Inventário de wireframes](../figma/inventario-de-wireframes.md). O layout e a ordem visual dos blocos seguem o frame.

| Elemento comum | Conteúdo |
| --- | --- |
| Cabeçalho | **S.U.R.A.** · **Rede Andrade Hotéis** |
| Rodapé | **S.U.R.A. · Rede Andrade Hotéis** — **Este é um e-mail automático, por favor não responda. Em caso de dúvida, fale com o seu gestor ou com quem cuidou da sua contratação.** |

## 3. E-mail do convite

**Enviado por:** Autenticação e Acessos, na emissão e em cada reenvio da senha temporária (`issueTemporaryPassword`, ADR-026).

| Elemento | Conteúdo |
| --- | --- |
| Assunto | **Boas-vindas à Rede Andrade: seu acesso ao S.U.R.A.** |
| Título | **Olá! Boas-vindas à Rede Andrade** |
| Texto | **Criamos o seu acesso ao S.U.R.A., o sistema da Rede Andrade Hotéis que conecta as nossas equipes. Use os dados abaixo para entrar pela primeira vez.** |
| Rótulo | **E-MAIL DE ACESSO** |
| Dado | `{email}` |
| Apoio | **Use este e-mail para entrar no aplicativo.** |
| Rótulo | **SENHA TEMPORÁRIA** |
| Dado | `{senha_temporaria}` |
| Ação | **Copiar senha** (ver pendência) |
| Apoio | **Ela vale por 24 horas e só até você criar a sua própria senha no primeiro acesso.** |
| Ação | **Baixar o aplicativo** — abre `{link_de_download}` |
| Link alternativo | **O botão não funcionou? Copie e cole este link no navegador do seu celular:** `{link_de_download}` |
| Subtítulo | **Como fazer o primeiro acesso** |
| Passo 1 | **Baixe e abra o aplicativo no seu celular.** |
| Passo 2 | **Entre com o seu e-mail e a senha temporária acima.** |
| Passo 3 | **Crie a sua nova senha.** |
| Passo 4 | **Complete os seus dados e pronto — é só começar!** |
| Texto | **Se você recebeu mais de um e-mail como este, use a senha do mais recente. Se a senha vencer, peça ao seu gestor ou a quem cuidou da sua contratação para reenviar o convite.** |
| Aviso de segurança | **Por segurança, não compartilhe esta senha com ninguém. Se você não esperava este e-mail, pode ignorá-lo.** |

### Ajustes em relação à tela

| Texto da tela | Ajuste | Motivo |
| --- | --- | --- |
| Assunto | **Boas-vindas à Rede Andrade: seu acesso ao S.U.R.A.** (proposto) | Une os assuntos dos dois e-mails da versão anterior, já que o e-mail único traz a senha e o download |
| "Use o mesmo e-mail que você informou no seu cadastro." | "Use este e-mail para entrar no aplicativo." | Quem informa o e-mail é quem convida, e não o convidado (FEAT-USER-012) |
| "Ela é de uso único" | "Ela vale por 24 horas e só até você criar a sua própria senha" | A senha temporária pode ser usada em mais de um login até a troca e vale por 24 horas (`RN-AUTH-39`, ADR-026 e FEAT-AUTH-009) |
| "Crie a sua nova senha e pronto — é só começar!" | Passo 3 "Crie a sua nova senha." e passo 4 "Complete os seus dados e pronto — é só começar!" | Depois da troca, o autocadastro é obrigatório antes de usar o aplicativo (FEAT-USER-013) |
| "Em caso de dúvida, fale com o RH da sua unidade." | "fale com o seu gestor ou com quem cuidou da sua contratação" | O RH deixou de participar do cadastro (TASK-DOC-041), e a orientação segue a FEAT-AUTH-009 |
| `https://sura.redeandrade.com.br/app` | `{link_de_download}` | O link e o domínio ainda não foram definidos (TASK-INFRA-012 e TASK-INFRA-011) |

### Dados variáveis

| Variável | Origem |
| --- | --- |
| `{email}` | E-mail do convite, consultado pela Auth API no Serviço de Usuários (ADR-025) |
| `{senha_temporaria}` | Senha gerada pela Auth API no momento do envio (ADR-026) |
| `{link_de_download}` | Configuração da Auth API, igual para todos os convites (ADR-026). O valor definitivo depende da TASK-INFRA-012 |

### Justificativa das frases

| Frase | Fonte |
| --- | --- |
| Validade de 24 horas | `RN-AUTH-39`, ADR-026 e FEAT-AUTH-009 |
| "use a senha do mais recente" | O reenvio invalida a senha temporária anterior (FEAT-USER-012 e ADR-026) |
| "peça ao seu gestor ou a quem cuidou da sua contratação para reenviar o convite" | Orientação da FEAT-AUTH-009 para a senha vencida, que é pedir o reenvio do convite. A forma "peça um novo convite" foi evitada porque a FEAT-USER-012 e a `RN-AUTH-02` recusam um novo convite para e-mail com convite pendente; ver a seção 5 |

## 4. Ambiente local

No ambiente local, o e-mail do convite é capturado pelo Mailpit, pelo mesmo mecanismo do e-mail de redefinição de senha (ADR-026). O conteúdo é o mesmo dos demais ambientes.

## 5. Revisão das mensagens do primeiro acesso

A subtask 041.3 propôs as mensagens do primeiro acesso na seção 9 do Conteúdo e Mensagens — Recuperação e Política de Senha (PR #46) e deixou a validação delas para esta subtask. A revisão comparou os textos com este conteúdo e com o [Fluxo do Usuário — Convite e Primeiro Acesso](../userflows/fluxo-de-convite-e-primeiro-acesso.md).

| Mensagem da seção 9 | Resultado da revisão |
| --- | --- |
| **Sua senha temporária venceu. Peça um novo convite ao seu gestor ou a quem cuidou da sua contratação.** | Propor: **Sua senha temporária venceu. Peça ao seu gestor ou a quem cuidou da sua contratação para reenviar o convite.** Um novo convite para o mesmo e-mail é recusado enquanto o convite está pendente (`RN-AUTH-02` e FEAT-USER-012); o caminho é o reenvio |
| Troca obrigatória: a mesma tela de nova senha da redefinição, com **Crie uma nova senha**, **Escolha uma senha que você ainda não usou.** e **Criar nova senha** | Mantida |
| **Escolha uma senha diferente da senha temporária.** (`RN-AUTH-40`) | Mantida |
| **Troque sua senha para continuar.** (`AUTH_PASSWORD_CHANGE_REQUIRED`) | Mantida |
| Senha incorreta e convite cancelado usam a mensagem neutra da seção 3.1 | Mantida |

A alteração proposta precisa ser aplicada na seção 9, na branch do PR #46, e no exemplo de `AUTH_TEMPORARY_PASSWORD_EXPIRED` do contrato de Autenticação e Acessos.

## Referências

- [TASK-DOC-041 — Atualizar o acervo para o cadastro de funcionários por convite](../../09-tasks/documentacao/task-doc-041-atualizar-acervo-para-cadastro-por-convite.md), task aprovada que solicita este conteúdo;
- [TASK-DOC-048 — Unificar o convite em um e-mail, como no Figma](../../09-tasks/documentacao/task-doc-048-unificar-o-convite-em-um-e-mail.md), que unificou os dois e-mails;
- FEAT-USER-012 — Convite de funcionário e FEAT-AUTH-009 — Primeiro acesso com senha temporária, aprovadas pelo autor no PR #43, ainda não incorporado à `main`;
- ADR-026 — Convite e credencial temporária, com decisão `proposto` no PR #42, ainda não incorporado à `main`;
- [ADR-025 — Dados de usuário na autenticação](../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md);
- [Fluxo do Usuário — Convite e Primeiro Acesso](../userflows/fluxo-de-convite-e-primeiro-acesso.md);
- [Conteúdo e Mensagens — Recuperação e Política de Senha](mensagens-de-recuperacao-e-politica-de-senha.md);
- [Inventário de wireframes](../figma/inventario-de-wireframes.md), frame `EMAIL 01 · Primeiro acesso — Senha temporária`;
- [TASK-INFRA-007 — Definir e contratar o serviço de envio de e-mail](../../09-tasks/infraestrutura/task-infra-007-definir-o-servico-de-envio-de-e-mail.md);
- [TASK-INFRA-012 — Contratar as contas de desenvolvedor das lojas de aplicativo](../../09-tasks/infraestrutura/task-infra-012-contratar-contas-das-lojas-de-aplicativo.md).

## Pendências

> **PENDENTE:** definir o valor do `{link_de_download}`, que fica na configuração da Auth API. A TASK-INFRA-012 ainda não escolheu entre distribuição pública e restrita, e com distribuição restrita o link pode não ser público. Também falta definir se há um link para iOS e outro para Android, ou um link único.

> **PENDENTE:** validar com UX/UI o assunto proposto para o e-mail único.

> **PENDENTE:** validar a ação **Copiar senha**. Os aplicativos de e-mail em geral não executam scripts, então o botão pode não funcionar. Uma alternativa é deixar a senha em texto selecionável.

> **PENDENTE:** o acervo usa "Rede Andrade" como nome da empresa, e a tela usa "Rede Andrade Hotéis". Confirmar qual nome vale nos e-mails.

> **PENDENTE:** definir o nome e o endereço do remetente, que dependem da TASK-INFRA-007 e do domínio da TASK-INFRA-011.

> **PENDENTE:** aplicar na seção 9 das mensagens de recuperação e política de senha (PR #46) a mensagem de senha temporária vencida proposta na seção 5.

> **PENDENTE:** depois do merge dos PRs #42, #43 e #46, trocar as citações por identificador por links relativos.
