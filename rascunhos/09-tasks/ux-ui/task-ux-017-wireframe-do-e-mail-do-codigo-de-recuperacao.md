---
tipo: task
status: rascunho
identificador: TASK-UX-017
modulo: autenticacao-e-acessos
area: ux-ui
atualizado_em: 2026-10-22
aprovado_por: Bianca Volpato
aprovado_em: 2026-10-22
tags:
  - tipo/task
  - status/rascunho
  - area/ux-ui
  - modulo/autenticacao-e-acessos
---

# TASK-UX-017 — Criar o wireframe do e-mail do código de recuperação de senha

## Objetivo

Desenhar no Figma o wireframe do e-mail que entrega ao usuário o código de seis dígitos da recuperação de senha, para que o conteúdo do e-mail e a implementação do envio tenham um frame de referência.

## Contexto

Categoria: UX/UI. Módulo: Autenticação e Acessos.

O [ADR-014 — Recuperação de senha com código de seis dígitos](../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md) define a recuperação de senha em três etapas. Na primeira, o usuário informa o e-mail e recebe um código de seis dígitos; na segunda, digita o código no aplicativo; na terceira, cria a nova senha. O e-mail é o único canal de entrega, e o fluxo não usa link nem deep link.

As telas do aplicativo já existem no arquivo WIREFRAME (`AUTH 03.1`, `AUTH 03.2` e `AUTH 03.3`), mas o e-mail que o usuário recebe entre a primeira e a segunda etapa não tem frame. O conteúdo desse e-mail também não está definido: ele está fora do escopo do [Conteúdo e Mensagens — Recuperação e Política de Senha](../../05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-recuperacao-e-politica-de-senha.md) e do [Conteúdo e Mensagens — E-mails do Convite](../../05-experiencia-do-usuario/conteudo-e-mensagens/conteudo-dos-e-mails-do-convite.md).

Dados do código que o e-mail precisa comunicar, conforme o ADR-014:

| Dado | Valor |
| --- | --- |
| Formato | Seis dígitos numéricos |
| Validade | 10 minutos |
| Novo pedido | Um novo código invalida o anterior |
| Tentativas | Até 5 por código |

O código de seis dígitos é exclusivo da redefinição de senha. O convite de funcionário usa senha temporária, e não código, conforme o [ADR-026 — Convite e credencial temporária](../../02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md).

## Repositório e branch

- **Arquivo de design:** Figma, arquivo [WIREFRAME](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2012-1495), página MODULO DE AUTENTICAÇÃO E ACESSOS
- **Repositório da documentação:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-ux-017-wireframe-do-e-mail-do-codigo`
- **Branch base:** `main`
- **Responsável:** PENDENTE

## O que deve ser feito (escopo)

- Desenhar o wireframe do e-mail do código de recuperação de senha, na seção AUTENTICAÇÃO E ACESSOS / Mobile, ao lado das telas `AUTH 03.1` a `AUTH 03.3`;
- reservar no wireframe as áreas de assunto, cabeçalho, título, texto de orientação, código de seis dígitos em destaque, validade de 10 minutos, aviso de que vale o código mais recente, aviso de segurança e rodapé;
- exibir o código como texto que o usuário consiga ler e copiar manualmente;
- usar textos provisórios identificados como tal enquanto o conteúdo do e-mail não estiver definido;
- registrar o frame no [Inventário de páginas e frames — Wireframes](../../05-experiencia-do-usuario/figma/inventario-de-wireframes.md), com link e `node-id`.

## O que não deve ser feito (fora do escopo)

- Definir o texto final do e-mail, que depende de documento de conteúdo próprio;
- definir o nome e o endereço do remetente, que dependem da [TASK-INFRA-007 — Definir e contratar o serviço de envio de e-mail](../infraestrutura/task-infra-007-definir-o-servico-de-envio-de-e-mail.md);
- incluir link, botão ou deep link para o aplicativo, que o ADR-014 dispensa;
- alterar as telas `AUTH 03.1` a `AUTH 03.3` do aplicativo;
- desenhar os e-mails do convite;
- implementar o e-mail em HTML ou o envio no backend.

## Regras e referências

- [ADR-014 — Recuperação de senha com código de seis dígitos](../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md), seções Fluxo em três etapas, Credenciais e limites e Canal;
- [FEAT-AUTH-006 — Redefinição de senha](../../03-modulos/autenticacao-e-acessos/features/feat-auth-006-redefinicao-de-senha.md);
- `RN-AUTH-09` e `RN-AUTH-11`, nas [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md);
- [Conteúdo e Mensagens — Recuperação e Política de Senha](../../05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-recuperacao-e-politica-de-senha.md), seção 2, para o padrão de UX Writing e o uso dos termos "e-mail", "senha" e "código";
- [Conteúdo e Mensagens — E-mails do Convite](../../05-experiencia-do-usuario/conteudo-e-mensagens/conteudo-dos-e-mails-do-convite.md), como referência dos e-mails transacionais já especificados no SURA;
- [Inventário de páginas e frames — Wireframes](../../05-experiencia-do-usuario/figma/inventario-de-wireframes.md), frames `AUTH 03.1`, `AUTH 03.2` e `AUTH 03.3`;
- [TASK-AUTH-027 — Implementar a recuperação de senha em três etapas](../backend/task-auth-027-recuperacao-de-senha-em-tres-etapas.md), que envia o e-mail.

## Dependências

- Nenhuma dependência bloqueia o wireframe. O texto final e o remetente dependem das pendências abaixo.

## Entregáveis

- Frame do wireframe do e-mail do código no arquivo WIREFRAME;
- Inventário de páginas e frames — Wireframes atualizado com o link e o `node-id` do frame.

Desbloqueia: a definição do conteúdo do e-mail do código e a implementação do e-mail na TASK-AUTH-027.

## Critérios de aceite

- [ ] Existe no arquivo WIREFRAME, na seção AUTENTICAÇÃO E ACESSOS / Mobile, um frame do e-mail do código de recuperação de senha.
- [ ] O frame mostra o código com exatamente seis dígitos numéricos, em destaque em relação ao restante do texto.
- [ ] O frame informa a validade de 10 minutos.
- [ ] O frame informa que um novo pedido invalida o código anterior e que vale o código mais recente.
- [ ] O frame tem áreas de assunto, cabeçalho, aviso de segurança e rodapé.
- [ ] O frame não tem link, botão nem deep link para o aplicativo.
- [ ] O frame não exibe o endereço de e-mail do destinatário nem dados da conta além do código.
- [ ] Os textos provisórios estão identificados como provisórios no frame.
- [ ] O Inventário de páginas e frames — Wireframes lista o frame novo com link e `node-id`.

## Pendências

> **PENDENTE:** definir o responsável pela Task.

> **PENDENTE:** definir o conteúdo do e-mail do código — assunto, título, texto e avisos — e o documento que o registra. Hoje ele está fora do escopo dos dois documentos de conteúdo e mensagens existentes.

> **PENDENTE:** definir se o e-mail do código reaproveita o cabeçalho e o rodapé dos e-mails do convite.

> **PENDENTE:** definir se o e-mail terá ação de copiar o código. O mesmo problema está registrado para a ação **Copiar senha** no Conteúdo e Mensagens — E-mails do Convite: aplicativos de e-mail em geral não executam scripts.

> **PENDENTE:** definir o nome e o endereço do remetente, conforme a TASK-INFRA-007 e o domínio da [TASK-INFRA-011 — Definir e registrar o domínio público e o provedor de DNS](../infraestrutura/task-infra-011-definir-dominio-e-dns.md).

> **PENDENTE:** na promoção, incluir a TASK-UX-017 no índice das [Tasks do SURA](../README.md).
