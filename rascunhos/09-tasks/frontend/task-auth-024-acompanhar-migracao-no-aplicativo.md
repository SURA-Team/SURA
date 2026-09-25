---
tipo: task
status: rascunho
identificador: TASK-AUTH-024
modulo: autenticacao-e-acessos
area: frontend
atualizado_em: 2026-09-23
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

Módulo de Autenticação e Acessos, aplicativo React Native. O [ADR-010](../../../docs/02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md) e o [ADR-012](../../../docs/02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md) determinam corte único, sem período de compatibilidade.

Esta task é a outra metade da [TASK-AUTH-023](../../../docs/09-tasks/backend/task-auth-023-migrar-para-camelcase-e-api-v1.md) e depende dela: o backend é implantado primeiro, e o aplicativo logo em seguida. Entre as duas implantações o aplicativo antigo deixa de funcionar, e é por isso que a janela precisa ser curta e combinada.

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

- [ADR-010 — camelCase nos contratos públicos](../../../docs/02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md);
- [ADR-012 — Versionamento em /api/v1](../../../docs/02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md);
- [Contrato OpenAPI de Autenticação e Acessos](../../../docs/04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), atualizado pela [TASK-DOC-017](../../../docs/09-tasks/documentacao/task-doc-017-atualizar-contrato-openapi-autenticacao.md).

## Requisitos técnicos

- O prefixo `/api/v1` fica em um único ponto de configuração, e não repetido em cada chamada;
- nenhum código do aplicativo converte caixa de chave de API após esta entrega;
- a implantação ocorre depois da do backend, e não antes.

## Critérios de aceite

- [ ] Todas as chamadas do aplicativo usam `/api/v1`, com o prefixo definido em um único lugar.
- [ ] Uma busca no código por normalizador de caixa de chaves de API não retorna ocorrência.
- [ ] Os tipos e modelos refletem `camelCase` e compilam sem conversão intermediária.
- [ ] Login, renovação, logout e redefinição de senha funcionam contra o backend migrado.
- [ ] Os mocks e fixtures usam `camelCase` e `/api/v1`.
- [ ] A entrega foi implantada após a do backend.

## Pendências

Nenhuma.

---

**Área:** [Frontend](../../../docs/00-governanca/areas/area-frontend.md) · **Módulo:** [Autenticação e Acessos](../../../docs/00-governanca/areas/modulo-autenticacao-e-acessos.md)
