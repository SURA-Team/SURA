---
tipo: indice
status: em-revisao
area: frontend
atualizado_em: 2026-09-23
aprovado_por:
aprovado_em:
tags:
  - tipo/indice
  - status/em-revisao
  - area/frontend
---

# Área — Frontend

Reúne as tasks de implementação das interfaces, no aplicativo React Native e no futuro cliente desktop.

Busca sempre atualizada: `tag:#area/frontend`

## Tasks

| Task | Entrega | Situação |
| --- | --- | --- |
| [TASK-AUTH-019 — Identificador de dispositivo e desbloqueio local no aplicativo](../../09-tasks/frontend/task-auth-019-dispositivo-e-desbloqueio-local.md) | Geração do identificador e desbloqueio por biometria ou PIN | `rascunho` |
| [TASK-AUTH-020 — Remover a confirmação de atividade e aplicar a política de senha na interface](../../09-tasks/frontend/task-auth-020-remover-confirmacao-e-politica-de-senha-na-interface.md) | Remoção do diálogo de confirmação e validação de senha | `rascunho` |
| [TASK-AUTH-024 — Acompanhar no aplicativo a migração para camelCase e /api/v1](../../09-tasks/frontend/task-auth-024-acompanhar-migracao-no-aplicativo.md) | Ajuste de caminhos e remoção dos normalizadores de caixa | `rascunho` |
| [TASK-ORG-006 — Ajustar o aplicativo às decisões de Estrutura Organizacional](../../09-tasks/frontend/task-org-006-ajustes-do-aplicativo-de-estrutura.md) | Foto em duas etapas, presença, `ETag`, download e cargos | `rascunho` |

As Tasks estão em elaboração em `rascunhos/` e não valem como requisito até validação humana. Os identificadores `TASK-AUTH-001` a `TASK-AUTH-013` pertenceram a Tasks removidas do repositório e não devem ser reutilizados.

## O que o frontend precisa saber

A `TASK-AUTH-019` carrega uma responsabilidade que o backend não consegue verificar: o desbloqueio por biometria ou PIN antes do uso do refresh token. Conforme o [ADR-005](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md), o servidor apenas recebe um token válido, de modo que a proteção da janela de sete dias depende inteiramente do cliente.

A `TASK-AUTH-024` é a segunda metade da [TASK-AUTH-023](../../09-tasks/backend/task-auth-023-migrar-para-camelcase-e-api-v1.md) e precisa ser implantada **depois** dela.

## Onde estão as fontes

- Comportamento esperado: [Área — Produto](area-produto.md)
- Fluxos, estados e mensagens: [Área — UX/UI](area-ux-ui.md)
- Interface: [Área — Contratos](area-contratos.md)
- Decisões técnicas: [Área — Arquitetura](area-arquitetura.md)
- Índice completo das tasks: [Tasks do SURA](../../09-tasks/README.md)
- [Mapa das áreas](README.md)

## Pendências

> **PENDENTE:** o repositório não registra o arquivo do Figma nem o Design System do SURA, referências que as tasks de frontend precisam citar em vez de reproduzir.
