---
tipo: task
status: obsoleto
identificador: TASK-ORG-064
modulo:
  - estrutura-organizacional
  - usuarios
  - arquivos
area: frontend
atualizado_em: 2026-12-13
tags:
  - tipo/task
  - status/obsoleto
  - area/frontend
  - modulo/estrutura-organizacional
  - modulo/usuarios
  - modulo/arquivos
---

# TASK-ORG-064 — Implementar o mecanismo de rascunho dos formulários

Substituída pela spec [specs/014-rascunho-de-formularios/](../../../specs/014-rascunho-de-formularios/spec.md) (ADR-039).

## Objetivo

Implementar no aplicativo, sem alteração visual, o mecanismo que salva, restaura e descarta o rascunho dos formulários de cadastro, conforme decidido na TASK-DOC-056, para que as Tasks visuais que exibem "Rascunho salvo" possam ser concluídas.

## Contexto

Categoria: frontend (não visual). Módulos: Estrutura Organizacional, Usuários e Arquivos. Origem: levantamento de impactos da revisão de telas de 2026-10-28.

- Os frames da página REVIEW TELAS mostram "Rascunho salvo" nos cadastros, o que contradiz a decisão de 2026-10-08 de que "Cancelar sai sem salvar". A TASK-DOC-056 leva o ponto a UX e Produto e define armazenamento (no aparelho ou no servidor), validade, comportamento de **Cancelar**, tratamento de arquivo já escolhido e avaliação de LGPD.
- Seis Tasks visuais aprovadas exigem o rascunho: [TASK-ORG-030](../../../docs/09-tasks/frontend/task-org-030-atualizar-o-cadastro-de-propriedade.md), [TASK-ORG-037](../../../docs/09-tasks/frontend/task-org-037-atualizar-o-cadastro-de-setor.md), [TASK-ORG-042](../../../docs/09-tasks/frontend/task-org-042-atualizar-o-cadastro-de-cargo.md), [TASK-ORG-049](../../../docs/09-tasks/frontend/task-org-049-ajustar-os-cadastros-de-setor-e-de-cargo-sem-vinculos.md), [TASK-ARQ-009](../../../docs/09-tasks/frontend/task-arq-009-atualizar-o-envio-de-arquivo.md) e [TASK-USER-024](../../../docs/09-tasks/frontend/task-user-024-atualizar-o-convite-de-colaborador.md).
- Hoje o aplicativo não tem persistência de rascunho.

## Repositório e branch

- **Repositório:** `SURA-Team/sura-app`
- **Branch de trabalho:** `feature/task-org-064-mecanismo-de-rascunho-dos-formularios`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

- Mecanismo reutilizável de rascunho, conforme decidido na TASK-DOC-056: salvar, restaurar ao reabrir o formulário e limpar ao concluir o cadastro ou ao descartar;
- expiração do rascunho na validade definida na TASK-DOC-056;
- tratamento do arquivo já escolhido (foto ou arquivo geral), conforme a TASK-DOC-056;
- se a TASK-DOC-056 decidir rascunho no servidor, camada de serviço com implementação de mock e de API para as operações do contrato correspondente;
- testes automatizados do mecanismo.

## Fora do escopo

- O indicador "Rascunho salvo" e qualquer elemento visual, que ficam nas Tasks visuais citadas no contexto;
- ligar o mecanismo em cada formulário, que também fica nessas Tasks;
- a operação de servidor, se houver, que é do backend.

## Regras e referências

- TASK-DOC-056, que define o comportamento do rascunho;
- [Especificação de UX/UI — Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), seção 4.2;
- [Especificação de UX/UI — Usuários](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md), seção 4.2;
- [Especificação de UX/UI — Arquivos](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-arquivos.md), seção 4.2.

## Requisitos técnicos

- Não implementar antes da aprovação da decisão da TASK-DOC-056: armazenamento, validade, **Cancelar** e arquivo dependem dela;
- nenhum dado pessoal nem arquivo pode permanecer depois da validade definida.

## Dependências

- TASK-DOC-056, que decide o comportamento do rascunho;
- destrava os critérios de rascunho das TASK-ORG-030, 037, 042 e 049, da TASK-ARQ-009 e da TASK-USER-024, com links no contexto.

## Critérios de aceite

- [ ] Um formulário que usa o mecanismo, reaberto antes da validade definida na TASK-DOC-056, volta com os valores salvos.
- [ ] Concluir o cadastro ou descartar o rascunho remove o rascunho salvo.
- [ ] Depois da validade definida na TASK-DOC-056, o rascunho não é restaurado e os dados salvos são apagados, inclusive dados pessoais e arquivo escolhido.
- [ ] **Cancelar** se comporta como definido na TASK-DOC-056, coberto por teste automatizado.
- [ ] Os testes automatizados cobrem salvar, restaurar, expirar e limpar.

## Pendências

> **PENDENTE:** decisão da TASK-DOC-056 sobre armazenamento, validade, comportamento de **Cancelar**, arquivo já escolhido e LGPD.
