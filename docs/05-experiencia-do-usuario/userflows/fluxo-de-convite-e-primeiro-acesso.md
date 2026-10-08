---
tipo: ux
status: aprovado
modulo:
  - usuarios
  - autenticacao-e-acessos
area: ux-ui
atualizado_em: 2026-10-08
aprovado_por: Bianca Volpato
aprovado_em: 2026-10-08
tags:
  - tipo/ux
  - status/aprovado
  - modulo/usuarios
  - modulo/autenticacao-e-acessos
  - area/ux-ui
---

# Fluxo do Usuário — Convite e Primeiro Acesso

**S.U.R.A. — Usuários e Autenticação e Acessos**

> **Fontes ainda não incorporadas à `main`:** este fluxo segue documentos dos pull requests abertos da TASK-DOC-041:
>
> - FEAT-USER-012, FEAT-USER-013 e FEAT-AUTH-009, aprovadas pelo autor no PR #43;
> - ADR-026 e ADR-027, com decisão `proposto`, no PR #42;
> - `RN-AUTH-01`, `RN-AUTH-02` e `RN-AUTH-38` a `RN-AUTH-40` e as mensagens do primeiro acesso, no PR #46;
> - `RN-ORG-16`, `RN-ORG-58`, `RN-ORG-63` e `RN-ORG-100`, no PR #48;
> - contrato de Usuários, no PR #39.
>
> Pelo [Fluxo de alteração do acervo](../../00-governanca/fluxo-de-alteracao-do-acervo.md), eles só valem como decisão do projeto depois do merge. Até lá, são citados pelo identificador, sem link.

## 1. Objetivo e escopo

Este documento descreve o caminho de um novo funcionário no SURA: do convite enviado por quem tem a permissão de convite até o usuário ativo, passando pelo primeiro acesso com senha temporária e pelo autocadastro. Ele substitui, para o cadastro de usuários, o caminho do pré-cadastro e do cadastro feito pelo RH, conforme a decisão de Eduardo Kipper de 2026-10-06 registrada na [TASK-DOC-041](../../09-tasks/documentacao/task-doc-041-atualizar-acervo-para-cadastro-por-convite.md).

### Incluído

- Envio do convite, com as travas do escopo da permissão e o aviso do ano da data de admissão;
- recebimento dos dois e-mails;
- lista de convites pendentes, reenvio, cancelamento e expiração do convite;
- primeiro acesso com a senha temporária e troca obrigatória de senha;
- autocadastro com os dados obrigatórios, o endereço pelo CEP e a foto de perfil opcional;
- recusas e falhas relevantes em cada etapa.

### Fora do escopo

- Texto dos e-mails, definido no [Conteúdo e Mensagens — E-mails do Convite](../conteudo-e-mensagens/conteudo-dos-e-mails-do-convite.md);
- texto das mensagens do primeiro acesso, definido na seção 9 do [Conteúdo e Mensagens — Recuperação e Política de Senha](../conteudo-e-mensagens/mensagens-de-recuperacao-e-politica-de-senha.md), na versão do PR #46;
- dados do próprio perfil e documentos opcionais (FEAT-USER-014);
- reativação de usuário inativo, que ainda não tem feature;
- telas, componentes e propriedades visuais, que pertencem à especificação de UX/UI da [TASK-UX-012](../../09-tasks/ux-ui/task-ux-012-especificar-telas-de-usuarios.md), ao Figma e ao Design System.

## 2. Perfis envolvidos

| Perfil | Participação |
| --- | --- |
| Colaborador com a permissão de convite | Envia, acompanha, reenvia e cancela os próprios convites com a permissão `users.invitations.create`. Não existem perfis padrão além do `admin`; o convite depende só da permissão e do escopo dela. |
| Convidado | Recebe os e-mails, instala o aplicativo, faz o primeiro acesso, troca a senha e conclui o autocadastro. |
| Serviço de Usuários | Registra o convite e a situação do usuário, valida o escopo da permissão, envia o e-mail com o link de download e consulta o CEP (ADR-026 e ADR-027). |
| Autenticação e Acessos | Gera a senha temporária, envia o e-mail de primeiro acesso, abre a sessão restrita e exige a troca de senha (ADR-026). |
| Estrutura Organizacional | Fornece as propriedades, os setores e os cargos ativos. |
| Serviço de Arquivos | Verifica e guarda a foto de perfil, sem mostrá-la em pastas nem em listagens. |
| ViaCEP | Fornece o endereço a partir do CEP. |

## 3. Visão geral

| Etapa | Situação do usuário ao final | Resultado esperado |
| --- | --- | --- |
| Convite | Convidado | O usuário é registrado com o vínculo indicado, e os dois e-mails são enviados. |
| Primeiro acesso | Convidado | O convidado entra com a senha temporária em uma sessão restrita. |
| Troca de senha | Convidado até a primeira requisição ao Serviço de Usuários; depois, cadastro pendente | A senha temporária deixa de valer, e o aplicativo segue para o autocadastro. |
| Autocadastro | Ativo | Os dados obrigatórios são gravados, e o aplicativo libera as funções conforme as permissões. |

```mermaid
flowchart TD
    A["Colaborador envia o convite"] --> B["Situação: convidado"]
    B --> C["Convidado recebe os dois e-mails"]
    C --> D["Instala o aplicativo e entra com a senha temporária"]
    D --> E["Troca obrigatória de senha"]
    E --> F["Situação: cadastro pendente"]
    F --> G["Autocadastro"]
    G --> H["Situação: ativo"]
    B -- "24 horas sem troca" --> X["Situação: convite expirado"]
    B -- "quem convidou cancela" --> Y["Situação: convite cancelado"]
    B -- "quem convidou reenvia" --> B
    X -- "quem convidou reenvia (ver pendência)" --> B
```

## 4. Pré-condições

- O colaborador está autenticado e tem a permissão `users.invitations.create`;
- existem propriedade, setor e cargo ativos e compatíveis dentro do escopo dessa permissão;
- o convidado tem acesso ao e-mail informado no convite e a um celular onde possa instalar o aplicativo.

## 5. Fluxo principal

### 5.1 Envio do convite

1. O colaborador abre o convite de funcionário no aplicativo.
2. O aplicativo apresenta propriedade, setor e cargo limitados ao escopo da permissão. O que o escopo fixa aparece preenchido e travado: o gerente de hotel tem a propriedade fixa; o gerente de um setor da sede tem a propriedade e o setor fixos.
3. O colaborador informa o e-mail, os campos que não estão travados e a data de admissão.
4. Se o ano da data de admissão for diferente do ano atual, o aplicativo mostra um aviso com o ano selecionado e só segue depois da confirmação.
5. O sistema valida os dados e registra o usuário na situação **convidado**, com o vínculo indicado.
6. A Autenticação e Acessos gera a senha temporária, válida por 24 horas (`RN-AUTH-39`), e envia o e-mail de primeiro acesso.
7. O Serviço de Usuários envia o e-mail com o link de download do aplicativo.
8. O aplicativo informa ao colaborador que o convite foi enviado, e o convite aparece na lista de convites pendentes dele.

O convite só é apresentado como enviado depois que a senha temporária foi emitida e os dois envios foram aceitos.

### 5.2 Lista de convites pendentes

A lista mostra só os convites enviados pelo próprio colaborador, nas situações **convidado** e **convite expirado**. Usuários em cadastro pendente já têm vínculo oficial e não aparecem nela, e convites cancelados também não.

| Situação | Ações disponíveis |
| --- | --- |
| Convidado | Reenviar ou cancelar |
| Convite expirado | Reenviar (ver pendência da seção 6.3) |

### 5.3 Primeiro acesso e troca de senha

1. O convidado abre o e-mail de download e instala o aplicativo.
2. No aplicativo, o convidado informa o e-mail e a senha temporária recebida no e-mail de primeiro acesso.
3. O sistema abre uma sessão restrita e informa que a troca de senha é obrigatória (`RN-AUTH-38`).
4. O aplicativo abre a tela de nova senha, com o layout, os textos e o painel da política de senha da redefinição de senha ([TASK-AUTH-020](../../09-tasks/frontend/task-auth-020-remover-confirmacao-e-politica-de-senha-na-interface.md) e [TASK-AUTH-033](../../09-tasks/frontend/task-auth-033-fluxo-de-redefinicao-de-senha-no-aplicativo.md)). A tela pede só a nova senha e a confirmação: o aplicativo envia a senha temporária digitada no login como senha atual, pela alteração de senha autenticada.
5. O convidado informa a nova senha e a confirmação.
6. O sistema grava a nova senha. A senha temporária deixa de valer, a sessão deixa de ser restrita e as demais sessões abertas com a senha temporária são encerradas.
7. O aplicativo segue para o autocadastro. Na primeira requisição autenticada que o Serviço de Usuários recebe do usuário, ele passa à situação **cadastro pendente** (ADR-026).

### 5.4 Autocadastro

1. O aplicativo abre o formulário de autocadastro. Até a conclusão, nenhuma outra função fica disponível.
2. O usuário informa nome, sobrenome, CPF e telefone.
3. O usuário informa o CEP, e o Serviço de Usuários consulta o ViaCEP para preencher logradouro, bairro, cidade e UF.
4. O usuário confere o endereço e, se quiser, informa número e complemento.
5. O usuário pode enviar uma foto de perfil.
6. O usuário conclui o autocadastro.
7. O sistema grava os dados, sem aprovação, e passa o usuário à situação **ativo**.
8. O aplicativo libera as demais funções, conforme as permissões do usuário.

| Campo | Obrigatoriedade |
| --- | --- |
| Nome, sobrenome, CPF, telefone e CEP | Obrigatórios |
| Logradouro, bairro, cidade e UF | Obrigatórios, preenchidos pelo CEP ou manualmente |
| Número e complemento | Opcionais |
| Foto de perfil | Opcional |

Outros dados, como a data de nascimento, são preenchidos depois no perfil, de forma opcional (FEAT-USER-014).

## 6. Fluxos alternativos e bloqueios

### 6.1 Convite recusado

O convite não é enviado nas situações abaixo, e o aplicativo mantém o formulário preenchido para correção.

| Situação | Resultado |
| --- | --- |
| E-mail de um usuário ativo, em cadastro pendente ou bloqueado | Mensagem de que já existe um usuário com este e-mail (`USER_EMAIL_ALREADY_IN_USE`) |
| E-mail com convite pendente (convidado ou convite expirado) | Mensagem de que já existe um convite pendente, com orientação para reenviá-lo (`USER_INVITATION_ALREADY_PENDING`) |
| E-mail de um usuário inativo | Mensagem de que o e-mail pertence a um usuário inativo (`USER_EMAIL_BELONGS_TO_INACTIVE_USER`). A volta desse usuário é feita pela reativação, e não pelo convite |
| E-mail em formato inválido ou campo obrigatório ausente | O campo é indicado |
| Propriedade, setor ou cargo fora do escopo da permissão | O convite é recusado |
| Setor não ativo na propriedade ou cargo de outro setor | Mensagem de incompatibilidade |
| Data de admissão futura ou anterior a 01/01/2000 | O campo é indicado |
| Aviso do ano não confirmado | O colaborador volta a editar a data |

> **PENDENTE:** a `RN-AUTH-02` (PR #46) recusa o e-mail que já pertence a um usuário "em qualquer situação", o que inclui o convite cancelado. Já a `RN-ORG-16` (PR #48) prevê que, depois do cancelamento por inativação da estrutura, "envia-se um novo convite" ao funcionário, e o contrato de Usuários não lista o convite cancelado entre os casos de e-mail em uso. Falta definir se um e-mail de convite cancelado pode receber um novo convite.

### 6.2 Falha na emissão da senha ou no envio dos e-mails

1. A Autenticação e Acessos ou o envio de e-mail falha durante o convite.
2. O aplicativo não apresenta o convite como enviado.
3. O colaborador pode tentar de novo, sem gerar convite duplicado nem duas senhas temporárias válidas.

### 6.3 Reenvio do convite

1. Quem convidou abre o convite na lista de convites pendentes e pede o reenvio.
2. O sistema invalida a senha temporária anterior e gera uma nova, válida por 24 horas.
3. O convidado recebe de novo os dois e-mails. Só a senha do e-mail mais recente funciona.

> **PENDENTE:** a FEAT-USER-012, o contrato de Usuários e o modelo de dados (PR #49) permitem o reenvio nas situações convidado e convite expirado. O ADR-026 (PR #42) aceita reenvio e cancelamento só na situação convidado, embora diga, no mesmo documento, que o convite expirado pode ser reenviado. As fontes precisam ser alinhadas antes do merge. Este fluxo não escolhe uma delas.

### 6.4 Cancelamento do convite

1. Quem convidou abre um convite na situação convidado e pede o cancelamento.
2. O sistema invalida a senha temporária e encerra as sessões abertas com ela.
3. O usuário passa à situação **convite cancelado**, e o convite deixa a lista de convites pendentes.

O convite expirado não pode ser cancelado (`USER_INVALID_STATE` no contrato de Usuários).

> **PENDENTE:** as regras `RN-ORG-16`, `RN-ORG-58`, `RN-ORG-63` e `RN-ORG-100` (PR #48) exigem cancelar os convites pendentes, inclusive os expirados, antes de inativar propriedade, setor ou cargo. Pelo contrato, só quem enviou o convite pode cancelá-lo, e só na situação convidado. Falta definir como os convites expirados e os de outros colaboradores são cancelados nesse caso.

### 6.5 Convite expirado

1. A senha temporária completa 24 horas sem ser trocada (`RN-AUTH-39`).
2. O usuário passa à situação **convite expirado**, e o convite continua na lista de convites pendentes de quem convidou.
3. Se o convidado tentar entrar com a senha correta, o login é recusado com a mensagem de senha temporária vencida, que orienta a procurar o gestor ou quem cuidou da contratação.

### 6.6 Problemas no primeiro acesso

| Situação | Resultado |
| --- | --- |
| Senha temporária incorreta | O login é recusado com a mesma mensagem neutra de credencial inválida do login comum |
| Senha temporária de convite cancelado | O login é recusado com a mesma mensagem neutra (`RN-AUTH-01`) |
| O aplicativo fecha antes da troca | O convidado entra de novo com a mesma senha temporária, enquanto ela estiver válida (`RN-AUTH-39`) |
| Tentativa de usar outra função antes da troca | A ação é negada, e o aplicativo volta à troca de senha. Só trocar a senha, consultar o próprio usuário e sair são permitidos (`RN-AUTH-38`) |
| Nova senha fora da política ou diferente da confirmação | A troca não é concluída, e o painel ou o campo indica o problema |
| Nova senha igual à senha temporária | A troca não é concluída, e o campo da nova senha é indicado (`RN-AUTH-40`) |

> **PENDENTE:** definir o que a ação **Voltar** da tela de nova senha faz no primeiro acesso. Como a sessão está restrita, não há tela anterior além do login. A pendência foi aberta no PR #46.

### 6.7 Problemas no autocadastro

| Situação | Resultado |
| --- | --- |
| CEP não encontrado | O sistema informa que o endereço não foi encontrado, e o usuário preenche o endereço manualmente |
| ViaCEP indisponível ou sem resposta | O usuário preenche o endereço manualmente, sem bloquear o autocadastro |
| CEP em formato inválido | O campo é indicado, sem consulta ao ViaCEP |
| CPF com dígito verificador inválido ou com todos os números iguais | O autocadastro não é concluído, e o campo é indicado |
| CPF já usado por outro usuário | O autocadastro não é concluído, e a mensagem informa que o CPF já está cadastrado (`USER_CPF_ALREADY_IN_USE`) |
| Campo obrigatório ausente | O campo é indicado |
| Foto recusada na verificação de conteúdo | A foto não é gravada, e o usuário pode concluir sem foto |
| O aplicativo fecha antes da conclusão | No próximo acesso, o aplicativo volta ao formulário de autocadastro |

## 7. Resultados do fluxo

| Condição | Situação do usuário | Destino |
| --- | --- | --- |
| Convite enviado | Convidado | Convite na lista de pendentes de quem convidou |
| Convite recusado ou falha no envio | Nenhuma alteração | Formulário de convite, para correção ou nova tentativa |
| Troca de senha concluída | Cadastro pendente, a partir da primeira requisição ao Serviço de Usuários | Formulário de autocadastro |
| Autocadastro concluído | Ativo | Funções do aplicativo, conforme as permissões |
| 24 horas sem troca de senha | Convite expirado | Login recusado com a mensagem de senha temporária vencida |
| Convite cancelado | Convite cancelado | Login recusado com a mensagem neutra |

## 8. Regras gerais

- O convite pede só e-mail, propriedade, setor, cargo e data de admissão; não há aprovação prévia nem participação do RH.
- As travas de propriedade, setor e cargo seguem o escopo da permissão `users.invitations.create`.
- A senha temporária vale por 24 horas, pode ser usada em mais de um login até a troca e nunca aparece em resposta, log ou evento de auditoria (`RN-AUTH-39`).
- As situações convidado e cadastro pendente permitem iniciar sessão; convite expirado e convite cancelado não permitem (`RN-AUTH-01`).
- O código de seis dígitos do [ADR-014](../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md) continua exclusivo da redefinição de senha e não é usado no convite.
- Os dados do autocadastro valem direto, sem aprovação.
- CPF e endereço são vistos só pelo próprio usuário e por quem tem `users.personalData.read`.
- O Serviço de Usuários registra no histórico o envio, o reenvio, o cancelamento, a expiração e o autocadastro. A Autenticação e Acessos registra na auditoria a emissão, o reenvio, a revogação e o vencimento da senha temporária e a troca obrigatória.
- No ambiente local, os dois e-mails são capturados pelo Mailpit, pelo mesmo mecanismo do e-mail de redefinição de senha.

## Referências

- [TASK-DOC-041 — Atualizar o acervo para o cadastro de funcionários por convite](../../09-tasks/documentacao/task-doc-041-atualizar-acervo-para-cadastro-por-convite.md), task aprovada que solicita este fluxo e registra as decisões de 2026-10-06;
- FEAT-USER-012 — Convite de funcionário, FEAT-USER-013 — Autocadastro no primeiro acesso e FEAT-AUTH-009 — Primeiro acesso com senha temporária, no PR #43;
- ADR-026 — Convite e credencial temporária e ADR-027 — Consulta de endereço por CEP com ViaCEP, no PR #42;
- [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md), `RN-AUTH-01`, `RN-AUTH-02` e `RN-AUTH-38` a `RN-AUTH-40`, na versão do PR #46;
- contrato de Usuários (`usuarios.openapi.yaml`), no PR #39;
- [ADR-025 — Dados de usuário na autenticação](../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md);
- [Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md), seções 6.5, 7, 11 e 14 (status: em revisão);
- [Conteúdo e Mensagens — E-mails do Convite](../conteudo-e-mensagens/conteudo-dos-e-mails-do-convite.md).

## Pendências

> **PENDENTE:** alinhar entre a FEAT-USER-012, o contrato de Usuários e o ADR-026 se o convite expirado pode ser reenviado, conforme a seção 6.3.

> **PENDENTE:** definir como os convites expirados e os de outros colaboradores são cancelados para liberar a inativação de propriedade, setor ou cargo, conforme a seção 6.4.

> **PENDENTE:** definir se um e-mail de convite cancelado pode receber um novo convite, conforme a seção 6.1.

> **PENDENTE:** definir se, além de quem convidou, outros colaboradores com `users.invitations.create` no mesmo escopo podem ver, reenviar e cancelar o convite (FEAT-USER-012 e contrato de Usuários).

> **PENDENTE:** a tela de nova senha do primeiro acesso usa a alteração de senha autenticada, e não a redefinição da TASK-AUTH-033, e ainda não tem Task de frontend.

> **PENDENTE:** definir se há outro dado obrigatório no autocadastro (P-03), a validação do telefone e se o primeiro acesso exige ciência ou aceite de termo de uso e privacidade, conforme a LGPD (P-05). Uma etapa de aceite mudaria a seção 5.4.

> **PENDENTE:** depois do merge dos PRs #39, #42, #43, #46 e #48, trocar as citações por identificador por links relativos.
