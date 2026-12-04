---
tipo: task
status: aprovado
identificador: TASK-AUTH-034
modulo: autenticacao-e-acessos
area: backend
atualizado_em: 2026-12-04
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-16
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/autenticacao-e-acessos
  - execucao/concluida
execucao: concluida
---

# TASK-AUTH-034 — Gravar a auditoria em log estruturado, e não no PostgreSQL

## Objetivo

Retirar a gravação dos eventos de auditoria do PostgreSQL da Auth API e passar a emiti-los como registros JSON estruturados na saída padrão, de onde a infraestrutura os leva ao serviço de logs centralizado e ao armazenamento de objetos com retenção imutável (WORM).

## Contexto

Módulo de Autenticação e Acessos. O [ADR-008](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md) define o serviço de logs centralizado como destino de consulta operacional e o armazenamento de objetos com retenção imutável (WORM), que nem a conta administrativa remove antes do prazo, como destino de retenção longa. O mesmo ADR rejeita a tabela de auditoria no PostgreSQL, porque a trilha ficaria sujeita a `UPDATE` e `DELETE` de quem tivesse acesso ao banco.

O código atual da Auth API diverge dessa decisão: a porta `AuditRepository` tem a implementação `PostgresAuditRepository`, que grava na tabela criada pela migração `20260529_14g_create_audit_events`, selecionada por `AUDIT_REPOSITORY_BACKEND=postgres`. Esta task corrige a divergência.

A divisão de responsabilidades fica assim:

| Parte | Responsável |
| --- | --- |
| Gerar o evento e escrevê-lo em JSON na saída padrão | Auth API, nesta task |
| Conteúdo, categorias e consulta protegida dos eventos | [TASK-AUTH-021](task-auth-021-eventos-de-auditoria-e-consulta-protegida.md) |
| Levar a saída ao serviço de logs centralizado, reter e arquivar com retenção imutável | [TASK-INFRA-001](../infraestrutura/task-infra-001-arquivar-auditoria-em-s3-com-object-lock.md) |

No ambiente local, conforme o [ADR-022](../../02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md), não há serviço de logs centralizado nem retenção imutável: os eventos aparecem na saída do processo ou em `docker logs`. O código é o mesmo nos dois ambientes; muda apenas quem lê a saída.

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/auth-api`
- **Branch base:** `dev`
- **Branch de trabalho:** `feature/task-auth-034-auditoria-em-log-estruturado`

## Escopo

- Criar uma implementação da porta `AuditRepository` que escreve cada `AuditEvent` como uma linha JSON na saída padrão, usando `build_log_record` do pacote `sura-common`;
- tornar essa implementação a opção de execução fora dos testes, no lugar de `postgres`;
- remover `PostgresAuditRepository`, o modelo de banco de auditoria e a opção `postgres` de `AUDIT_REPOSITORY_BACKEND`;
- remover a tabela de auditoria por nova migração Alembic, sem editar a migração existente;
- atualizar `infra/compose/.env.example` e os testes afetados.

## Fora do escopo

- Classificação dos eventos em categorias, campos obrigatórios e consulta protegida, tratados na [TASK-AUTH-021](task-auth-021-eventos-de-auditoria-e-consulta-protegida.md);
- nomes de campos em `camelCase`, tratados na [TASK-AUTH-023](task-auth-023-migrar-para-camelcase-e-api-v1.md);
- configuração do serviço de logs centralizado, dos grupos de log, da exportação e do bucket de arquivamento, tratada na [TASK-INFRA-001](../infraestrutura/task-infra-001-arquivar-auditoria-em-s3-com-object-lock.md);
- reprodução local do serviço de logs centralizado ou da retenção imutável, que o ADR-022 exclui do ambiente local.

## Regras e referências

- [ADR-008 — Retenção e integridade da auditoria](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md);
- [ADR-001 — Persistência por microsserviço](../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md);
- [ADR-022 — Ambiente de desenvolvimento local](../../02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md);
- [HLD geral do SURA, seção 9](../../02-arquitetura/hld/hld-geral-sura.md#9-observabilidade-e-auditoria).

## Dependências

Relacionadas:

- [TASK-AUTH-021 — Emitir os eventos de auditoria e proteger a consulta](task-auth-021-eventos-de-auditoria-e-consulta-protegida.md), que define o conteúdo dos eventos gravados aqui;
- [TASK-INFRA-001 — Arquivar a auditoria com retenção imutável](../infraestrutura/task-infra-001-arquivar-auditoria-em-s3-com-object-lock.md), que recebe a saída emitida aqui.

## Requisitos técnicos

- Cada evento ocupa exatamente uma linha JSON válida na saída padrão;
- o registro identifica que se trata de auditoria, para que a infraestrutura o distinga do log técnico;
- a gravação não pode bloquear a resposta da operação auditada;
- senha, token bruto, código de recuperação e `resetToken` nunca aparecem no registro, conforme o ADR-008;
- `InMemoryAuditRepository` permanece disponível para os testes.

## Critérios de aceite

- [x] Não existe mais `PostgresAuditRepository` nem modelo de banco de auditoria na Auth API.
- [x] `AUDIT_REPOSITORY_BACKEND=postgres` é recusado na inicialização com mensagem de configuração inválida.
- [x] Uma nova migração Alembic remove a tabela de auditoria, e a migração `20260529_14g_create_audit_events` permanece inalterada.
- [x] Um login bem-sucedido executado localmente produz uma linha JSON de auditoria na saída padrão, sem gravação no PostgreSQL.
- [x] Um teste unitário verifica que o registro emitido é JSON válido e identificado como auditoria.
- [x] Um teste verifica que nenhum registro emitido contém senha, token bruto, código de recuperação ou `resetToken`.
- [x] `infra/compose/.env.example` não oferece mais a opção `postgres` para a auditoria.
- [x] `ruff check` e `pytest` da Auth API passam.

## Pendências

> **PENDENTE:** definir como a infraestrutura separa os eventos de auditoria do log técnico no serviço de logs centralizado — por exemplo, grupos de log distintos ou filtro por campo —, já que as categorias têm retenções diferentes (5 anos e 90 dias). Impacta o formato exigido nesta task e a TASK-INFRA-001.

> **PENDENTE:** definir de onde a consulta protegida da TASK-AUTH-021 lê a auditoria depois que ela sai do PostgreSQL, por exemplo, a consulta do próprio serviço de logs centralizado. O ADR-008 não define o mecanismo de leitura.

> **RESOLVIDA (2026-10-16):** confirmar que nenhum ambiente hospedado guarda, na tabela de auditoria, eventos que precisem ser preservados antes da remoção. O responsável confirmou que a tabela só foi usada no ambiente local em Docker e que ainda não há ambiente hospedado.
