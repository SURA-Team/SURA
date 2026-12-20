---
tipo: task
status: obsoleto
identificador: TASK-ARQ-010
modulo: arquivos
area: frontend
atualizado_em: 2026-11-12
tags:
  - tipo/task
  - status/obsoleto
  - area/frontend
  - modulo/arquivos
---

# TASK-ARQ-010 — Atualizar a pré-visualização de arquivo conforme a revisão de telas

Substituída pela spec specs/001-envio-e-previa-de-arquivo/ (ADR-039).

## Objetivo

Atualizar no aplicativo a tela de pré-visualização de arquivo, com as informações do arquivo e todos os estados, para ficar igual aos frames revisados na página REVIEW TELAS do Figma.

## Contexto

Categoria: frontend. Módulo: Arquivos.

A [TASK-ARQ-005](../../../docs/09-tasks/frontend/task-arq-005-telas-de-arquivos.md) implementou as telas de arquivos no aplicativo, e a [TASK-ARQ-007](../../../docs/09-tasks/frontend/task-arq-007-ler-o-arquivo-local-no-envio.md) corrigiu a leitura do arquivo local no envio. Depois disso, as telas foram revisadas no Figma, na página **REVIEW TELAS**, [seção ARQUIVOS → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-15862). Esta Task leva ao aplicativo a revisão destas telas:

- [ARQ 03 · Pré-visualização](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-16546)
- [ARQ 03.1 · Pré-visualização — Formato não suportado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-16590)
- [ARQ 03.2 · Pré-visualização — Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-17913)
- [ARQ 03.3 · Pré-visualização — Em verificação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-17949)
- [ARQ 03.4 · Pré-visualização — Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-17996)
- [ARQ 03.5 · Pré-visualização — Acesso expirado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-18031)
- [ARQ 03.6 · Pré-visualização — Arquivo indisponível](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-18066)
- [ARQ 03.7 · Pré-visualização — Erro de carregamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-18101)

## Repositório e branch

- **Repositório:** `SURA-Team/sura-app`
- **Branch de trabalho:** `feature/task-arq-010-atualizar-a-pre-visualizacao-de-arquivo`
- **Branch base:** `dev`

## O que deve ser feito (escopo)

- Topo com o nome do arquivo, o tipo e a data de envio;
- área de pré-visualização do arquivo;
- bloco "Informações", com tipo e data de envio;
- formato não suportado ("Pré-visualização indisponível");
- arquivo em verificação ("A pré-visualização aparece quando o arquivo for liberado");
- estados de carregando, sem permissão (com **Voltar para arquivos**), acesso expirado (com **Solicitar novo acesso**), arquivo indisponível e erro de carregamento (com **Tentar novamente**).

## O que não deve ser feito (fora do escopo)

- Download do arquivo, que não tem fonte aprovada;
- lista, busca e envio, tratados nas TASK-ARQ-008 e 009;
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

- [ ] A pré-visualização segue o frame ARQ 03.
- [ ] Um formato sem pré-visualização mostra o frame ARQ 03.1, com as informações do arquivo.
- [ ] Um arquivo em verificação não abre na pré-visualização e mostra o frame ARQ 03.3.
- [ ] Com o acesso temporário expirado, o conteúdo deixa de aparecer e a tela mostra o frame ARQ 03.5, que permite pedir um novo acesso.
- [ ] Cada estado (carregando, sem permissão, arquivo indisponível e erro de carregamento) aparece na situação correspondente, como nos frames ARQ 03.2, 03.4, 03.6 e 03.7.

## Pendências

> **PENDENTE:** **Tipos com pré-visualização.** A [FEAT-ARQ-002](../../../docs/03-modulos/arquivos/features/feat-arq-002-pre-visualizacao-de-arquivo.md) deixa pendente quais tipos de arquivo têm pré-visualização, e a [TASK-ARQ-005](../../../docs/09-tasks/frontend/task-arq-005-telas-de-arquivos.md) registrou a mesma pendência. Falta defini-los para saber quando mostrar o frame ARQ 03.1.

> **PENDENTE:** **Arquivo HEIC.** O frame ARQ 03.1 usa um arquivo HEIC como exemplo de formato não suportado. Pelo [ADR-015](../../../docs/02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md), a imagem HEIC é convertida para JPEG no envio, então um arquivo guardado como HEIC não deveria existir. Falta confirmar se a conversão vale para os arquivos da rede ou só para as fotos.
