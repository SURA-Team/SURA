---
tipo: ux
status: aprovado
modulo: autenticacao-e-acessos
area: ux-ui
atualizado_em: 2026-12-29
tags:
  - tipo/ux
  - status/aprovado
  - modulo/autenticacao-e-acessos
  - area/ux-ui
---

# Conteúdo e Mensagens — Recuperação e Política de Senha

**S.U.R.A. — Autenticação e Acessos**

## 1. Objetivo e escopo

Este documento define mensagens simples e diretas para proteger a existência das contas e ajudar o usuário a corrigir a senha sem expor o valor digitado.

### Incluído

- Resposta neutra para login e solicitação ou reenvio de recuperação de senha;
- mensagens para cada requisito ausente na composição da senha;
- mensagem para entradas superiores a 72 bytes em UTF-8;
- aplicação do limite no login, cadastro, alteração e redefinição de senha;
- mensagens para ausência ou perda de conexão durante a retomada de acesso;
- mensagens do primeiro acesso com a senha temporária do convite.

### Fora do escopo

- Propriedades visuais, posicionamento e componentes, que pertencem à especificação de UX/UI, ao Figma e ao Design System;
- mensagens dos demais erros de autenticação, recuperação e sessão;
- conteúdo do e-mail que entrega o código de recuperação;
- implementação das validações no aplicativo ou no backend.

## 2. Princípios obrigatórios

1. A interface não confirma nem nega que um e-mail pertence a uma conta do SURA.
2. A solicitação de recuperação apresenta a mesma resposta para e-mail existente ou inexistente.
3. Mensagens de senha descrevem somente a regra não atendida e nunca repetem total ou parcialmente o valor digitado.
4. A interface não registra a senha em log, relatório de erro, evento de auditoria ou mensagem.
5. Senhas superiores a 72 bytes em UTF-8 são recusadas sem truncagem automática.
6. O limite de 72 bytes vale para toda entrada de senha; as regras de composição valem somente para criação, alteração e redefinição.

### Padrão de UX Writing

- Usar frases curtas e voz ativa.
- Falar diretamente com o usuário, sem culpá-lo pelo erro.
- Explicar o que aconteceu e indicar como continuar.
- Usar sempre os termos “e-mail”, “senha” e “código”.
- Evitar linguagem técnica, exceto quando ela for necessária para comunicar uma regra com precisão.
- Não usar ponto de exclamação em erros ou bloqueios.

## 3. Mensagens que protegem a existência do e-mail

### 3.1 Falha no login

| Situação | Mensagem |
| --- | --- |
| E-mail inexistente, senha incorreta ou situação da conta incompatível com o acesso | **Não foi possível entrar. Confira seu e-mail e sua senha.** |

A mensagem é a mesma para as três situações. A interface não identifica qual dado causou a falha.

### 3.2 Solicitação de recuperação de senha

| Elemento | Conteúdo |
| --- | --- |
| Título | **Confira seu e-mail** |
| Mensagem | **Se esse e-mail estiver cadastrado, enviaremos um código de 6 dígitos.** |
| Ação principal | **Digitar código** |

A interface apresenta esse conteúdo após toda solicitação aceita, exista ou não uma conta associada ao e-mail. O endereço informado não é repetido na mensagem.

### 3.3 Reenvio do código

| Situação | Mensagem |
| --- | --- |
| Solicitação de reenvio aceita | **Se esse e-mail estiver cadastrado, enviaremos um novo código.** |

O resultado visual do reenvio também é idêntico para e-mail existente e inexistente.

### 3.4 Conteúdos proibidos

Não utilizar mensagens que revelem o resultado da consulta da conta, como:

- “E-mail não cadastrado”;
- “Conta encontrada”;
- “Este usuário está inativo”;
- “Enviamos o código para a conta cadastrada”;
- qualquer confirmação que só possa aparecer quando o e-mail existir.

## 4. Mensagens da composição da senha

As mensagens abaixo são aplicadas à senha criada no cadastro, à nova senha na alteração e à nova senha na redefinição. Elas não são usadas para reavaliar a composição de uma senha existente durante o login.

| Regra não atendida | Mensagem |
| --- | --- |
| Menos de 8 caracteres | **Use 8 caracteres ou mais.** |
| Sem letra maiúscula | **Inclua uma letra maiúscula.** |
| Sem letra minúscula | **Inclua uma letra minúscula.** |
| Sem número | **Inclua um número.** |
| Sem símbolo | **Inclua um símbolo.** |

Quando mais de uma regra não for atendida, a interface informa todas as regras ausentes. Não substituir a lista por mensagens genéricas como “Senha fraca” ou “Senha inválida”.

## 5. Mensagem para senha superior a 72 bytes

### Texto definido

> **Sua senha é muito longa.**

O limite de 72 bytes em UTF-8 permanece como regra interna de validação, mas não aparece na mensagem porque não é uma medida compreensível para o usuário.

### Comportamento

- Uma entrada com até 72 bytes em UTF-8 não apresenta essa mensagem;
- uma entrada com mais de 72 bytes apresenta a mensagem e não pode ser enviada;
- a interface não corta, trunca, substitui nem corrige automaticamente a senha;
- a mensagem não exibe a senha nem qualquer trecho dela;
- caracteres que ocupam mais de um byte em UTF-8 são considerados pelo tamanho em bytes, não pela quantidade de caracteres visíveis.

### Locais obrigatórios

| Local | Campos com limite de 72 bytes | Campo com validação de composição |
| --- | --- | --- |
| Login | Senha | Não se aplica: o login não reavalia a composição da senha existente |
| Cadastro | Senha e confirmação da senha | Senha criada |
| Alteração de senha | Senha atual, nova senha e confirmação da nova senha | Nova senha |
| Redefinição de senha | Nova senha e confirmação da nova senha | Nova senha |

## 6. Mensagens da retomada de acesso

| Contexto | Mensagem |
| --- | --- |
| Motivo da solicitação nativa de desbloqueio | **Desbloqueie o aparelho para continuar no SURA.** |
| Processamento depois do desbloqueio | **Retomando seu acesso...** |
| Retorno ao login quando a retomada não puder ser concluída | Sem aviso próprio: vale o texto da tela de login, **Use seu e-mail e sua senha para continuar.** |
| Sem conexão antes da renovação — título | **Sem conexão** |
| Sem conexão antes da renovação — mensagem | **Conecte-se à internet para continuar.** |
| Sem conexão antes da renovação — ação | **Tentar novamente** |
| Conexão perdida durante a renovação — mensagem | **Não foi possível retomar seu acesso. Conecte-se à internet e entre novamente.** |
| Conexão perdida durante a renovação — ação | **Ir para o login** |

O retorno ao login é igual para desbloqueio recusado, desbloqueio cancelado, aparelho sem biometria nem PIN e falha da renovação. A tela não informa o motivo técnico da falha nem mostra uma caixa de aviso, que repetiria o texto abaixo do título.

A ação **Tentar novamente** só é usada quando o aplicativo confirma que o refresh token ainda não foi enviado. Se a conexão for perdida durante a renovação, a interface não oferece nova tentativa com o mesmo token e direciona o usuário ao login.

## 7. Uso das mensagens na interface

- Exibir a mensagem próxima ao campo ou ao conjunto de requisitos a que ela pertence.
- Manter o valor da senha oculto no campo e ausente do texto da mensagem.
- Não interpolar na mensagem o conteúdo recebido do backend.
- Se o backend recusar a senha, apresentar apenas uma mensagem segura que identifique a regra não atendida, sem reproduzir o valor enviado.
- Não usar contagem de caracteres como substituta da medição em bytes UTF-8.

## 8. Conflito de fontes

O [ADR-014 — Recuperação de senha com código de seis dígitos](../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md) ainda menciona o máximo anterior de 128 caracteres. A revisão posterior e aprovada do [ADR-006 — Proteção e armazenamento de senhas](../../02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md) substitui esse máximo por 72 bytes em UTF-8, sem truncagem. A `TASK-UX-009` e a `TASK-AUTH-020`, aprovadas depois dessa revisão, também exigem os 72 bytes nos quatro locais registrados neste documento.

As mensagens seguem o limite vigente do `ADR-006`. A referência desatualizada do `ADR-014` ainda precisa ser corrigida no acervo por meio do fluxo de alteração de documentos aprovados.

## 9. Mensagens do primeiro acesso

Aplicam-se ao primeiro acesso com a senha temporária do convite, conforme a [FEAT-AUTH-009 — Primeiro acesso com senha temporária](../../03-modulos/autenticacao-e-acessos/features/feat-auth-009-primeiro-acesso-com-senha-temporaria.md) e o [ADR-026 — Convite e credencial temporária](../../02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md) (status: Aceito).

| Situação | Elemento | Mensagem |
| --- | --- | --- |
| Senha temporária correta, mas vencida (`AUTH_TEMPORARY_PASSWORD_EXPIRED`) | Mensagem | **Sua senha temporária venceu. Se você recebeu um convite, peça um novo a quem convidou. Se o seu acesso foi reativado, toque em "Esqueci minha senha".** O mesmo texto serve ao convidado e ao reativado ([DEC-108](https://suricatotask.lovable.app/decisoes) q1; SPEC-016) |
| Troca obrigatória depois do login | Tela | A mesma tela de nova senha da redefinição de senha, com os mesmos textos: **Crie uma nova senha**, **Escolha uma senha que você ainda não usou.** e a ação **Criar nova senha** |
| Nova senha igual à senha temporária (`RN-AUTH-40`) | Mensagem | **Escolha uma senha diferente da senha temporária.** |
| Tentativa de usar outra função antes da troca (`AUTH_PASSWORD_CHANGE_REQUIRED`) | Mensagem | **Troque sua senha para continuar.** |

Senha temporária incorreta e senha de convite cancelado usam a mensagem neutra da seção 3.1.

A mensagem de senha temporária vencida é uma exceção à seção 3.4, por decisão do Tech Lead de 2026-10-07. Ela só aparece quando a senha digitada está correta e, por isso, só revela o convite a quem já recebeu a senha temporária.

Na tela de nova senha, valem as mensagens de composição da seção 4 e o limite de 72 bytes da seção 5, como na redefinição de senha. A tela pede só a nova senha e a confirmação: a senha temporária digitada no login é enviada pelo aplicativo como senha atual, conforme a FEAT-AUTH-009.

## Referências

- [ADR-006 — Proteção e armazenamento de senhas](../../02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md), política aprovada de composição e limite de 72 bytes em UTF-8;
- [ADR-011 — Validação HTTP 400 segura e estrita](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md), proibição de devolver o valor recebido nas respostas de erro;
- [ADR-014 — Recuperação de senha com código de seis dígitos](../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md), resposta neutra que não revela a existência da conta;
- [TASK-UX-009 — Especificar o desbloqueio local e remover o fluxo de confirmação de atividade](../../09-tasks/ux-ui/task-ux-009-desbloqueio-local-e-remocao-da-confirmacao.md), origem deste entregável;
- [TASK-AUTH-020 — Remover a confirmação de atividade e aplicar a política de senha na interface](../../09-tasks/frontend/task-auth-020-remover-confirmacao-e-politica-de-senha-na-interface.md), aplicação das mensagens no aplicativo.

## Pendências

> **PENDENTE:** definir o que a ação **Voltar** da tela de nova senha faz no primeiro acesso. Como a sessão está restrita, não há tela anterior para onde voltar além do login.

> **PENDENTE:** validar os textos da seção 9 com UX/UI. Eles foram propostos na subtask 041.3 da [TASK-DOC-041](../../09-tasks/documentacao/task-doc-041-atualizar-acervo-para-cadastro-por-convite.md) e serão revistos junto do fluxo de convite e primeiro acesso, na subtask 041.7.
