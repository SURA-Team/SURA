---
tipo: requisito
aliases:
  - Requisitos funcionais — Autenticação e Acessos
  - RF-AUTH
status: aprovado
modulo: autenticacao-e-acessos
area: produto
atualizado_em: 2026-10-07
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-07
tags:
  - tipo/requisito
  - status/aprovado
  - modulo/autenticacao-e-acessos
  - area/produto
---

# Requisitos funcionais — Autenticação e Acessos

## Controle do documento

| Campo | Valor |
| --- | --- |
| Status | Em revisão |
| Data da revisão | 2026-09-21 |
| Fonte inicial | Documento legado `REQUISITOS - Módulo de Autenticação e Acesso.pdf` |
| Fonte complementar | Documento legado `Protótipo de Alto Nível`, versão 1.0 de 05/03/2026, refletido no [HLD do módulo de Autenticação e Acessos](hld-do-modulo.md) |
| Público-alvo | Produto, desenvolvimento, qualidade e responsáveis técnicos |

## Orientações de leitura

Cada requisito registra uma única capacidade observável e utiliza o padrão `RF-AUTH-<NN>`. Condições e invariáveis reutilizáveis permanecem em [Regras de negócio de Autenticação e Acessos](regras-de-negocio.md), qualidades e restrições técnicas ficam em [Requisitos não funcionais de Autenticação e Acessos](../../02-arquitetura/requisitos-nao-funcionais/autenticacao-e-acessos.md) e decisões arquiteturais permanecem nos ADRs relacionados.

Os critérios de aceite da fonte legada devem ser revisados nas Feature Specs correspondentes. Todos os requisitos permanecem em revisão até a validação da fonte.

## Autenticação e sessão

### RF-AUTH-01 — Autenticar por e-mail e senha

O sistema deve permitir que o usuário se autentique utilizando e-mail e senha.

Regras relacionadas: `RN-AUTH-01` e `RN-AUTH-02`.

### RF-AUTH-02 — Emitir access token

O sistema deve emitir um access token após uma autenticação válida.

Referência relacionada: [ADR-005 — Ciclo de vida dos tokens e sessões](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) (status: Aceito).

### RF-AUTH-03 — Emitir refresh token

O sistema deve emitir um refresh token para permitir a renovação do acesso sem novo login.

Regras relacionadas: `RN-AUTH-04`, `RN-AUTH-06`, `RN-AUTH-07` e `RN-AUTH-08`.

Referência relacionada: [ADR-005 — Ciclo de vida dos tokens e sessões](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) (status: Aceito).

### RF-AUTH-04 — Renovar o acesso

O sistema deve permitir a renovação do acesso por meio de refresh token.

Regras relacionadas: `RN-AUTH-03`, `RN-AUTH-06`, `RN-AUTH-07`, `RN-AUTH-08`, `RN-AUTH-31`, `RN-AUTH-32` e `RN-AUTH-33`.

Referência relacionada: [ADR-005 — Ciclo de vida dos tokens e sessões](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) (status: Aceito).

### RF-AUTH-05 — Encerrar sessão

O sistema deve permitir que o usuário encerre sua sessão.

Regra relacionada: `RN-AUTH-05`.

### RF-AUTH-06 — Bloquear autenticações após tentativas inválidas

O sistema deve bloquear temporariamente novas autenticações após tentativas consecutivas inválidas.

Regras relacionadas: `RN-AUTH-14` e `RN-AUTH-15`.

### ~~RF-AUTH-23 — Confirmar atividade da sessão~~ (descontinuado)

> **Descontinuado** pelo [ADR-005 — Ciclo de vida dos tokens e sessões](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md): a sessão passa a ser deslizante, renovada pelo uso, e não existe mais confirmação de atividade. O identificador não deve ser reutilizado.

Texto original, mantido por histórico: o sistema deve permitir que o usuário confirme que continua ativo para estender sua sessão.

Referência relacionada: [ADR-005 — Ciclo de vida dos tokens e sessões](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) (status: Aceito).

## Senha

### RF-AUTH-07 — Solicitar redefinição de senha

O sistema deve permitir que o usuário solicite a redefinição de senha.

Regras relacionadas: `RN-AUTH-09` e `RN-AUTH-11`.

Referência relacionada: [ADR-014 — Recuperação de senha com código de seis dígitos](../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md) (status: Aceito).

### RF-AUTH-08 — Concluir redefinição de senha

O sistema deve permitir que o usuário conclua a redefinição de senha.

Regra relacionada: `RN-AUTH-10`.

Referência relacionada: [ADR-014 — Recuperação de senha com código de seis dígitos](../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md) (status: Aceito).

> **PENDENTE:** validar com Produto a criação de requisitos para a validação explícita e o reenvio do código definidos pelo [ADR-014](../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md), capacidades ainda não cobertas por `RF-AUTH-07` nem por `RF-AUTH-08`.

### RF-AUTH-24 — Alterar senha

O sistema deve permitir que o usuário autenticado altere sua senha informando a senha atual.

Referência relacionada: [ADR-006 — Proteção e armazenamento de senhas](../../02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md) (status: Aceito).

> **PENDENTE:** definir o efeito da alteração sobre as sessões e os refresh tokens do usuário (`RN-AUTH-10`). No primeiro acesso, o efeito já está definido em `RF-AUTH-26`.

### RF-AUTH-26 — Realizar o primeiro acesso com senha temporária

O sistema deve permitir que o usuário convidado inicie sessão com a senha temporária recebida por e-mail e deve exigir a troca dessa senha antes de qualquer outra operação. A troca reutiliza a alteração de senha de `RF-AUTH-24`, com a senha temporária como senha atual. Concluída a troca, a senha temporária deixa de valer e as demais sessões abertas com ela são encerradas.

Regras relacionadas: `RN-AUTH-01`, `RN-AUTH-38`, `RN-AUTH-39` e `RN-AUTH-40` em [Regras de negócio de Autenticação e Acessos](regras-de-negocio.md).

Referências relacionadas: [ADR-026 — Convite e credencial temporária](../../02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md) (status: Aceito) e [FEAT-AUTH-009 — Primeiro acesso com senha temporária](features/feat-auth-009-primeiro-acesso-com-senha-temporaria.md).

### RF-AUTH-27 — Emitir e revogar a credencial temporária do convite

O sistema deve permitir que o Serviço de Usuários solicite a emissão e a revogação da senha temporária de um usuário convidado. A emissão gera a senha, guarda somente o hash e envia o e-mail de primeiro acesso. A revogação invalida a senha e encerra as sessões abertas com ela. As duas operações são idempotentes.

Referências relacionadas: [ADR-026 — Convite e credencial temporária](../../02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md) (status: Aceito) e [FEAT-AUTH-009 — Primeiro acesso com senha temporária](features/feat-auth-009-primeiro-acesso-com-senha-temporaria.md).

> **PENDENTE:** documentar as duas operações no contrato interno da Auth API, que ainda não existe. O comando de revogação por usuário do ADR-025 está na mesma situação.

## Autorização

### RF-AUTH-09 — Controlar acesso por perfil e permissão

O sistema deve controlar o acesso às funcionalidades protegidas de acordo com os perfis e as permissões atribuídos ao usuário.

Regras relacionadas: `RN-AUTH-12` e `RN-AUTH-13`.

Referências relacionadas: [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), [ADR-013 — Identidade e papéis na autenticação](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md) e [ADR-019 — Respostas e erros de autorização](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) (status: Aceito).

> **PENDENTE:** validar com Produto a criação de requisito para expor os papéis e as permissões do usuário autenticado, capacidade definida pelos ADRs `ADR-007`, `ADR-013` e `ADR-019`, mas ainda não registrada como requisito funcional.

## Auditoria de login e bloqueio

### RF-AUTH-10 — Auditar tentativas de login

O sistema deve auditar tentativas de login.

Regra relacionada: `RN-AUTH-16`.

### RF-AUTH-11 — Auditar bloqueios por tentativas inválidas

O sistema deve auditar bloqueios decorrentes de tentativas inválidas.

Regra relacionada: `RN-AUTH-17`.

### RF-AUTH-12 — Auditar desbloqueios

O sistema deve auditar desbloqueios posteriores a bloqueios por tentativas inválidas.

Regra relacionada: `RN-AUTH-18`.

### RF-AUTH-13 — Notificar bloqueio ao suporte

O sistema deve notificar o suporte quando um bloqueio por tentativas inválidas for efetivado.

Regra relacionada: `RN-AUTH-19`.

## Auditoria de senha

### RF-AUTH-14 — Auditar solicitação de redefinição de senha

O sistema deve auditar solicitações de redefinição de senha.

Regra relacionada: `RN-AUTH-20`.

### RF-AUTH-15 — Auditar conclusão da redefinição de senha

O sistema deve auditar conclusões de redefinição de senha.

Regra relacionada: `RN-AUTH-21`.

### RF-AUTH-16 — Auditar alteração de senha

O sistema deve auditar alterações de senha realizadas por usuários autenticados.

Regra relacionada: `RN-AUTH-22`.

### RF-AUTH-17 — Auditar falha na redefinição de senha

O sistema deve auditar falhas na redefinição de senha.

Regra relacionada: `RN-AUTH-23`.

## Auditoria de tokens e sessão

### RF-AUTH-18 — Auditar emissão de tokens

O sistema deve auditar emissões de tokens.

Regra relacionada: `RN-AUTH-24`.

### RF-AUTH-19 — Auditar renovação de tokens

O sistema deve auditar tentativas de renovação de tokens.

Regra relacionada: `RN-AUTH-26`.

### RF-AUTH-20 — Auditar logout

O sistema deve auditar solicitações de logout processadas.

Regra relacionada: `RN-AUTH-25`.

### ~~RF-AUTH-25 — Auditar confirmação de atividade da sessão~~ (descontinuado)

> **Descontinuado** pelo [ADR-005 — Ciclo de vida dos tokens e sessões](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md): sem confirmação de atividade, não há solicitação nem confirmação a auditar. O identificador não deve ser reutilizado.

Texto original, mantido por histórico: o sistema deve auditar solicitações e confirmações de atividade da sessão.

Regra relacionada: `RN-AUTH-37`.

## Auditoria de acesso negado

### RF-AUTH-21 — Auditar acessos negados

O sistema deve auditar tentativas de acesso negado a recursos protegidos.

Regras relacionadas: `RN-AUTH-28` e `RN-AUTH-29`.

### RF-AUTH-22 — Notificar excesso de acessos negados

O sistema deve notificar o suporte quando tentativas de acesso negado excederem o limite vigente.

Regra relacionada: `RN-AUTH-30`.

## Pendências

> **PENDENTE:** validar o conjunto de requisitos importado da fonte legada e sua decomposição em capacidades independentes.

> **PENDENTE:** criar as Feature Specs aplicáveis e revisar nelas os critérios de aceite, atores, pré-condições, fluxos e exceções da fonte legada.

> **PENDENTE:** elaborar contratos OpenAPI somente após a validação dos comportamentos funcionais e das decisões arquiteturais relacionadas.

## Referências

- [Overview de Autenticação e Acessos](README.md)
- [Regras de negócio de Autenticação e Acessos](regras-de-negocio.md)
- [Requisitos não funcionais de Autenticação e Acessos](../../02-arquitetura/requisitos-nao-funcionais/autenticacao-e-acessos.md)
- [Contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml)
- [Módulo — Autenticação e Acessos](../../00-governanca/areas/modulo-autenticacao-e-acessos.md), com o índice completo do módulo

---

**Área:** [Produto](../../00-governanca/areas/area-produto.md) · **Módulo:** [Autenticação e Acessos](../../00-governanca/areas/modulo-autenticacao-e-acessos.md)
