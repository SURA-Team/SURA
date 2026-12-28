---
tipo: task
status: aprovado
identificador: TASK-ARQ-005
execucao: concluida
modulo: arquivos
area: frontend
atualizado_em: 2026-10-20
aprovado_por: Bianca Volpato
aprovado_em: 2026-10-20
tags:
  - tipo/task
  - status/aprovado
  - area/frontend
  - modulo/arquivos
  - execucao/concluida
---

# TASK-ARQ-005 — Implementar as telas de arquivos

## Objetivo

Implementar o envio de arquivo com detalhes, a pré-visualização e a busca de arquivos, conforme a FEAT-ARQ-001, a FEAT-ARQ-002 e a FEAT-ARQ-007.

## Contexto

Categoria: frontend. Módulo: Arquivos.

A [FEAT-ARQ-001](../../03-modulos/arquivos/features/feat-arq-001-envio-de-arquivo.md), a [FEAT-ARQ-002](../../03-modulos/arquivos/features/feat-arq-002-pre-visualizacao-de-arquivo.md) e a [FEAT-ARQ-007](../../03-modulos/arquivos/features/feat-arq-007-busca-de-arquivos.md) fazem parte do recorte do MVP. O envio em duas etapas já é usado pela foto da propriedade na [TASK-ORG-006](task-org-006-ajustes-do-aplicativo-de-estrutura.md). Esta Task generaliza o envio para os demais arquivos e acrescenta a pré-visualização e a busca, conforme a especificação da [TASK-UX-013](../ux-ui/task-ux-013-especificar-telas-de-arquivos.md).

## Repositório e branch

- **Repositório:** PENDENTE
- **Branch de trabalho:** `feature/task-arq-005-telas-de-arquivos`
- **Branch base:** PENDENTE

## O que deve ser feito (escopo)

- Componente de envio de arquivo com detalhes, reutilizável por outras telas, como o cadastro de usuário;
- acompanhamento da situação do arquivo até liberado ou recusado;
- pré-visualização de arquivo liberado;
- tela de busca de arquivos com filtros de tipo, responsável pelo envio e data de envio;
- estados especificados na TASK-UX-013.

## O que não deve ser feito (fora do escopo)

- Alteração, exclusão, pastas, etiquetas, histórico e permissões por pasta, cujo recorte é `posterior`.

## Regras e referências

- Feature Specs listadas no contexto;
- [ADR-015 — Fotos pelo Serviço de Arquivos](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md) e [ADR-023 — Verificação de conteúdo e antimalware dos arquivos](../../02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md);
- contrato do Serviço de Arquivos, completado pela [TASK-DOC-040](../documentacao/task-doc-040-completar-contrato-de-arquivos-para-as-features.md);
- especificação de UX/UI produzida pela TASK-UX-013.

## Requisitos técnicos

- O binário vai direto ao armazenamento pela URL assinada, sem passar pelos serviços, conforme o ADR-015;
- o acesso de leitura não é guardado além de 15 minutos;
- o arquivo em verificação não tem pré-visualização.

## Dependências

Bloqueada por: [TASK-UX-013](../ux-ui/task-ux-013-especificar-telas-de-arquivos.md), [TASK-ARQ-003](../backend/task-arq-003-registrar-detalhes-e-liberar-pre-visualizacao.md) e [TASK-ARQ-004](../backend/task-arq-004-implementar-busca-de-arquivos.md).

Desbloqueia: [TASK-USER-008](task-user-008-telas-de-usuarios.md), que reutiliza o componente de envio.

## Critérios de aceite

- [x] Um arquivo enviado aparece como em verificação e, depois de liberado, como liberado.
- [x] Um arquivo recusado mostra a mensagem do motivo.
- [x] Um arquivo liberado abre na pré-visualização.
- [x] Um arquivo em verificação não abre na pré-visualização.
- [x] A busca por texto e os filtros restringem o resultado.
- [x] Cada estado especificado na TASK-UX-013 aparece na situação correspondente.

## Pendências

> **PENDENTE:** definir o repositório e a branch base, e se as telas de Arquivos ficam no aplicativo React Native, no frontend React ou em ambos.

> **PENDENTE:** definir quais tipos de arquivo têm pré-visualização. A pendência está na FEAT-ARQ-002.
