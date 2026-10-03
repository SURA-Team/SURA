---
tipo: feature
status: aprovado
identificador: FEAT-ARQ-003
modulo: arquivos
area: produto
atualizado_em: 2026-10-02
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-03
tags:
  - tipo/feature
  - status/aprovado
  - modulo/arquivos
  - area/produto
---

# FEAT-ARQ-003 — Alteração e exclusão de arquivo

## Objetivo

Permitir que um colaborador autorizado altere um arquivo já enviado e exclua um arquivo, mantendo o registro do que foi feito.

## Atores

- Colaborador autenticado com permissão de alterar ou excluir o arquivo.
- Serviço de Arquivos.

## Pré-condições

- O arquivo existe e está liberado.
- O colaborador tem a permissão correspondente à ação.

## Fluxo principal

Alteração:

1. O colaborador abre o arquivo e escolhe alterar.
2. O colaborador altera os detalhes ou envia um novo conteúdo.
3. O sistema registra a alteração no histórico do arquivo.
4. Um novo conteúdo passa pela verificação da [FEAT-ARQ-001 — Envio de arquivo com detalhes](feat-arq-001-envio-de-arquivo.md) antes de ser liberado.

Exclusão:

1. O colaborador escolhe excluir o arquivo.
2. O sistema pede confirmação.
3. Confirmada a ação, o arquivo deixa de estar disponível, e a exclusão é registrada no histórico.

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| Colaborador sem permissão | A ação não é executada, e o colaborador é informado da falta de permissão |
| Exclusão não confirmada | Nada é alterado |
| Novo conteúdo reprovado na verificação | O novo conteúdo é removido, conforme a FEAT-ARQ-001 |
| Arquivo vinculado a um registro, como a foto de uma propriedade | Ver pendência |

## Regras relacionadas

| Regra | Aplicação nesta feature |
| --- | --- |
| ADR-023 | Todo conteúdo novo passa pela quarentena antes da liberação |
| ADR-008 | Alterações e exclusões entram na categoria "Alterações de cadastro" da auditoria |
| ADR-003 | Versionamento e ciclo de vida do armazenamento conforme a categoria do arquivo |

## Estados e validações

| Elemento | Comportamento |
| --- | --- |
| Confirmação | A exclusão exige confirmação, como prevê a seção 16 do Mapa do Módulo para ações sensíveis (status: em revisão) |
| Histórico | Alteração e exclusão ficam registradas, com responsável e data |

## Critérios de aceite

- [ ] Um colaborador com permissão altera os detalhes de um arquivo, e a alteração aparece no histórico do arquivo.
- [ ] Um novo conteúdo enviado na alteração fica em verificação e não é exibido antes de ser liberado.
- [ ] A exclusão só acontece depois da confirmação do colaborador.
- [ ] Um arquivo excluído deixa de aparecer nas listagens e buscas.
- [ ] Um colaborador sem permissão não consegue alterar nem excluir o arquivo.

## Referências

- [ADR-003 — Armazenamento de arquivos no Amazon S3](../../../02-arquitetura/adrs/ADR-003-armazenamento-de-arquivos-no-amazon-s3.md)
- [ADR-008 — Retenção e integridade da auditoria](../../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md)
- [ADR-023 — Verificação de conteúdo e antimalware dos arquivos](../../../02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md)
- [Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../../../05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md), seções 11.6 e 16 (status: em revisão)

## Pendências

> **PENDENTE:** definir se "alterar" significa editar os detalhes, substituir o conteúdo ou ambos, e se a substituição mantém versões anteriores.

> **PENDENTE:** definir se a exclusão é lógica ou física, e a retenção dos arquivos excluídos. Item `INV-001` do [Inventário de anotações da TASK-DOC-027](../../../09-tasks/documentacao/inventario-task-doc-027.md).

> **PENDENTE:** definir o que acontece quando o arquivo excluído está vinculado a um registro de outro módulo.

> **PENDENTE:** definir quem pode alterar e excluir arquivos.
