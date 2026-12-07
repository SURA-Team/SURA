---
tipo: task
status: aprovado
identificador: TASK-ARQ-003
execucao: concluida
modulo: arquivos
area: backend
atualizado_em: 2026-12-04
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-22
tags:
  - tipo/task
  - status/aprovado
  - execucao/concluida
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

- **Repositório:** `SURA-Team/SURA`, serviço `services/files-api`
- **Branch de trabalho:** `backend/task-arq-003-registrar-detalhes-e-liberar-pre-visualizacao`, no mesmo padrão das TASK-ARQ-001 e TASK-ARQ-002
- **Branch base:** `dev`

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
- [ADR-003 — Armazenamento de arquivos em buckets privados](../../02-arquitetura/adrs/ADR-003-armazenamento-de-arquivos-em-buckets-privados.md);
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

- [x] O registro do arquivo guarda os detalhes informados, o usuário que enviou e a data de envio.
- [x] O detalhe do arquivo informa a situação em verificação, liberado ou removido.
- [x] O pedido de acesso de leitura para arquivo em verificação é recusado.
- [x] O pedido de acesso de leitura sem permissão de visualização retorna HTTP 403 com `FORBIDDEN`.
- [x] O acesso de leitura emitido deixa de funcionar depois de 15 minutos.

> **Registro de execução (Henrique Gravi, 2026-10-20):**
>
> - Os detalhes, o responsável e a data de envio já eram gravados pelo `createFile` da TASK-ARQ-001. Esta Task os expõe pelo `getFile` (`GET /api/v1/files/{fileId}`), que responde em qualquer situação e nunca entrega conteúdo nem URL.
> - A pré-visualização é o `getFilePreviewUrl` (`GET /api/v1/files/{fileId}/preview-url`). Ela devolve o mesmo `ReadUrl` do `issueFileReadUrl`, com a mesma validade de 15 minutos e as mesmas recusas: 409 `FILE_IN_QUARANTINE` em verificação e 404 `FILE_NOT_FOUND` para inexistente ou removido. A diferença está em quem é autorizado.
> - As duas operações exigem `files.files.read`, resolvida pela Auth API pelo mesmo cliente do `createFile` (TASK-AUTH-018). A permissão é verificada antes da busca, e o 403 não revela se o arquivo existe nem a situação dele. Permissão só condicional a escopo também recebe 403, porque a avaliação de escopo do ADR-007 ainda não existe no serviço (*fail closed*).
> - A foto de perfil (`purpose: profilePhoto`) só é visualizada por quem a enviou, no detalhe e na pré-visualização: outra pessoa recebe 403 `FORBIDDEN`, com `requiredPermission: files.files.read` (ADR-019). Na pré-visualização, a recusa vem antes da verificação de quarentena, para não revelar a situação da foto. A regra foi pedida na revisão de código de Guilherme Fischer e confirmada por Eduardo Kipper em 2026-10-21 (SURA#78, commit `34ed29c`).
> - Os testes de contrato cobrem os critérios com a Auth API substituída por um resolvedor de teste, e os testes unitários do cliente da Auth API vêm da TASK-ARQ-001.
> - O critério dos 15 minutos foi verificado contra o armazenamento local (SeaweedFS 4.48, a mesma versão do `docker compose`), com `FILES_S3_INTEGRATION=1`. Os testes de integração enviam um JPEG pela URL de escrita, verificam que a pré-visualização é recusada em quarentena, liberam o arquivo pela verificação e confirmam que o acesso emitido pela pré-visualização funciona aos 14 minutos e é recusado pelo armazenamento aos 15 minutos e 30 segundos. Os 11 testes de integração de armazenamento do serviço passaram.

## Pendências

> **RESOLVIDA:** definir o repositório e a branch base. Em 03/10, Eduardo Kipper indicou o repositório `SURA` com a branch base `dev`, onde o Serviço de Arquivos foi criado pela TASK-ARQ-001. Texto original: definir o repositório e a branch base. O Serviço de Arquivos ainda não existe no repositório de backend.

> **PENDENTE:** definir quais detalhes são obrigatórios e os tipos aceitos além de fotos. Item `INV-001` do [Inventário de anotações da TASK-DOC-027](../documentacao/inventario-task-doc-027.md). A pendência não bloqueou a execução: a implementação segue o corpo aprovado no contrato de Arquivos, com `name` opcional e só imagens.

> **RESOLVIDA:** definir quem tem permissão de visualização enquanto as permissões por pasta, com recorte `posterior`, não existem. Decisão de Eduardo Kipper em 2026-10-21, registrada no `getFile` e no `getFilePreviewUrl` do contrato de Arquivos: até existirem as permissões por pasta da FEAT-ARQ-005, quem tem `files.files.read` sem escopo visualiza qualquer arquivo; a foto de perfil só é visualizada por quem a enviou, e os demais recebem HTTP 403; quem só tem a permissão condicional a escopo recebe HTTP 403 (*fail closed*). Texto original: definir quem tem permissão de visualização enquanto as permissões por pasta, com recorte `posterior`, não existem.
