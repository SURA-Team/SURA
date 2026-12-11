---
tipo: task
status: obsoleto
identificador: TASK-ARQ-009
modulo: arquivos
area: frontend
atualizado_em: 2026-11-12
tags:
  - tipo/task
  - status/obsoleto
  - area/frontend
  - modulo/arquivos
---

# TASK-ARQ-009 — Atualizar o envio de arquivo conforme a revisão de telas

Substituída pela spec specs/001-envio-e-previa-de-arquivo/ (ADR-039).

## Objetivo

Atualizar no aplicativo o envio de arquivo em etapas, com os erros, o progresso do envio e o resultado da verificação, para ficar igual aos frames revisados na página REVIEW TELAS do Figma.

## Contexto

Categoria: frontend. Módulo: Arquivos.

A [TASK-ARQ-005](../../../docs/09-tasks/frontend/task-arq-005-telas-de-arquivos.md) implementou as telas de arquivos no aplicativo, e a [TASK-ARQ-007](../../../docs/09-tasks/frontend/task-arq-007-ler-o-arquivo-local-no-envio.md) corrigiu a leitura do arquivo local no envio. Depois disso, as telas foram revisadas no Figma, na página **REVIEW TELAS**, [seção ARQUIVOS → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-15862). Esta Task leva ao aplicativo a revisão destas telas:

- [ARQ 02.1 · Enviar — Arquivo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-16340)
- [ARQ 02.2 · Enviar — Detalhes](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-16414)
- [ARQ 02.3 · Enviar — Revisão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-16472)
- [ARQ 02.4 · Enviar — Descartar envio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-17402)
- [ARQ 02.5 · Enviar — Tipo não aceito](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-17417)
- [ARQ 02.6 · Enviar — Tamanho acima do máximo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-17496)
- [ARQ 02.7 · Enviar — Campos com erro de validação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-17575)
- [ARQ 02.8 · Enviar — Enviando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-17638)
- [ARQ 02.9 · Enviar — Enviado e em verificação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-17792)
- [ARQ 02.10 · Enviar — Arquivo liberado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-17832)
- [ARQ 02.11 · Enviar — Arquivo recusado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-17873)
- [ARQ 02.12 · Enviar — Falha no envio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-17712)
- [ARQ 02.13 · Enviar — Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-17410)
- [ARQ 02.14 · Enviar — Nenhum arquivo escolhido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-18147)
- [ARQ 02.15 · Enviar — Revisar dados do arquivo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-18226)

## Repositório e branch

- **Repositório:** `SURA-Team/sura-app`
- **Branch de trabalho:** `feature/task-arq-009-atualizar-o-envio-de-arquivo`
- **Branch base:** `dev`

## O que deve ser feito (escopo)

- Indicador de etapas (Arquivo, Detalhes, Revisão) com "Etapa X de 3 · cerca de 1 min" e aviso "Rascunho salvo";
- etapa de arquivo com a área para selecionar o arquivo, **Selecionar arquivo** e os formatos aceitos e o tamanho máximo;
- etapa de detalhes com o nome do arquivo;
- etapa de revisão com o nome, o tipo e o tamanho do arquivo;
- barra de ação fixa com Cancelar/Voltar e **Continuar** ou **Enviar arquivo**;
- erros de nenhum arquivo escolhido, tipo não aceito, tamanho acima do máximo, campos com erro e dados do arquivo a revisar;
- progresso do envio ("Enviando arquivo…", porcentagem, tamanho enviado e tempo restante) e falha no envio, com **Tentar enviar de novo** e os dados mantidos;
- resultado: enviado e em verificação (com **Enviar outro arquivo** e **Ver arquivos**), arquivo liberado (com **Ver arquivo**) e arquivo recusado (com **Enviar nova versão**);
- confirmação de descartar o envio (**Sim, descartar envio** e **Continuar envio**) e aviso de sem permissão para enviar.

## O que não deve ser feito (fora do escopo)

- Lista, busca e pré-visualização, tratadas nas TASK-ARQ-008 e 010;
- alteração e versões do arquivo, da [FEAT-ARQ-003](../../../docs/03-modulos/arquivos/features/feat-arq-003-alteracao-e-exclusao-de-arquivo.md), cujo recorte é `posterior`;
- mudanças no contrato ou no backend.

## Regras e referências

- Frames revisados na página REVIEW TELAS do Figma, listados no contexto;
- [FEAT-ARQ-001](../../../docs/03-modulos/arquivos/features/feat-arq-001-envio-de-arquivo.md), [FEAT-ARQ-002](../../../docs/03-modulos/arquivos/features/feat-arq-002-pre-visualizacao-de-arquivo.md) e [FEAT-ARQ-007](../../../docs/03-modulos/arquivos/features/feat-arq-007-busca-de-arquivos.md);
- [Especificação de UX/UI — Arquivos](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-arquivos.md);
- [Contrato OpenAPI de Arquivos](../../../docs/04-contratos/openapi/arquivos.openapi.yaml);
- [ADR-015](../../../docs/02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md) e [ADR-023](../../../docs/02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md).

## Requisitos técnicos

- Reaproveitar os serviços, o mock de cliente e os componentes já criados na [TASK-ARQ-005](../../../docs/09-tasks/frontend/task-arq-005-telas-de-arquivos.md);
- o binário vai direto ao armazenamento pela URL assinada, sem passar pelos serviços, conforme o ADR-015;
- o acesso de leitura não é guardado além de 15 minutos;
- o arquivo em verificação não tem pré-visualização;
- textos, cores, espaçamentos e componentes conforme os frames;
- barra de ação fixa no rodapé enquanto a tela rola, onde o frame a mostra.

## Dependências

Nenhuma Task bloqueante identificada.

## Critérios de aceite

- [ ] O envio segue as etapas dos frames ARQ 02.1 a 02.3.
- [ ] Sem arquivo escolhido, com tipo não aceito ou acima do tamanho máximo, o envio não avança e mostra o erro dos frames ARQ 02.14, 02.5 e 02.6, com o nome do arquivo e o motivo.
- [ ] Um nome inválido mostra o erro dos frames ARQ 02.7 e 02.15.
- [ ] Durante o envio, a tela mostra o progresso do frame ARQ 02.8.
- [ ] Uma falha no envio mostra o frame ARQ 02.12 e mantém os dados para tentar de novo.
- [ ] Depois do envio, a tela mostra o arquivo em verificação (ARQ 02.9) e, ao fim da verificação, o resultado liberado (ARQ 02.10) ou recusado (ARQ 02.11).
- [ ] Sair com o envio em andamento pede a confirmação do frame ARQ 02.4.
- [ ] Quem não pode enviar vê o aviso do frame ARQ 02.13.

## Pendências

> **PENDENTE:** **Tipos e tamanho aceitos.** Os frames ARQ 02.1, 02.5 e 02.6 só aceitam imagens JPEG, PNG, WebP e HEIC até 10 MB. A [FEAT-ARQ-001](../../../docs/03-modulos/arquivos/features/feat-arq-001-envio-de-arquivo.md) define JPEG, PNG, WebP e HEIC até 10 MB só para fotos e deixa pendentes os tipos, tamanhos e a retenção dos demais arquivos, como documentos e contratos; o [ADR-023](../../../docs/02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md) exige que cada tipo novo defina sua própria validação. Falta confirmar se a biblioteca de arquivos da rede aceita só imagens.

> **PENDENTE:** **Detalhes do envio.** A etapa de detalhes só pede o nome do arquivo. A [FEAT-ARQ-001](../../../docs/03-modulos/arquivos/features/feat-arq-001-envio-de-arquivo.md) deixa pendente quais detalhes são obrigatórios: o Mapa do Módulo, em revisão, prevê também categoria, vínculo e permissão de visualização. Falta confirmar se o nome basta.

> **PENDENTE:** **Resultado da verificação.** O frame ARQ 02.9 diz que a pessoa "será avisada" quando o arquivo for liberado, mas não há canal de aviso definido para o envio de arquivos. O frame ARQ 02.11 não mostra o motivo da recusa, que a [TASK-ARQ-005](../../../docs/09-tasks/frontend/task-arq-005-telas-de-arquivos.md) mostra, e oferece **Enviar nova versão**, mas versões de arquivo são da [FEAT-ARQ-003](../../../docs/03-modulos/arquivos/features/feat-arq-003-alteracao-e-exclusao-de-arquivo.md), cujo recorte é `posterior`. Falta definir o aviso, se o motivo aparece e se "nova versão" é só um novo envio.
