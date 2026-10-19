---
tipo: task
status: rascunho
identificador: TASK-AUTH-024
modulo: autenticacao-e-acessos
area: frontend
atualizado_em: 2026-10-19
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
  - area/frontend
  - modulo/autenticacao-e-acessos
---

# TASK-AUTH-024 — Acompanhar no aplicativo a migração para camelCase e /api/v1

## Objetivo

Ajustar o aplicativo para consumir as rotas sob `/api/v1` em `camelCase`, removendo os normalizadores de caixa existentes.

## Contexto

Módulo de Autenticação e Acessos, aplicativo React Native. O [ADR-010](../../02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md) e o [ADR-012](../../02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md) determinam corte único, sem período de compatibilidade.

Esta task é a outra metade da [TASK-AUTH-023](../backend/task-auth-023-migrar-para-camelcase-e-api-v1.md) e depende dela: o backend é implantado primeiro, e o aplicativo logo em seguida. Entre as duas implantações o aplicativo antigo deixa de funcionar, e é por isso que a janela precisa ser curta e combinada.

## Escopo

- Apontar as chamadas para `/api/v1`;
- remover os normalizadores de `PascalCase` para `camelCase` e os mapeamentos por recurso;
- ajustar tipos e modelos que refletiam o formato antigo;
- revisar os mocks e fixtures usados em desenvolvimento e em testes.

## Fora do escopo

- Alteração do backend, tratada na TASK-AUTH-023;
- política de senha e remoção da confirmação de atividade, tratadas na [TASK-AUTH-020](task-auth-020-remover-confirmacao-e-politica-de-senha-na-interface.md);
- desenho de telas, que não muda com esta entrega.

## Regras e referências

- [ADR-010 — camelCase nos contratos públicos](../../02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md);
- [ADR-012 — Versionamento em /api/v1](../../02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md);
- [Contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), atualizado pela [TASK-DOC-017](../documentacao/task-doc-017-atualizar-contrato-openapi-autenticacao.md).

## Requisitos técnicos

- O prefixo `/api/v1` fica em um único ponto de configuração, e não repetido em cada chamada;
- nenhum código do aplicativo converte caixa de chave de API após esta entrega;
- a implantação ocorre depois da do backend, e não antes.

## Critérios de aceite

- [x] Todas as chamadas do aplicativo usam `/api/v1`, com o prefixo definido em um único lugar.
- [x] Uma busca no código por normalizador de caixa de chaves de API não retorna ocorrência.
- [x] Os tipos e modelos refletem `camelCase` e compilam sem conversão intermediária.
- [ ] Login, renovação, logout e redefinição de senha funcionam contra o backend migrado.
- [x] Os mocks e fixtures usam `camelCase` e `/api/v1`.
- [ ] A entrega foi implantada após a do backend.

## Pendências

- **Registro — entrega.** O código está no [SURA-Team/sura-app#33](https://github.com/SURA-Team/sura-app/pull/33), que recebeu merge na `dev` em 2026-10-19, depois da TASK-AUTH-023 (SURA-Team/SURA#65, na `dev` em 2026-10-18). Evidências dos critérios marcados:
  - critério 1: o prefixo fica em `API_PATH_PREFIX` (`src/config/env.js`) e é aplicado só em `buildUrl` (`src/services/http/client.js`); uma URL base com caminho é recusada, para o prefixo não sair duplicado;
  - critério 2: `normalize-login-response.js` virou `parse-session-response.js`, que só escolhe campos; um `git grep` por normalizador de caixa, `PascalCase`, `SessionExpires`, `Email:`, `ResetToken` e `toCamel` em `src` não retorna ocorrência;
  - critério 3: `npx tsc --noEmit` sem erros e 480 testes passando;
  - critério 5: o login mockado devolve os campos de `SessionTokens` em camelCase (inclusive a janela de sessão e `passwordChangeRequired`), e os erros mockados da redefinição seguem o contrato; os mocks não montam URL, e o prefixo vale para todas as chamadas reais.

> **PENDENTE — critério 4.** Em teste local contra o `auth-api` migrado, pelo ponto de entrada da TASK-INFRA-018, o login feito a partir do aplicativo em modo web chegou a `POST /api/v1/auth/login`, mas foi recusado com HTTP 400 `VALIDATION_ERROR` em `deviceIdentifier`: na web o aplicativo não envia o identificador de dispositivo, e isso não tem Task no `docs-sura`. Com o identificador, o login devolveu 200 com exatamente os campos lidos pelo aplicativo. As rotas de renovação, logout e redefinição respondem pelo ponto de entrada, mas não foram exercidas pelo aplicativo. O critério pode ser verificado no aplicativo nativo (Expo Go ou emulador), que envia o identificador. A redefinição em três etapas é escopo da TASK-AUTH-027 e da TASK-AUTH-033. Responsável: Eduardo Kipper.

> **PENDENTE — critério 6.** Não há pipeline que implante o `auth-api` nem o aplicativo, como registrado na TASK-AUTH-023, que removeu o critério equivalente por esse motivo. Aqui, a ordem foi respeitada só nos merges na `dev`. Decidir se o critério é removido, como na TASK-AUTH-023, ou se espera o deploy real. Responsável: Eduardo Kipper.

---

**Área:** [Frontend](../../00-governanca/areas/area-frontend.md) · **Módulo:** [Autenticação e Acessos](../../00-governanca/areas/modulo-autenticacao-e-acessos.md)
