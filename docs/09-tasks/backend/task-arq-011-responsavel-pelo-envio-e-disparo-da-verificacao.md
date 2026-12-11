---
tipo: task
status: obsoleto
identificador: TASK-ARQ-011
modulo: arquivos
area: backend
atualizado_em: 2026-11-12
tags:
  - tipo/task
  - status/obsoleto
  - area/backend
  - modulo/arquivos
---

# TASK-ARQ-011 — Expor o responsável pelo envio e disparar a verificação ao fim do envio

Substituída pela spec specs/001-envio-e-previa-de-arquivo/ (ADR-039).

## Objetivo

Implementar no Serviço de Arquivos o nome do responsável pelo envio e as opções do filtro "Responsável pelo envio", e o disparo da verificação de quarentena ao fim do envio, conforme a TASK-DOC-076.

## Contexto

Categoria: backend. Módulo: Arquivos. Origem: levantamento de impactos da revisão de telas (Figma REVIEW TELAS, arquivo `3MlgOKlfzupVt9GX9dqxdw`) de 2026-10-28.

- As telas mostram "Enviado por <nome>" e o filtro "Responsável pelo envio". O contrato só tem `uploadedById` em `File` e o filtro `uploadedById` em `searchFiles`; no `sura-app`, `getFileUploaderOptions` devolve lista vazia no modo real.
- A verificação de quarentena não é disparada ao fim do envio: `application/quarantine.py:14` registra o gatilho como PENDENTE (TASK-ARQ-002), e a rotina `jobs/verify_quarantine.py:14` procura os envios concluídos a cada execução.

A TASK-DOC-076 decide como o nome e as opções chegam ao cliente e documenta o disparo da verificação.

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/files-api`
- **Branch de trabalho:** `backend/task-arq-011-responsavel-pelo-envio-e-disparo-da-verificacao`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

Conforme decidido na TASK-DOC-076:

- nome do responsável pelo envio em `searchFiles` e `getFile`, ou operação de opções do filtro "Responsável pelo envio", conforme o contrato;
- disparo da verificação de quarentena ao fim do envio, pelo mecanismo documentado, mantendo o modo *fail closed* do ADR-023.

## Fora do escopo

- Versionamento e "Enviar nova versão" (FEAT-ARQ-003 e FEAT-ARQ-006, `posterior`);
- o aviso de liberação ao usuário;
- o progresso do envio no cliente, na TASK-ARQ-012.

## Regras e referências

- [Contrato OpenAPI — Arquivos](../../../docs/04-contratos/openapi/arquivos.openapi.yaml), operações `searchFiles`, `getFile` e `createFile` e schema `File` (`uploadedById`);
- [FEAT-ARQ-001 — Envio de arquivo com detalhes](../../../docs/03-modulos/arquivos/features/feat-arq-001-envio-de-arquivo.md) e [FEAT-ARQ-007 — Busca de arquivos](../../../docs/03-modulos/arquivos/features/feat-arq-007-busca-de-arquivos.md);
- [ADR-023 — Verificação de conteúdo e antimalware dos arquivos](../../../docs/02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md);
- [ADR-015 — Fotos pelo Serviço de Arquivos](../../../docs/02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md);
- [Especificação de UX/UI — Arquivos](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-arquivos.md).

## Requisitos técnicos

- Respostas no envelope do contrato;
- parâmetro desconhecido recusado com HTTP 400 e `VALIDATION_ERROR` (ADR-011);
- a regra de visualização de `getFile` (foto de perfil só para quem a enviou) continua valendo;
- testes de contrato das operações alteradas.

## Dependências

- **Bloqueante:** TASK-DOC-076, com o contrato atualizado.
- **Destrava** a verificação contra a API real de [TASK-ARQ-008](../../../docs/09-tasks/frontend/task-arq-008-atualizar-a-lista-e-a-busca-de-arquivos.md) (filtro "Responsável pelo envio") e [TASK-ARQ-009](../../../docs/09-tasks/frontend/task-arq-009-atualizar-o-envio-de-arquivo.md).

## Critérios de aceite

- [ ] `searchFiles` e `getFile` devolvem o nome do responsável pelo envio, ou a operação de opções responde, conforme o contrato definido na TASK-DOC-076.
- [ ] As opções do filtro "Responsável pelo envio" não vêm vazias quando há arquivos enviados no alcance de quem consulta.
- [ ] A verificação de quarentena começa ao fim do envio pelo mecanismo documentado, sem esperar a próxima execução da rotina.
- [ ] Sem resultado da verificação no prazo do ADR-023, o arquivo continua sem ser liberado.
- [ ] Os testes de contrato cobrem o nome do responsável e o disparo da verificação.

## Pendências

> **PENDENTE:** forma de entregar o nome do responsável (campo em `File` ou operação de opções), fonte do nome no Serviço de Usuários e mecanismo de disparo da verificação, a decidir na TASK-DOC-076.

> **PENDENTE:** papel da rotina `verify_quarantine` depois do disparo (mantida como contingência ou removida), a registrar na TASK-DOC-076.
