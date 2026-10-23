---
tipo: task
status: rascunho
identificador: TASK-AUTH-043
execucao: concluida
modulo: autenticacao-e-acessos
area: backend
atualizado_em: 2026-10-23
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-23
tags:
  - tipo/task
  - status/rascunho
  - area/backend
  - modulo/autenticacao-e-acessos
  - execucao/concluida
---

# TASK-AUTH-043 — Aplicar o visual do Figma aos e-mails da Auth API

## Objetivo

Fazer o e-mail do código de redefinição de senha e o e-mail do convite, enviados pela Auth API, seguirem o visual dos frames de e-mail do Figma.

## Contexto

Categoria: backend. Módulo: Autenticação e Acessos.

A Auth API envia dois e-mails: o do código de seis dígitos da redefinição de senha ([TASK-AUTH-027](../../../docs/09-tasks/backend/task-auth-027-recuperacao-de-senha-em-tres-etapas.md), ADR-014) e o e-mail único do convite, com a senha temporária e o link de download ([TASK-AUTH-041](../../../docs/09-tasks/backend/task-auth-041-enviar-e-mail-unico-do-convite.md), ADR-026). Os dois usavam um layout próprio, com cabeçalho centralizado e cores do frontend web, diferente dos frames desenhados no Figma.

Em 2026-10-23, Eduardo Kipper pediu que os e-mails enviados pelo backend tivessem a estética destes frames do arquivo WIREFRAME:

| E-mail | Frame |
| --- | --- |
| Código de seis dígitos | [EMAIL 02 · Recuperação de senha — Código de seis dígitos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2506-4735) (`2506:4735`) |
| Senha temporária do primeiro acesso | [EMAIL 01 · Primeiro acesso — Senha temporária](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2208-7978) (`2208:7978`) |

O e-mail do código não tem documento de conteúdo próprio (pendência da [TASK-UX-017](../../../docs/09-tasks/ux-ui/task-ux-017-wireframe-do-e-mail-do-codigo-de-recuperacao.md)), então os textos dele vêm do frame. Os textos do e-mail do convite continuam os do [Conteúdo e Mensagens — E-mails do Convite](../../../docs/05-experiencia-do-usuario/conteudo-e-mensagens/conteudo-dos-e-mails-do-convite.md), que já registra os ajustes em relação à tela.

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA)
- **Branch de trabalho:** `claude/project-thread-2p4hzo`
- **Branch base:** `dev`
- **Responsável:** Eduardo Kipper

## Escopo

- Reproduzir nos dois e-mails o layout dos frames: fundo creme, cartão branco com borda, cabeçalho azul-escuro com o logo e a marca à esquerda, card lilás dos dados de acesso, caixa branca da senha ou do código, aviso de segurança amarelo com ícone e rodapé lilás;
- no e-mail do convite, reproduzir também a nota verde com ícone abaixo do e-mail, o botão **Baixar o aplicativo** com ícone, o link alternativo, o divisor e os passos numerados em círculos;
- no e-mail do código, usar o assunto e os textos do frame `2506:4735`;
- enviar o logo e os ícones como imagens inline (`cid:`), exportadas do Figma em PNG.

## Fora do escopo

- Os textos do e-mail do convite, que seguem o Conteúdo e Mensagens — E-mails do Convite;
- os botões **Copiar senha** e **Copiar código** dos frames, que os aplicativos de e-mail não executam;
- o remetente, que depende da TASK-INFRA-007;
- o valor do link de download, que depende da TASK-INFRA-012.

## Regras e referências

- [ADR-014 — Recuperação de senha com código de seis dígitos](../../../docs/02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md);
- [ADR-026 — Convite e credencial temporária](../../../docs/02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md);
- [Conteúdo e Mensagens — E-mails do Convite](../../../docs/05-experiencia-do-usuario/conteudo-e-mensagens/conteudo-dos-e-mails-do-convite.md);
- [Inventário de páginas e frames — Wireframes](../../../docs/05-experiencia-do-usuario/figma/inventario-de-wireframes.md);
- [TASK-AUTH-042 — Gerar a senha temporária do convite curta e fácil de copiar](../../../docs/09-tasks/backend/task-auth-042-senha-temporaria-curta-e-facil-de-copiar.md), formato `Kmpt-4829` exibido no e-mail.

## Requisitos técnicos

- HTML em tabelas com estilos inline, sem CSS externo, variáveis, flex ou scripts;
- fontes Inter e Montserrat com fontes de reserva do sistema, sem carregar fontes externas;
- mensagem `multipart/alternative` com texto simples e HTML, e o HTML em `multipart/related` com as imagens;
- dados variáveis escapados no HTML, e a senha somente no bloco da senha.

## Critérios de aceite

- [x] O e-mail do código tem o assunto **Seu código para redefinir a senha do S.U.R.A.** e os textos do frame `2506:4735`.
- [x] O e-mail do código mostra o código de seis dígitos em caixa própria, a validade de 10 minutos e o aviso de que vale o código mais recente, sem link nem botão para o aplicativo.
- [x] O e-mail do convite mantém o assunto e os textos do Conteúdo e Mensagens — E-mails do Convite.
- [x] Os dois e-mails têm o cabeçalho com logo, o card de dados de acesso, o aviso de segurança e o rodapé dos frames.
- [x] O logo e os ícones chegam como imagens inline referenciadas por `cid:` no HTML.
- [x] A versão em texto simples continua com as mesmas informações da versão HTML.
- [x] Os testes de envio do código e do convite passam.

## Pendências

> **PENDENTE:** o frame `2208:7978`, usado como base do e-mail do convite, não está no Inventário de páginas e frames — Wireframes, que lista o `2145:1064`. Confirmar qual frame vale e atualizar o inventário e o Conteúdo e Mensagens — E-mails do Convite.

> **PENDENTE:** registrar o conteúdo do e-mail do código em documento de conteúdo próprio, como prevê a TASK-UX-017. Até lá, os textos vêm do frame `2506:4735`.

> **PENDENTE:** decidir se os botões de copiar ficam fora dos e-mails, como nesta implementação, e remover dos frames, ou se há outra forma de oferecê-los.
