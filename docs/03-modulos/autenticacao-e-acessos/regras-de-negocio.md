---
tipo: regra
aliases:
  - Regras de negócio — Autenticação e Acessos
  - RN-AUTH
status: aprovado
modulo: autenticacao-e-acessos
area: produto
atualizado_em: 2026-11-27
tags:
  - tipo/regra
  - status/aprovado
  - modulo/autenticacao-e-acessos
  - area/produto
---

# Regras de negócio — Autenticação e Acessos

## Controle do documento

| Campo | Valor |
| --- | --- |
| Status | Em revisão |
| Data da revisão | 2026-09-21 |
| Fonte inicial | Documento legado `REQUISITOS - Módulo de Autenticação e Acesso.pdf` |
| Fonte complementar | Documento legado `Protótipo de Alto Nível`, versão 1.0 de 05/03/2026, refletido no [HLD do módulo de Autenticação e Acessos](hld-do-modulo.md) |

Cada regra registra uma única condição ou invariável verificável e utiliza o padrão `RN-AUTH-<NN>`. Capacidades do sistema permanecem nos requisitos funcionais; valores ainda não confirmados estão marcados como `PENDENTE`.

## Identidade e situação do usuário

### RN-AUTH-01 — Situação compatível com início de sessão

Somente usuários com situação que permita autenticação podem iniciar uma sessão.

As situações **ativo**, **convidado** e **cadastro pendente** permitem iniciar sessão. As situações **convite expirado** e **convite cancelado** impedem. Na situação convidado, a sessão é aberta com a senha temporária e fica restrita até a troca, conforme `RN-AUTH-38`. Fonte: decisão do Tech Lead de 2026-10-06 e [ADR-026 — Convite e credencial temporária](../../02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md) (status: Aceito); situações descritas na [FEAT-USER-012](../usuarios/features/feat-user-012-convite-de-funcionario.md).

Requisito relacionado: `RF-AUTH-01` em [Requisitos funcionais de Autenticação e Acessos](requisitos-funcionais.md).

> **PENDENTE:** confirmar os nomes, significados e transições das situações impeditivas herdadas da fonte legada, `INATIVO` e `BLOQUEADO`.

### RN-AUTH-02 — E-mail único para autenticação

O e-mail utilizado como identificador de login deve ser único no sistema.

No convite, um e-mail que já pertence a um usuário ou a um convite pendente é recusado, conforme a [FEAT-USER-012 — Convite de funcionário](../usuarios/features/feat-user-012-convite-de-funcionario.md). O e-mail de um convite cancelado pode receber um novo convite. O e-mail de um usuário inativo também é recusado: o usuário é reativado pelo fluxo próprio, e não por novo convite. Fonte: decisão do Tech Lead de 2026-10-06.

Requisito relacionado: `RF-AUTH-01` em [Requisitos funcionais de Autenticação e Acessos](requisitos-funcionais.md).

> **PENDENTE:** confirmar normalização, sensibilidade a maiúsculas e minúsculas e responsabilidade pela garantia de unicidade.

### RN-AUTH-03 — Situação compatível com renovação

A renovação da sessão deve ser negada quando a situação do usuário impedir autenticação.

Requisito relacionado: `RF-AUTH-04` em [Requisitos funcionais de Autenticação e Acessos](requisitos-funcionais.md).

## Tokens e sessão

### RN-AUTH-04 — Vínculo do refresh token

O refresh token deve estar vinculado ao usuário e à sessão.

Requisito relacionado: `RF-AUTH-03` em [Requisitos funcionais de Autenticação e Acessos](requisitos-funcionais.md).

Referência relacionada: [ADR-005 — Ciclo de vida dos tokens e sessões](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) (status: Aceito).

> **PENDENTE:** definir se também haverá vínculo com dispositivo.

### RN-AUTH-05 — Invalidação da sessão no logout

O logout deve impedir novas renovações da sessão encerrada.

Requisito relacionado: `RF-AUTH-05` em [Requisitos funcionais de Autenticação e Acessos](requisitos-funcionais.md).

### RN-AUTH-06 — Expiração do refresh token

O refresh token deve deixar de ser aceito após o término de sua validade.

Requisitos relacionados: `RF-AUTH-03` e `RF-AUTH-04` em [Requisitos funcionais de Autenticação e Acessos](requisitos-funcionais.md).

Referência relacionada: [ADR-005 — Ciclo de vida dos tokens e sessões](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) (status: Aceito).

> **PENDENTE:** aprovar a duração. O HLD legado do módulo propõe validade de 1 dia, substituindo a proposta de 1 hora do documento legado de requisitos.

### RN-AUTH-07 — Rejeição de refresh token revogado

O refresh token revogado não deve permitir a renovação do acesso.

Requisitos relacionados: `RF-AUTH-03` e `RF-AUTH-04` em [Requisitos funcionais de Autenticação e Acessos](requisitos-funcionais.md).

### RN-AUTH-08 — Rejeição de refresh token comprometido

O refresh token identificado como comprometido não deve permitir a renovação do acesso.

Requisitos relacionados: `RF-AUTH-03` e `RF-AUTH-04` em [Requisitos funcionais de Autenticação e Acessos](requisitos-funcionais.md).

Referência relacionada: [ADR-005 — Ciclo de vida dos tokens e sessões](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) (status: Aceito).

O [ADR-005](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) determina a rotação a cada renovação bem-sucedida e a revogação da cadeia da sessão quando um refresh token substituído for reutilizado.

### RN-AUTH-31 — Sessão expirada impede renovação

A renovação do acesso deve ser negada quando a sessão estiver expirada, mesmo que o refresh token ainda esteja dentro da validade.

Requisito relacionado: `RF-AUTH-04` em [Requisitos funcionais de Autenticação e Acessos](requisitos-funcionais.md).

Referência relacionada: [ADR-005 — Ciclo de vida dos tokens e sessões](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) (status: Aceito).

> **PENDENTE:** aprovar a duração da sessão. O HLD legado do módulo propõe 1 hora.

### RN-AUTH-32 — Sessão encerrada ou comprometida impede renovação

A renovação do acesso deve ser negada quando a sessão estiver encerrada ou marcada como comprometida.

Requisito relacionado: `RF-AUTH-04` em [Requisitos funcionais de Autenticação e Acessos](requisitos-funcionais.md).

### RN-AUTH-33 — Renovação não estende a sessão

A renovação do acesso não deve alterar a validade da sessão.

Requisito relacionado: `RF-AUTH-04` em [Requisitos funcionais de Autenticação e Acessos](requisitos-funcionais.md).

### ~~RN-AUTH-34 — Extensão da sessão por confirmação de atividade~~ (descontinuada)

> **Descontinuada** pelo [ADR-005 — Ciclo de vida dos tokens e sessões](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md): a sessão passa a ser deslizante, renovada pelo uso, e não existe mais confirmação de atividade. O identificador não deve ser reutilizado.

Texto original, mantido por histórico: a confirmação explícita de atividade deve estender a validade da sessão a partir do momento da confirmação.

Requisito relacionado: `RF-AUTH-23` em [Requisitos funcionais de Autenticação e Acessos](requisitos-funcionais.md).

### ~~RN-AUTH-35 — Confirmação negada após expiração~~ (descontinuada)

> **Descontinuada** pelo [ADR-005 — Ciclo de vida dos tokens e sessões](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md): sem confirmação de atividade, não há confirmação a negar. O identificador não deve ser reutilizado.

Texto original, mantido por histórico: a confirmação de atividade deve ser negada quando a sessão já estiver expirada.

Requisito relacionado: `RF-AUTH-23` em [Requisitos funcionais de Autenticação e Acessos](requisitos-funcionais.md).

### ~~RN-AUTH-36 — Solicitação de confirmação antes do término~~ (descontinuada)

> **Descontinuada** pelo [ADR-005 — Ciclo de vida dos tokens e sessões](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md): o backend não emite mais aviso de expiração nem solicita confirmação de atividade. O identificador não deve ser reutilizado.

Texto original, mantido por histórico: o usuário deve ser solicitado a confirmar sua atividade antes do término da sessão.

Requisito relacionado: `RF-AUTH-23` em [Requisitos funcionais de Autenticação e Acessos](requisitos-funcionais.md).

> **PENDENTE:** revisar `RN-AUTH-31`, `RN-AUTH-32` e `RN-AUTH-33` conforme o [ADR-005 — Ciclo de vida dos tokens e sessões](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md), que faz a renovação criar nova sessão quando a anterior tiver sido encerrada por inatividade ou pelo teto e renovar a janela de inatividade quando a sessão estiver ativa. A revisão deve definir também se requisições autenticadas são negadas após o encerramento da sessão, mesmo com access token dentro da validade. Registrar em task própria.

## Redefinição de senha

### RN-AUTH-09 — Validade da comprovação de redefinição

A comprovação usada para redefinir a senha deve possuir validade limitada.

Requisito relacionado: `RF-AUTH-07` em [Requisitos funcionais de Autenticação e Acessos](requisitos-funcionais.md).

Referência relacionada: [ADR-014 — Recuperação de senha com código de seis dígitos](../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md) (status: Aceito).

O [ADR-014](../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md) fixa em 10 minutos a validade do código e do `resetToken`.

> **PENDENTE:** revisar `RN-AUTH-09` para distinguir o código de seis dígitos e o `resetToken`, que o [ADR-014](../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md) define como credenciais separadas, cada uma com validade e situação de uso próprias.

### RN-AUTH-10 — Invalidação após redefinição de senha

A conclusão da redefinição de senha deve invalidar as sessões anteriores do usuário.

Requisito relacionado: `RF-AUTH-08` em [Requisitos funcionais de Autenticação e Acessos](requisitos-funcionais.md).

Referência relacionada: [contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), operação `resetPassword`, que revoga todas as sessões e refresh tokens do usuário.

Na alteração autenticada de senha (`RF-AUTH-24`, operação `changePassword`), a regra vale para as demais sessões: elas e os seus refresh tokens são invalidados, e a sessão em que a alteração foi feita continua ativa. Decisão de 2026-10-21 do responsável pela [TASK-AUTH-032 — Implementar a alteração de senha autenticada](../../09-tasks/backend/task-auth-032-alterar-senha-autenticada.md).

### RN-AUTH-11 — Uso único da comprovação de redefinição

A comprovação usada para redefinir a senha deve ser aceita uma única vez.

Requisito relacionado: `RF-AUTH-07` em [Requisitos funcionais de Autenticação e Acessos](requisitos-funcionais.md).

Referência relacionada: [ADR-014 — Recuperação de senha com código de seis dígitos](../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md) (status: Aceito).

> **PENDENTE:** distribuir entre `RN-AUTH-09` e `RN-AUTH-11` as condições definidas pelo [ADR-014](../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md): uso único do `resetToken`, limite de cinco tentativas para o código e invalidação do código anterior a cada novo envio.

## Primeiro acesso

As regras desta seção decorrem da decisão do Tech Lead de 2026-10-06 e do [ADR-026 — Convite e credencial temporária](../../02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md) (status: Aceito). O comportamento está na [FEAT-AUTH-009 — Primeiro acesso com senha temporária](features/feat-auth-009-primeiro-acesso-com-senha-temporaria.md).

### RN-AUTH-38 — Troca obrigatória no primeiro acesso

Uma sessão iniciada com a senha temporária só permite trocar a senha, consultar a identidade do usuário autenticado e encerrar a sessão, até que a troca seja concluída.

Requisito relacionado: `RF-AUTH-26` em [Requisitos funcionais de Autenticação e Acessos](requisitos-funcionais.md).

### RN-AUTH-39 — Validade da senha temporária

A senha temporária vale por 24 horas a partir da emissão e pode ser usada em mais de um login até a primeira troca. Ela deixa de valer na troca concluída, no reenvio do convite e no cancelamento do convite.

Requisito relacionado: `RF-AUTH-26` em [Requisitos funcionais de Autenticação e Acessos](requisitos-funcionais.md).

### RN-AUTH-40 — Nova senha diferente da temporária

A nova senha escolhida no primeiro acesso não pode ser igual à senha temporária.

Requisito relacionado: `RF-AUTH-26` em [Requisitos funcionais de Autenticação e Acessos](requisitos-funcionais.md).

## Autorização

### RN-AUTH-12 — Perfil obrigatório

Cada usuário deve possuir ao menos um perfil válido.

Requisito relacionado: `RF-AUTH-09` em [Requisitos funcionais de Autenticação e Acessos](requisitos-funcionais.md).

Referências relacionadas: [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) e [ADR-013 — Identidade e papéis na autenticação](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md) (status: Aceito).

> **PENDENTE:** validar a obrigatoriedade do perfil indicada pela fonte legada e definir qual módulo mantém sua fonte de verdade.

O [ADR-013](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md) define `roles` como lista aberta de códigos de perfil, em minúsculas, com `admin` como único código garantido. Perfis são cadastrados no Serviço de Usuários, conforme a revisão de 2026-10-02 do [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md).

### RN-AUTH-13 — Avaliação de permissão

As permissões aplicáveis devem ser avaliadas em cada operação protegida.

Requisito relacionado: `RF-AUTH-09` em [Requisitos funcionais de Autenticação e Acessos](requisitos-funcionais.md).

Referências relacionadas: [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) e [ADR-019 — Respostas e erros de autorização](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) (status: Aceito).

Uma permissão pode ser irrestrita ou condicional a um escopo, conforme o [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) e a [matriz de permissões de Estrutura Organizacional](../estrutura-organizacional/matriz-de-permissoes.md).

> **PENDENTE:** definir o vocabulário do escopo. A matriz cita "próprio usuário, equipe, setor, propriedade e cadeia de gestão" e mantém "Definir escopo da consulta" como observação em cada ação condicional.

> **PENDENTE:** definir como a hierarquia e a cadeia de gestão, tratadas como área própria na matriz, participam da avaliação do escopo.

## Bloqueio por tentativas inválidas

### RN-AUTH-14 — Aplicação do bloqueio

O usuário deve ser bloqueado quando atingir o limite vigente de tentativas consecutivas de autenticação inválida.

Requisito relacionado: `RF-AUTH-06` em [Requisitos funcionais de Autenticação e Acessos](requisitos-funcionais.md).

O limite vigente é de 5 tentativas inválidas consecutivas, de qualquer origem. A contagem é zerada pelo login bem-sucedido, pelo fim do bloqueio, por 15 minutos sem nova tentativa inválida e pela redefinição de senha concluída, conforme o [ADR-041 — Bloqueio de login por tentativas inválidas](../../02-arquitetura/adrs/ADR-041-bloqueio-de-login-por-tentativas-invalidas.md).

### RN-AUTH-15 — Duração limitada do bloqueio

O bloqueio por tentativas inválidas deve possuir duração limitada.

Requisito relacionado: `RF-AUTH-06` em [Requisitos funcionais de Autenticação e Acessos](requisitos-funcionais.md).

O bloqueio dura 5 minutos. Ele termina antes disso quando a pessoa conclui a redefinição de senha, conforme o [ADR-041 — Bloqueio de login por tentativas inválidas](../../02-arquitetura/adrs/ADR-041-bloqueio-de-login-por-tentativas-invalidas.md).

## Auditoria de login

### RN-AUTH-16 — Registro de tentativa de login

Cada tentativa de login deve gerar um evento de auditoria, independentemente do resultado.

Requisito relacionado: `RF-AUTH-10` em [Requisitos funcionais de Autenticação e Acessos](requisitos-funcionais.md).

## Auditoria e notificação de bloqueio

### RN-AUTH-17 — Registro de bloqueio

Cada bloqueio por tentativas inválidas deve gerar um evento de auditoria.

Requisito relacionado: `RF-AUTH-11` em [Requisitos funcionais de Autenticação e Acessos](requisitos-funcionais.md).

### RN-AUTH-18 — Registro de desbloqueio

Cada desbloqueio deve gerar um evento distinto do evento de bloqueio.

Requisito relacionado: `RF-AUTH-12` em [Requisitos funcionais de Autenticação e Acessos](requisitos-funcionais.md).

### RN-AUTH-19 — Momento da notificação de bloqueio

O suporte deve ser notificado somente quando o bloqueio for efetivado.

Requisito relacionado: `RF-AUTH-13` em [Requisitos funcionais de Autenticação e Acessos](requisitos-funcionais.md).

> **PENDENTE:** confirmar o canal, os destinatários e o conteúdo mínimo da notificação.

## Auditoria de senha

### RN-AUTH-20 — Registro da solicitação de redefinição

Cada solicitação de redefinição de senha deve gerar um evento de auditoria.

Requisito relacionado: `RF-AUTH-14` em [Requisitos funcionais de Autenticação e Acessos](requisitos-funcionais.md).

### RN-AUTH-21 — Registro da conclusão da redefinição

Cada redefinição de senha concluída deve gerar um evento de auditoria.

Requisito relacionado: `RF-AUTH-15` em [Requisitos funcionais de Autenticação e Acessos](requisitos-funcionais.md).

### RN-AUTH-22 — Registro da alteração de senha

Cada alteração de senha realizada por usuário autenticado deve gerar um evento de auditoria.

Requisito relacionado: `RF-AUTH-16` em [Requisitos funcionais de Autenticação e Acessos](requisitos-funcionais.md).

### RN-AUTH-23 — Registro de falha na redefinição

Cada falha no uso da comprovação de redefinição deve gerar um evento de auditoria.

Requisito relacionado: `RF-AUTH-17` em [Requisitos funcionais de Autenticação e Acessos](requisitos-funcionais.md).

## Auditoria de tokens e sessão

### RN-AUTH-24 — Registro da emissão de tokens

Cada emissão de tokens deve gerar um evento de auditoria.

Requisito relacionado: `RF-AUTH-18` em [Requisitos funcionais de Autenticação e Acessos](requisitos-funcionais.md).

### RN-AUTH-25 — Registro de logout

Cada solicitação de logout processada deve gerar um evento de auditoria.

Requisito relacionado: `RF-AUTH-20` em [Requisitos funcionais de Autenticação e Acessos](requisitos-funcionais.md).

### RN-AUTH-26 — Registro da renovação de tokens

Cada tentativa de renovação de tokens deve gerar um evento de auditoria.

Requisito relacionado: `RF-AUTH-19` em [Requisitos funcionais de Autenticação e Acessos](requisitos-funcionais.md).

### ~~RN-AUTH-37 — Registro da confirmação de atividade~~ (descontinuada)

> **Descontinuada** pelo [ADR-005 — Ciclo de vida dos tokens e sessões](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md): sem confirmação de atividade, não há solicitação nem confirmação a auditar. O identificador não deve ser reutilizado.

Texto original, mantido por histórico: cada solicitação e cada confirmação de atividade da sessão devem gerar um evento de auditoria.

Requisito relacionado: `RF-AUTH-25` em [Requisitos funcionais de Autenticação e Acessos](requisitos-funcionais.md).

## Auditoria e notificação de acesso negado

### RN-AUTH-28 — Registro de acesso negado

Cada tentativa de acesso negado a recurso protegido deve gerar um evento de auditoria.

Requisito relacionado: `RF-AUTH-21` em [Requisitos funcionais de Autenticação e Acessos](requisitos-funcionais.md).

### RN-AUTH-29 — Classificação do acesso negado

O evento de acesso negado deve distinguir falha de autenticação de falta de autorização.

Requisito relacionado: `RF-AUTH-21` em [Requisitos funcionais de Autenticação e Acessos](requisitos-funcionais.md).

Referência relacionada: [ADR-019 — Respostas e erros de autorização](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) (status: Aceito).

> **PENDENTE:** atualizar as regras e o contrato para refletir a distinção definida pelo [ADR-019](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md): HTTP 401 com `AUTH_ACCESS_TOKEN_FAILED` para falha de autenticação e HTTP 403 com `FORBIDDEN` para credencial válida sem permissão.

### RN-AUTH-30 — Limite para notificação de acesso negado

O suporte deve ser notificado quando tentativas de acesso negado excederem o limite vigente na janela definida.

Requisito relacionado: `RF-AUTH-22` em [Requisitos funcionais de Autenticação e Acessos](requisitos-funcionais.md).

> **PENDENTE:** validar a proposta legada de mais de 5 ocorrências em 5 minutos, o agrupamento por usuário ou endereço IP e o comportamento para origens compartilhadas.

## Pendências de contrato

O identificador `RN-AUTH-27` permanece reservado. A indicação do resultado da invalidação no evento de logout foi reclassificada como atributo do contrato de eventos e não constitui regra de negócio.

> **PENDENTE:** definir no contrato de eventos como o resultado da invalidação da sessão será representado no evento de logout.

> **PENDENTE:** validar a nomenclatura dos eventos no contrato correspondente. A fonte legada cita `usuario_bloqueado`, `usuario_desbloqueado`, `senha_reset_solicitada`, `senha_alterada`, `senha_reset_falha`, `token_emitido`, `token_renovado`, `logout`, `acesso_negado_autenticacao` e `acesso_negado_autorizacao`. O HLD legado do módulo mantém `token_renovado` como referência de negócio e acrescenta nomes técnicos, listados na seção de auditoria do [HLD do módulo de Autenticação e Acessos](hld-do-modulo.md).

## Referências

- [Overview de Autenticação e Acessos](README.md)
- [Requisitos funcionais de Autenticação e Acessos](requisitos-funcionais.md)
- [HLD do módulo de Autenticação e Acessos](hld-do-modulo.md)
- [Contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml)
- [Módulo — Autenticação e Acessos](../../00-governanca/areas/modulo-autenticacao-e-acessos.md), com o índice completo do módulo

---

**Área:** [Produto](../../00-governanca/areas/area-produto.md) · **Módulo:** [Autenticação e Acessos](../../00-governanca/areas/modulo-autenticacao-e-acessos.md)
