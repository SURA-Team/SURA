---
tipo: feature
status: aprovado
identificador: FEAT-ARQ-004
modulo: arquivos
area: produto
atualizado_em: 2026-10-07
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-07
tags:
  - tipo/feature
  - status/aprovado
  - modulo/arquivos
  - area/produto
---

# FEAT-ARQ-004 — Organização em pastas e etiquetas

## Objetivo

Permitir que colaboradores organizem os arquivos em pastas, classifiquem-nos por etiquetas e movam ou copiem arquivos entre pastas.

## Atores

- Colaborador autenticado com permissão de organizar arquivos.
- Serviço de Arquivos.

## Pré-condições

- O colaborador tem permissão sobre a pasta de origem e, ao mover ou copiar, sobre a pasta de destino.

## Fluxo principal

Pastas:

1. O colaborador cria uma pasta.
2. O colaborador envia arquivos para a pasta ou move arquivos existentes para ela.

Etiquetas:

1. O colaborador atribui uma ou mais etiquetas a um arquivo.
2. As etiquetas passam a poder ser usadas como filtro na [FEAT-ARQ-007 — Busca de arquivos](feat-arq-007-busca-de-arquivos.md).

Mover e copiar:

1. O colaborador seleciona um ou mais arquivos e escolhe mover ou copiar.
2. O colaborador escolhe a pasta de destino.
3. O sistema move ou copia os arquivos e registra a ação no histórico.

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| Colaborador sem permissão na pasta de destino | A ação não é executada, e o colaborador é informado da falta de permissão |
| Arquivo em verificação | Ver pendência |

## Regras relacionadas

| Regra | Aplicação nesta feature |
| --- | --- |
| ADR-008 | Mover e copiar entram na categoria "Alterações de cadastro" da auditoria |
| ADR-003 | Associa o versionamento e o ciclo de vida do armazenamento à categoria do arquivo |

## Estados e validações

| Elemento | Comportamento |
| --- | --- |
| Histórico | Mover e copiar ficam registrados no histórico de cada arquivo afetado |

## Critérios de aceite

- [ ] Um colaborador com permissão cria uma pasta e envia um arquivo para ela.
- [ ] Um arquivo movido deixa de aparecer na pasta de origem e passa a aparecer na de destino.
- [ ] Um arquivo copiado aparece nas duas pastas.
- [ ] Um arquivo com etiqueta é encontrado pela busca filtrada por essa etiqueta.
- [ ] Mover ou copiar para uma pasta sem permissão não é executado.
- [ ] Mover e copiar ficam registrados no histórico do arquivo.

## Referências

- [ADR-003 — Armazenamento de arquivos no Amazon S3](../../../02-arquitetura/adrs/ADR-003-armazenamento-de-arquivos-no-amazon-s3.md)
- [ADR-008 — Retenção e integridade da auditoria](../../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md)
- [Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../../../05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md), seções 6.3 e 9.4 (status: em revisão)
- [TASK-DOC-032 — Definir as funcionalidades de Usuários, Estrutura Organizacional e Arquivos, incluindo a busca](../../../09-tasks/documentacao/task-doc-032-definir-funcionalidades-de-usuarios-estrutura-e-arquivos.md), itens "Etiquetar arquivos", "Organizar arquivos em pastas" e "Mover, copiar e colar arquivos"

## Pendências

> **PENDENTE:** decidir como pastas e etiquetas se relacionam com as categorias fixas do Mapa do Módulo, como documento pessoal, admissional e contrato, e com o vínculo do arquivo a usuário, propriedade ou setor. O vínculo a pré-cadastro deixou de existir com o cadastro por convite, em 2026-10-06 (TASK-DOC-041). Pastas e etiquetas não aparecem em nenhuma fonte além da lista de funcionalidades de 2026-10-02. A decisão pode afetar o ADR-003, que associa a política de armazenamento à categoria.

> **PENDENTE:** definir se uma cópia é um novo arquivo, com histórico próprio, ou uma segunda referência ao mesmo conteúdo.

> **PENDENTE:** definir se pastas podem conter pastas, e o que acontece com os arquivos ao excluir uma pasta.

> **PENDENTE:** definir se as etiquetas são livres ou escolhidas de uma lista mantida por alguém.
