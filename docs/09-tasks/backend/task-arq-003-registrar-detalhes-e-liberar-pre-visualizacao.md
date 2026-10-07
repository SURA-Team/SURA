---
tipo: task
status: aprovado
identificador: TASK-ARQ-003
execucao:
modulo: arquivos
area: backend
atualizado_em: 2026-10-07
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-07
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/arquivos
---

# TASK-ARQ-003 — Registrar os detalhes do arquivo e liberar a pré-visualização

## Objetivo

Implementar no Serviço de Arquivos os detalhes do arquivo no envio, a consulta do detalhe e o acesso de pré-visualização com verificação de permissão, conforme a FEAT-ARQ-001 e a FEAT-ARQ-002.

## Contexto

Categoria: backend. Módulo: Arquivos.

A [FEAT-ARQ-001 — Envio de arquivo com detalhes](../../03-modulos/arquivos/features/feat-arq-001-envio-de-arquivo.md) e a [FEAT-ARQ-002 — Pré-visualização de arquivo](../../03-modulos/arquivos/features/feat-arq-002-pre-visualizacao-de-arquivo.md) fazem parte do recorte do MVP. A [TASK-ARQ-001](task-arq-001-servico-de-arquivos-envio-e-ciclo-de-vida.md) implementa o envio em duas etapas e as URLs de leitura, e a [TASK-ARQ-002](task-arq-002-quarentena-e-verificacao-de-conteudo.md), a quarentena. Esta Task acrescenta os detalhes e a verificação de permissão na leitura. As operações entram no contrato pela [TASK-DOC-040](../documentacao/task-doc-040-completar-contrato-de-arquivos-para-as-features.md).

No ambiente local, o armazenamento pode usar mock, conforme o [ADR-021](../../02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md), e a varredura antimalware usa a implementação simulada definida na TASK-ARQ-002, conforme a seção "Dependência externa sem integração definida" do mesmo ADR.

## Repositório e branch

- **Repositório:** PENDENTE
- **Branch de trabalho:** `feature/task-arq-003-detalhes-e-pre-visualizacao`
- **Branch base:** PENDENTE

## O que deve ser feito (escopo)

- Guardar no registro do arquivo os detalhes informados no envio, o responsável pelo envio e a data de envio;
- expor a situação do arquivo como em verificação, liberado ou removido;
- implementar a consulta do detalhe do arquivo;
- emitir o acesso temporário de leitura só para arquivo liberado e só para quem tem permissão de visualização;
- verificar a permissão por meio da Auth API.

## O que não deve ser feito (fora do escopo)

- Envio em duas etapas, URLs assinadas, conversão de HEIC, limpeza de órfãos e quarentena, tratados nas TASK-ARQ-001 e TASK-ARQ-002;
- alteração, exclusão, pastas, etiquetas, histórico e permissões por pasta, cujo recorte é `posterior`.

## Regras e referências

- FEAT-ARQ-001 e FEAT-ARQ-002;
- [ADR-003 — Armazenamento de arquivos no Amazon S3](../../02-arquitetura/adrs/ADR-003-armazenamento-de-arquivos-no-amazon-s3.md);
- [ADR-015 — Fotos pelo Serviço de Arquivos](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md);
- [ADR-023 — Verificação de conteúdo e antimalware dos arquivos](../../02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md).

## Requisitos técnicos

- O acesso de leitura vale 15 minutos, conforme o ADR-015;
- nenhum acesso de leitura é emitido para arquivo em quarentena, conforme o ADR-023;
- o responsável pelo envio é o usuário autenticado, e não um campo informado pelo cliente.

## Dependências

Bloqueada por: [TASK-DOC-040](../documentacao/task-doc-040-completar-contrato-de-arquivos-para-as-features.md), [TASK-ARQ-001](task-arq-001-servico-de-arquivos-envio-e-ciclo-de-vida.md) e [TASK-ARQ-002](task-arq-002-quarentena-e-verificacao-de-conteudo.md).

Desbloqueia: [TASK-ARQ-005](../frontend/task-arq-005-telas-de-arquivos.md).

## Critérios de aceite

- [ ] O registro do arquivo guarda os detalhes informados, o usuário que enviou e a data de envio.
- [ ] O detalhe do arquivo informa a situação em verificação, liberado ou removido.
- [ ] O pedido de acesso de leitura para arquivo em verificação é recusado.
- [ ] O pedido de acesso de leitura sem permissão de visualização retorna HTTP 403 com `FORBIDDEN`.
- [ ] O acesso de leitura emitido deixa de funcionar depois de 15 minutos.

## Pendências

> **PENDENTE:** definir o repositório e a branch base. O Serviço de Arquivos ainda não existe no repositório de backend.

> **PENDENTE:** definir quais detalhes são obrigatórios e os tipos aceitos além de fotos. Item `INV-001` do [Inventário de anotações da TASK-DOC-027](../documentacao/inventario-task-doc-027.md).

> **PENDENTE:** definir quem tem permissão de visualização enquanto as permissões por pasta, com recorte `posterior`, não existem.
