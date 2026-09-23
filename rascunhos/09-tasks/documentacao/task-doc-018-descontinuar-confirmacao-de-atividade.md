---
tipo: task
status: rascunho
identificador: TASK-DOC-018
modulo: autenticacao-e-acessos
area: documentacao
atualizado_em: 2026-09-23
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
  - area/documentacao
  - modulo/autenticacao-e-acessos
---

# TASK-DOC-018 — Descontinuar a confirmação de atividade no acervo

## Objetivo

Descontinuar, em todos os documentos afetados, a confirmação de atividade da sessão, substituída pela sessão deslizante do ADR-005.

## Contexto

Módulo de Autenticação e Acessos. A confirmação de atividade não é apenas uma proposta: ela foi implementada e está registrada em uma Feature Spec, três regras de negócio, um requisito funcional e três seções do HLD do módulo. O [ADR-005](../../../docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) a descontinua.

Descontinuar não é apagar: os identificadores permanecem registrados como descontinuados e não podem ser reutilizados, conforme o [Guia para agentes de IA](../../../docs/00-governanca/guia-para-agentes-de-ia.md#10-identificadores-e-rastreabilidade).

## Escopo

| Documento | Ação |
|---|---|
| [Regras de negócio de Autenticação e Acessos](../../../docs/03-modulos/autenticacao-e-acessos/regras-de-negocio.md) | Marcar `RN-AUTH-34`, `RN-AUTH-36` e `RN-AUTH-37` como descontinuadas, citando o ADR-005 |
| [Requisitos funcionais de Autenticação e Acessos](../../../docs/03-modulos/autenticacao-e-acessos/requisitos-funcionais.md) | Marcar `RF-AUTH-25` como descontinuado |
| [FEAT-AUTH-003 — Confirmação de atividade da sessão](../../../docs/03-modulos/autenticacao-e-acessos/features/feat-auth-003-confirmacao-de-atividade-da-sessao.md) | Alterar `status` para `obsoleto` e registrar o motivo |
| [FEAT-AUTH-001 — Login por e-mail e senha](../../../docs/03-modulos/autenticacao-e-acessos/features/feat-auth-001-login-por-email-e-senha.md) | Remover a menção à janela de confirmação e atualizar a pendência das validades, resolvida pelo ADR-005 |
| [FEAT-AUTH-004 — Encerramento de sessão](../../../docs/03-modulos/autenticacao-e-acessos/features/feat-auth-004-encerramento-de-sessao.md) | Remover o critério de aceite que exercita a confirmação após logout |
| [Overview de Autenticação e Acessos](../../../docs/03-modulos/autenticacao-e-acessos/README.md) | Atualizar a linha de Sessão e a de funcionalidades |
| [Área — UX/UI](../../../docs/00-governanca/areas/area-ux-ui.md) | Remover a confirmação de atividade da pendência de documentação de fluxos |

## Fora do escopo

- HLD geral e HLD do módulo, tratados na [TASK-DOC-019](task-doc-019-corrigir-hlds-conforme-adr-005-e-adr-007.md);
- contrato OpenAPI, tratado na [TASK-DOC-017](task-doc-017-atualizar-contrato-openapi-autenticacao.md);
- remoção do código, tratada na [TASK-AUTH-015](../backend/task-auth-015-sessao-deslizante.md) e na [TASK-AUTH-020](../frontend/task-auth-020-remover-confirmacao-e-politica-de-senha-na-interface.md).

## Regras e referências

- [ADR-005 — Ciclo de vida dos tokens e sessões](../../../docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md), seção "Sobre o acervo existente";
- [Convenções do vault Obsidian](../../../docs/00-governanca/convencoes-do-vault-obsidian.md), quanto a `status: obsoleto` e às tags correspondentes.

## Entregáveis

Versões atualizadas dos sete documentos, em `rascunhos/`, espelhando o caminho de destino.

## Critérios de aceite

- [ ] `RN-AUTH-34`, `RN-AUTH-36`, `RN-AUTH-37` e `RF-AUTH-25` constam como descontinuados, cada um citando `ADR-005`.
- [ ] Nenhum dos quatro identificadores foi removido do arquivo nem reatribuído a outro conteúdo.
- [ ] FEAT-AUTH-003 tem `status: obsoleto`, a tag `status/obsoleto` e o motivo registrado.
- [ ] FEAT-AUTH-001 não menciona janela de confirmação e sua pendência sobre validades cita o ADR-005 como resolvida.
- [ ] FEAT-AUTH-004 não possui critério de aceite referente à confirmação de atividade.
- [ ] O Overview do módulo descreve a sessão como deslizante, com os valores do ADR-005.
- [ ] Uma busca por "confirmação de atividade" em `docs/03-modulos/autenticacao-e-acessos/` retorna apenas ocorrências marcadas como descontinuadas.

## Pendências

Nenhuma.

---

**Área:** [Documentação](../../../docs/00-governanca/areas/area-documentacao.md) · **Módulo:** [Autenticação e Acessos](../../../docs/00-governanca/areas/modulo-autenticacao-e-acessos.md)
