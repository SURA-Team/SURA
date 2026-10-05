---
tipo: requisito-nao-funcional
aliases:
  - Requisitos não funcionais — Autenticação e Acessos
  - RNF de Autenticação e Acessos
status: aprovado
modulo: autenticacao-e-acessos
area: arquitetura
atualizado_em: 2026-10-05
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-05
tags:
  - tipo/requisito-nao-funcional
  - status/aprovado
  - modulo/autenticacao-e-acessos
  - area/arquitetura
---

# Requisitos não funcionais — Autenticação e Acessos

## Controle do documento

| Campo | Valor |
| --- | --- |
| Status | Em revisão |
| Data da revisão | 2026-09-21 |
| Fonte inicial | Documento legado `REQUISITOS - Módulo de Autenticação e Acesso.pdf` |
| Fonte complementar | Documento legado `Protótipo de Alto Nível`, versão 1.0 de 05/03/2026, refletido no [HLD do módulo de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/hld-do-modulo.md) |
| Escopo | Qualidades e restrições técnicas específicas do módulo |

Cada requisito registra uma única qualidade ou restrição verificável. A numeração é sequencial dentro de cada categoria, e métricas ou decisões ainda não aprovadas permanecem marcadas como `PENDENTE`.

## Segurança

### RNF-SEG-01 — Proibição de senha em texto puro

As senhas não devem ser armazenadas em texto puro.

### RNF-SEG-02 — Proteção das credenciais em trânsito

Toda comunicação que transporte credenciais ou tokens deve utilizar HTTPS com TLS em versão aprovada pela política de segurança.

> **PENDENTE:** confirmar a versão mínima e os conjuntos criptográficos permitidos. A fonte legada indica TLS 1.2 ou superior.

### RNF-SEG-03 — Verificação criptográfica dos tokens

Os tokens devem possuir proteção criptográfica que permita verificar sua integridade e autenticidade antes do uso.

Referência relacionada: [ADR-005 — Ciclo de vida dos tokens e sessões](../adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) (status: Aceito).

> **PENDENTE:** definir algoritmos, chaves, rotação e distribuição da verificação. O HLD legado do módulo propõe HS256 para o access token.

### RNF-SEG-04 — Consistência da autorização

O controle de acesso deve aplicar de forma consistente o modelo de autorização aprovado em todas as operações protegidas.

Referências relacionadas: `RN-AUTH-13` em [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md) e [ADR-007 — Modelo de autorização](../adrs/ADR-007-modelo-de-autorizacao.md) (status: Aceito).

> **PENDENTE:** definir o modelo e o método de verificação de sua aplicação consistente.

### RNF-SEG-05 — Derivação criptográfica de senhas

As senhas devem ser armazenadas por meio de função de derivação adequada para senhas.

Referência relacionada: [ADR-006 — Proteção e armazenamento de senhas](../adrs/ADR-006-protecao-e-armazenamento-de-senhas.md) (status: Aceito).

> **PENDENTE:** definir algoritmo e parâmetros. O documento legado de requisitos indica `bcrypt`, e o HLD legado do módulo prefere Argon2id, ambos sem evidência de aprovação.

### RNF-SEG-06 — Menor privilégio

O acesso às operações protegidas deve respeitar o princípio do menor privilégio.

Referência relacionada: [ADR-007 — Modelo de autorização](../adrs/ADR-007-modelo-de-autorizacao.md) (status: Aceito).

### RNF-SEG-07 — Não enumeração nos motivos de falha

O motivo registrado para uma falha de login não deve revelar se o usuário existe.

Referência relacionada: [ADR-014 — Recuperação de senha com código de seis dígitos](../adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md) (status: Aceito), que aplica o mesmo princípio ao fluxo de redefinição.

O [ADR-019](../adrs/ADR-019-respostas-autorizacao.md) determina que a resposta HTTP 403 informe sempre `details.requiredPermission`. O vocabulário de permissões é público para os usuários internos autenticados do SURA, e o ganho de diagnóstico foi considerado superior ao risco de exposição.

### RNF-SEG-08 — Limite de tentativas de renovação

A renovação de tokens deve limitar a quantidade de tentativas por usuário e origem, sem emitir tokens quando o limite for excedido.

Medição: quantidade de tentativas aceitas por minuto para a mesma combinação de usuário e endereço IP.

Referências relacionadas: [ADR-005 — Ciclo de vida dos tokens e sessões](../adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) e [ADR-009 — Redis para limite de requisições e cache](../adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md) (status: Aceito).

O [contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml) define HTTP 429 com header `Retry-After` ao exceder o limite e HTTP 503 quando o limitador estiver indisponível, impedindo a operação.

> **PENDENTE:** aprovar a proposta do HLD legado do módulo para os valores: no máximo 5 tentativas por minuto por usuário e endereço IP; quando o usuário não for identificado, por endereço IP e identificador do refresh token.

### RNF-SEG-10 — Limite de tentativas e de reenvio do código de redefinição

A validação e o reenvio do código de redefinição de senha devem limitar a quantidade de tentativas e de pedidos por usuário e origem.

Medição: quantidade de tentativas e de reenvios aceitos na janela definida para a mesma combinação de usuário e endereço IP.

Referência relacionada: [ADR-014 — Recuperação de senha com código de seis dígitos](../adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md) (status: Aceito).

O [ADR-014](../adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md) fixa o código com validade de 10 minutos e até cinco tentativas, permite reenvio após 60 segundos com no máximo cinco pedidos em 15 minutos e determina que um novo código invalide o anterior.

O contrato separa os dois casos: o esgotamento das cinco tentativas do código retorna HTTP 400 com `PASSWORD_CODE_ATTEMPTS_EXCEEDED`, enquanto o excesso de requisições à rota retorna HTTP 429 com `AUTH_RATE_LIMIT_EXCEEDED`.

### RNF-SEG-09 — Armazenamento de tokens opacos por hash

Refresh tokens e comprovações de redefinição de senha não devem ser armazenados em seu valor original.

Referências relacionadas: [ADR-005 — Ciclo de vida dos tokens e sessões](../adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) e [ADR-014 — Recuperação de senha com código de seis dígitos](../adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md) (status: Aceito). O ADR-014 estende a exigência ao código de seis dígitos e ao `resetToken`.

> **PENDENTE:** aprovar a função de hash. O HLD legado do módulo propõe SHA-256 com pepper mantido em segredo gerenciado.

## Disponibilidade

### RNF-DISP-01 — Disponibilidade mensal do serviço

O serviço de autenticação deve cumprir a meta mensal de disponibilidade aprovada para o módulo.

Referência relacionada: [HLD geral](../hld/hld-geral-sura.md).

> **PENDENTE:** definir a meta mensal de disponibilidade e sua forma de medição. A fonte legada propõe 99,5%, mas ainda não existe acordo de nível de serviço (SLA) formal aprovado.

### RNF-DISP-02 — Continuidade diante de falhas

O serviço de autenticação deve atender à estratégia de continuidade aprovada para falhas de infraestrutura.

> **PENDENTE:** validar a exigência legada de redundância ou failover e definir o critério de continuidade.

### RNF-DISP-03 — Disponibilidade da emissão de tokens

A emissão de tokens deve permanecer disponível sob a carga aprovada para o módulo.

> **PENDENTE:** definir a carga e o critério objetivo de disponibilidade para a emissão.

### RNF-DISP-04 — Disponibilidade da validação de tokens

A validação de tokens deve permanecer disponível sob a carga aprovada para o módulo.

> **PENDENTE:** definir a carga e o critério objetivo de disponibilidade para a validação.

## Desempenho e escalabilidade

### RNF-DESP-01 — Tempo de resposta do login

O login deve cumprir a meta de tempo de resposta aprovada para o módulo.

> **PENDENTE:** validar a proposta legada de até 2 segundos e definir percentil, ponto de medição, carga simultânea e ambiente.

### RNF-DESP-02 — Tempo de validação de token

A validação de token deve cumprir a meta de tempo de resposta aprovada para o módulo.

> **PENDENTE:** validar a proposta legada de até 500 milissegundos e definir percentil, ponto de medição, carga e ambiente.

### RNF-DESP-03 — Escalabilidade horizontal

O módulo deve permitir crescimento horizontal para atender ao volume aprovado.

> **PENDENTE:** definir o volume de referência, o ambiente e o critério de aceitação da escalabilidade.

### RNF-DESP-04 — Validação do dimensionamento

O dimensionamento do módulo deve ser validado por teste de carga.

Medição: resultado do teste de carga executado com o perfil aprovado para o módulo.

> **PENDENTE:** definir o perfil de carga, o ambiente e os critérios de aprovação.

## Privacidade e LGPD

### RNF-LGPD-01 — Exclusão de senhas dos logs

Logs e eventos de auditoria não devem armazenar senhas.

### RNF-LGPD-02 — Tratamento de dados pessoais

O tratamento de dados pessoais deve seguir as diretrizes de privacidade e retenção aprovadas para o SURA.

Referência relacionada: [ADR-008 — Retenção e integridade da auditoria](../adrs/ADR-008-retencao-e-integridade-da-auditoria.md) (status: Aceito).

> **PENDENTE:** registrar a política aplicável e os prazos de retenção aprovados.

### RNF-LGPD-03 — Minimização dos tokens

Tokens devem conter somente informações necessárias à finalidade aprovada.

Referência relacionada: [ADR-005 — Ciclo de vida dos tokens e sessões](../adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) (status: Aceito).

> **PENDENTE:** definir o conteúdo permitido.

### RNF-LGPD-04 — Exclusão de tokens completos dos logs

Logs e eventos de auditoria não devem armazenar tokens completos.

### RNF-LGPD-05 — Minimização de dados pessoais nos logs

Logs e eventos de auditoria não devem armazenar dados pessoais além do necessário para a finalidade do registro.

Referência relacionada: [ADR-008 — Retenção e integridade da auditoria](../adrs/ADR-008-retencao-e-integridade-da-auditoria.md) (status: Aceito).

> **PENDENTE:** definir os dados permitidos por categoria de evento.

### RNF-LGPD-06 — Exclusão de segredos das notificações

Notificações ao suporte não devem conter segredos.

### RNF-LGPD-07 — Tratamento de identificador não reconhecido

Quando o usuário não for identificado, o identificador informado deve ser registrado de forma controlada.

> **PENDENTE:** definir se o identificador será mascarado, normalizado ou tratado de outra forma.

## Auditoria e rastreabilidade

### RNF-AUD-01 — Retenção dos registros

Os registros devem permanecer disponíveis pelo período definido na política organizacional.

Referência relacionada: [ADR-008 — Retenção e integridade da auditoria](../adrs/ADR-008-retencao-e-integridade-da-auditoria.md) (status: Aceito).

> **PENDENTE:** definir os períodos de retenção por categoria.

### RNF-AUD-02 — Rastreabilidade por usuário e origem

Eventos devem permitir rastrear ações por usuário e origem, quando aplicável.

> **PENDENTE:** definir em quais eventos o usuário e a origem são aplicáveis e como devem ser representados.

### RNF-AUD-03 — Integridade dos registros

Registros de auditoria devem ser protegidos contra alteração ou exclusão não autorizada.

Referência relacionada: [ADR-008 — Retenção e integridade da auditoria](../adrs/ADR-008-retencao-e-integridade-da-auditoria.md) (status: Aceito).

> **PENDENTE:** selecionar os controles técnicos e o nível de imutabilidade.

### RNF-AUD-04 — Menor privilégio nos registros

O acesso aos registros deve seguir o princípio do menor privilégio.

> **PENDENTE:** definir os perfis autorizados.

### RNF-AUD-05 — Sincronização de tempo

Os componentes que produzem eventos devem utilizar fonte de tempo sincronizada.

> **PENDENTE:** definir a fonte de tempo, a tolerância de desvio e a forma de verificação.

### RNF-AUD-06 — Formato estruturado

Logs devem utilizar formato estruturado em JSON.

### RNF-AUD-07 — Correlação entre serviços

Eventos devem permitir a correlação da sequência entre serviços e requisições.

### RNF-AUD-08 — Auditoria do acesso aos registros

Consultas e exportações relevantes de registros devem ser auditáveis.

> **PENDENTE:** definir quais operações administrativas exigem auditoria.

### RNF-AUD-09 — Campos obrigatórios

Eventos devem conter os campos mínimos definidos no schema oficial, com o nome do evento e o nome de cada campo em `camelCase`.

Referência relacionada: [ADR-010 — camelCase nos contratos públicos](../adrs/ADR-010-camel-case-contratos-publicos.md) (status: Aceito), que define `camelCase` para os nomes e os campos dos eventos de auditoria, sem exceção por superfície. Campos em português mantêm o idioma, como `dataHora`.

> **PENDENTE:** publicar o schema e suas regras de versionamento. A fonte legada propõe `timestamp`, tipo do evento, usuário quando aplicável, resultado, origem e identificador de correlação. O HLD legado do módulo acrescenta `userAgent`, `resource` e `metadata` sanitizada e propõe campos próprios para os eventos de renovação, listados na [seção 10 do HLD do módulo de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/hld-do-modulo.md#10-auditoria-e-observabilidade).

## Referências

- [HLD do módulo de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/hld-do-modulo.md)
- [Requisitos funcionais de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/requisitos-funcionais.md)
- [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md)
- [Módulo — Autenticação e Acessos](../../00-governanca/areas/modulo-autenticacao-e-acessos.md), com o índice completo do módulo

---

**Área:** [Arquitetura](../../00-governanca/areas/area-arquitetura.md) · **Módulo:** [Autenticação e Acessos](../../00-governanca/areas/modulo-autenticacao-e-acessos.md)
