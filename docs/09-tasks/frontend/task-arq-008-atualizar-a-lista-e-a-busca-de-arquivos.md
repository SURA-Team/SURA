---
tipo: task
status: aprovado
identificador: TASK-ARQ-008
modulo: arquivos
area: frontend
atualizado_em: 2026-11-16
tags:
  - tipo/task
  - status/aprovado
  - area/frontend
  - modulo/arquivos
---

# TASK-ARQ-008 — Atualizar a lista e a busca de arquivos conforme a revisão de telas

## Objetivo

Atualizar no aplicativo a tela de lista e busca de arquivos, com os filtros, a ordenação e todos os estados, para ficar igual aos frames revisados na página REVIEW TELAS do Figma.

## Contexto

Categoria: frontend. Módulo: Arquivos.

A [TASK-ARQ-005](../../../docs/09-tasks/frontend/task-arq-005-telas-de-arquivos.md) implementou as telas de arquivos no aplicativo, e a [TASK-ARQ-007](../../../docs/09-tasks/frontend/task-arq-007-ler-o-arquivo-local-no-envio.md) corrigiu a leitura do arquivo local no envio. Depois disso, as telas foram revisadas no Figma, na página **REVIEW TELAS**, [seção ARQUIVOS → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-15862). Esta Task leva ao aplicativo a revisão destas telas:

- [ARQ 01 · Lista](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-15863)
- [ARQ 01.1 · Lista — Filtros abertos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-16026)
- [ARQ 01.2 · Lista — Sem resultados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-16213)
- [ARQ 01.3 · Lista — Vazio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-16257)
- [ARQ 01.4 · Lista — Erro de carregamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-16296)
- [ARQ 01.5 · Lista — Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-16637)
- [ARQ 01.6 · Lista — Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-16698)
- [ARQ 01.7 · Filtros — Opções do filtro](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-16742)
- [ARQ 01.8 · Lista — Filtrada](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-16939)
- [ARQ 01.9 · Filtros — Período de datas inválido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-17046)
- [ARQ 01.10 · Lista — Cartão em verificação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-17238) (saiu das telas da busca pela [DEC-011](https://suricatotask.lovable.app/decisoes))

## Repositório e branch

- **Repositório:** `SURA-Team/sura-app`
- **Branch de trabalho:** `feature/task-arq-008-atualizar-a-lista-e-a-busca-de-arquivos`
- **Branch base:** `dev`

## O que deve ser feito (escopo)

- Busca de arquivo e botão **Filtros**;
- total de arquivos e ordenação ("Ordenar: Mais recentes");
- card de cada arquivo com nome, data de envio e tipo, sem selo de situação, porque a busca só devolve arquivos liberados;
- paginação com "Mostrando X de Y arquivos" e "Mostrar mais";
- painel "Filtrar arquivos" com tipo de arquivo, responsável pelo envio e data de envio (De e Até), **Limpar** e "Ver N arquivos";
- lista filtrada com os filtros aplicados, cada um removível, e **Limpar filtros**;
- erro de período inválido ("A data inicial não pode ser maior que a final");
- botão fixo **Enviar arquivo** no rodapé;
- estados de carregando, vazio (com **Enviar arquivo**), sem resultados (com **Limpar busca**), erro de carregamento (com **Tentar novamente**) e sem permissão (com **Voltar ao início**).

## O que não deve ser feito (fora do escopo)

- Envio e pré-visualização, tratados nas TASK-ARQ-009 e 010;
- alteração, exclusão, pastas, etiquetas, histórico e permissões por pasta, cujo recorte é `posterior`;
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

- [ ] A lista, os cards, a paginação e o botão fixo seguem o frame ARQ 01.
- [ ] O painel de filtros, as opções e a lista filtrada seguem os frames ARQ 01.1, 01.7 e 01.8, e cada filtro aplicado pode ser removido.
- [ ] Uma data inicial maior que a final mostra o erro do frame ARQ 01.9 e não filtra.
- [ ] Cada estado (carregando, vazio, sem resultados, erro de carregamento e sem permissão) aparece na situação correspondente, como nos frames ARQ 01.2 a 01.6.

> **Registro — critério do ARQ 01.10.** O critério "Um arquivo em verificação aparece com a situação do frame ARQ 01.10" saiu por decisão da UX/UI de 2026-11-16, na [DEC-011](https://suricatotask.lovable.app/decisoes) do Suricato (q1): o contrato de Arquivos só devolve arquivos liberados em `searchFiles`, e o frame sai das telas da busca. Na mesma decisão (q2), o título do sem permissão (ARQ 01.6) é "Você não tem acesso a esta área".

## Pendências

> **PENDENTE:** **Tipos e tamanho aceitos.** O filtro de tipo do frame ARQ 01.7 só oferece JPEG, PNG, WebP e HEIC. A [FEAT-ARQ-001](../../../docs/03-modulos/arquivos/features/feat-arq-001-envio-de-arquivo.md) define JPEG, PNG, WebP e HEIC até 10 MB só para fotos e deixa pendentes os tipos, tamanhos e a retenção dos demais arquivos, como documentos e contratos; o [ADR-023](../../../docs/02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md) exige que cada tipo novo defina sua própria validação. Falta confirmar se a biblioteca de arquivos da rede aceita só imagens.

> **PENDENTE:** **Ordenação.** O frame ARQ 01 mostra "Ordenar: Mais recentes", mas os frames não mostram as outras opções de ordenação. Falta confirmar quais opções existem e se o contrato da busca as aceita.
