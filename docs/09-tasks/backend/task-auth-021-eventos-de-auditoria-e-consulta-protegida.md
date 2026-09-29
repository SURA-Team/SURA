---
tipo: task
status: aprovado
identificador: TASK-AUTH-021
modulo: autenticacao-e-acessos
area: backend
atualizado_em: 2026-09-29
aprovado_por: Eduardo Kipper
aprovado_em: 2026-09-29
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/autenticacao-e-acessos
---

# TASK-AUTH-021 — Emitir os eventos de auditoria e proteger a consulta

## Objetivo

Emitir os eventos de auditoria nas categorias definidas, restringir a consulta por permissão própria e registrar a própria consulta como evento.

## Contexto

Módulo de Autenticação e Acessos. O [ADR-008](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md) define três categorias de registro, o que nunca pode ser gravado e a regra de que quem consulta a auditoria também fica registrado.

## Escopo

- Classificar cada evento emitido em segurança, alteração de cadastro ou log técnico;
- registrar usuário, ação, recurso, resultado, data e hora e identificador de correlação;
- exigir permissão específica de auditoria para consultar ou exportar;
- emitir evento de auditoria a cada consulta e a cada exportação de auditoria;
- garantir que senha, token bruto, código de recuperação e `resetToken` nunca sejam gravados.

## Fora do escopo

- Arquivamento e retenção, tratados na [TASK-INFRA-001](../infraestrutura/task-infra-001-arquivar-auditoria-em-s3-com-object-lock.md);
- formato dos nomes e campos, tratado na [TASK-AUTH-023](../../09-tasks/backend/task-auth-023-migrar-para-camelcase-e-api-v1.md);
- processo de preservação formal por investigação.

## Regras e referências

- [ADR-008 — Retenção e integridade da auditoria](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md);
- [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), quanto à permissão de auditoria;
- [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md), `RN-AUTH-29`, que exige separar falha de autenticação de falta de autorização;
- [ADR-005 — Ciclo de vida dos tokens e sessões](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md), quanto ao evento de segurança da reutilização de refresh token.

## Dependências

Bloqueada por:

- [TASK-DOC-031 — Registrar papéis e permissões no contrato de Estrutura Organizacional](../documentacao/task-doc-031-registrar-papeis-e-permissoes-no-contrato-de-estrutura.md), que registra o código da permissão de auditoria;
- [TASK-AUTH-018 — Resolver permissões em Estrutura Organizacional com cache e fail closed](task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md), que resolve essa permissão como as demais.

Relacionada: [TASK-INFRA-001 — Arquivar a auditoria no S3 com Object Lock](../infraestrutura/task-infra-001-arquivar-auditoria-em-s3-com-object-lock.md), que arquiva os eventos emitidos aqui.

## Requisitos técnicos

- A permissão de auditoria é distinta de qualquer permissão de operação e é resolvida como as demais, conforme o ADR-007;
- a emissão do evento não pode bloquear a resposta da operação auditada;
- eventos de log técnico não recebem dado pessoal além do estritamente necessário ao diagnóstico;
- endereço IP e identificador de usuário são gravados nos eventos de segurança e tratados como dado pessoal.

## Critérios de aceite

- [ ] Um login bem-sucedido, um login com falha e uma autorização negada geram eventos distintos, na categoria de segurança.
- [ ] Uma alteração de cadastro gera evento na categoria de alterações de cadastro.
- [ ] Todo evento contém usuário, ação, recurso, resultado, data e hora e identificador de correlação.
- [ ] Uma consulta à auditoria sem a permissão específica retorna HTTP 403 com `FORBIDDEN`.
- [ ] Uma consulta à auditoria com permissão gera, ela própria, um evento de auditoria identificando quem consultou.
- [ ] Uma exportação de auditoria gera evento com quem exportou e o filtro aplicado.
- [ ] Nenhum evento contém senha, token bruto, código de recuperação ou `resetToken`, verificado sobre uma amostra de todos os tipos emitidos.
- [ ] HTTP 401 e HTTP 403 produzem eventos distinguíveis, atendendo `RN-AUTH-29`.

## Pendências

> **PENDENTE:** definir no contrato de autorização o código da permissão específica para consultar e exportar auditoria. O ADR-008 exige uma permissão própria, mas não define seu identificador. O registro é tratado na [TASK-DOC-031](../documentacao/task-doc-031-registrar-papeis-e-permissoes-no-contrato-de-estrutura.md).
