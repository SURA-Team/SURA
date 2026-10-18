---
tipo: task
status: rascunho
identificador: TASK-AUTH-023
modulo: autenticacao-e-acessos
area: backend
atualizado_em: 2026-10-18
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
  - area/backend
  - modulo/autenticacao-e-acessos
  - execucao/concluida
execucao: concluida
---

# TASK-AUTH-023 — Migrar o auth-api para camelCase e /api/v1

## Objetivo

Converter o `auth-api` para `camelCase` e expor suas rotas sob `/api/v1`, em corte único, sem período de compatibilidade.

## Contexto

Módulo de Autenticação e Acessos. O [ADR-010](../../02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md) e o [ADR-012](../../02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md) decidem as duas mudanças e determinam que sejam feitas **na mesma entrega**, como uma alteração coordenada de backend e cliente.

Não há alias, prazo de convivência nem aceitação simultânea dos dois formatos. Entre a implantação do backend e a do aplicativo o sistema fica inconsistente — aceitável enquanto não houver usuário em produção, e por isso a janela precisa ser curta.

## Escopo

- Converter parâmetros, corpos e respostas de `PascalCase` para `camelCase`;
- converter campos e nomes dos eventos de auditoria para `camelCase`, mantendo o idioma de cada nome;
- expor todas as rotas sob `/api/v1`, removendo as rotas sem prefixo;
- aplicar o mesmo prefixo às chamadas internas que o serviço expuser a outros serviços;
- coordenar a implantação com a [TASK-AUTH-024](../frontend/task-auth-024-acompanhar-migracao-no-aplicativo.md).

## Fora do escopo

- Atualização do contrato OpenAPI, tratada na [TASK-DOC-017](../documentacao/task-doc-017-atualizar-contrato-openapi-autenticacao.md);
- correção de `RNF-AUD-09` e dos HLDs, tratada na [TASK-DOC-020](../documentacao/task-doc-020-corrigir-acervo-conforme-adr-010-e-adr-012.md);
- prefixo do WebSocket, que pertence ao módulo de Chat;
- validação estrita, tratada na [TASK-AUTH-025](task-auth-025-validacao-estrita-http-400.md).

## Regras e referências

- [ADR-010 — camelCase nos contratos públicos](../../02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md);
- [ADR-012 — Versionamento em /api/v1](../../02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md);
- [ADR-011 — Validação HTTP 400 segura e estrita](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md), quanto à ordem de implantação;
- [HLD do módulo de Autenticação e Acessos, seções 7 e 10](../../03-modulos/autenticacao-e-acessos/hld-do-modulo.md#7-interfaces).

## Requisitos técnicos

- O backend é implantado **antes** do aplicativo, conforme a regra de ordem de implantação do ADR-011;
- não há rota sem prefixo respondendo após a migração, nem redirecionamento;
- nenhum campo é aceito nos dois formatos;
- eventos de auditoria já gravados permanecem no formato antigo e não são reescritos: a trilha histórica passa a ter duas convenções, e isso é esperado;
- a conversão de nomes de evento preserva o significado, sem renomear conceitos.

## Critérios de aceite

- [x] Toda rota do `auth-api` responde sob `/api/v1` e a mesma rota sem prefixo retorna HTTP 404.
- [x] Nenhum corpo de requisição ou de resposta contém chave em `PascalCase`.
- [x] Uma requisição enviando chave em `PascalCase` é recusada, e não silenciosamente aceita.
- [x] Os eventos de auditoria emitidos após a migração têm nomes e campos em `camelCase`.
- [x] Eventos gravados antes da migração permanecem intactos.
- [ ] A implantação do backend precedeu a do aplicativo, registrada na ordem do pipeline.
- [ ] O contrato OpenAPI vigente e a implementação coincidem, verificado por teste de contrato.

## Pendências

A entrega está no [SURA-Team/SURA#65](https://github.com/SURA-Team/SURA/pull/65), que recebeu merge na `dev` em 2026-10-18. Os critérios 1 a 5 são verificados pelos testes `test_api_v1_camel_case_contract.py` e `test_PostgresAuditRepository.py` do `auth-api`. A Task foi concluída com os critérios 6 e 7 em aberto, por decisão de Eduardo Kipper em 2026-10-18.

> **Registro — critério 5.** O critério foi verificado no SURA#65 pelo `test_PostgresAuditRepository.py`, com a auditoria ainda gravada na tabela `audit_events`. Depois disso, a [TASK-AUTH-034](task-auth-034-gravar-auditoria-em-log-estruturado.md) levou a auditoria para log estruturado e removeu a tabela e esse teste. Por decisão de Eduardo Kipper em 2026-10-18, o critério continua marcado.

> **PENDENTE:** registrar que a implantação do backend precedeu a do aplicativo (critério 6). O `cd.yml` do `SURA` ainda não implanta o `auth-api`, e o aplicativo fica em outro repositório, na [TASK-AUTH-024](../frontend/task-auth-024-acompanhar-migracao-no-aplicativo.md). A ordem só pode ser registrada na primeira implantação real.

> **PENDENTE:** fazer o contrato OpenAPI vigente e a implementação coincidirem (critério 7). O teste de contrato confirma que nenhuma chave implementada está fora do contrato, mas três campos obrigatórios do contrato ainda não são devolvidos, e o teste os lista em `LACUNAS_FORA_DO_ESCOPO`:
>
> - `user.roles` no login e `user.email` em `/auth/me`, tratados na [TASK-AUTH-026](task-auth-026-unificar-usuario-autenticado-e-papeis.md);
> - `passwordChangeRequired` no login e no refresh, previsto no [ADR-026](../../02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md) e tratado na [TASK-AUTH-036](task-auth-036-devolver-password-change-required-no-login-e-no-refresh.md).
