---
tipo: task
status: aprovado
identificador: TASK-DOC-053
area: documentacao
atualizado_em: 2026-10-28
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-28
tags:
  - tipo/task
  - status/aprovado
  - area/documentacao
---

# TASK-DOC-053 — Finalizar o README dos contratos OpenAPI

## Objetivo

Revisar os [Contratos OpenAPI](../../../docs/04-contratos/openapi/README.md) (status: em revisão) até que não tenham pendências superadas, contradições nem links para mapas descontinuados, para que possam ser submetidos ao autor para aprovação.

## Contexto

Categoria: revisão de documento. Sem módulo: o documento vale para todos os contratos. Origem: levantamento de impactos da revisão de telas de 2026-10-28.

Situação do documento:

- os `PENDENTE` das linhas 301 a 315 parecem superados pelas TASK-AUTH-032, TASK-AUTH-017 e TASK-AUTH-023;
- o documento traz a seção "Ferramenta e validação" e, ao mesmo tempo, um `PENDENTE` sobre a ferramenta;
- o rodapé aponta para `00-governanca/areas/area-contratos.md`, mapa descontinuado que não existe no acervo.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-053-readme-dos-contratos-openapi`
- **Branch base:** `main`
- **Responsável:** PENDENTE

## Escopo

- Editar o documento no lugar, mantendo `status: em-revisao`;
- conferir cada `PENDENTE` das linhas 301 a 315 contra as TASK-AUTH-032, TASK-AUTH-017 e TASK-AUTH-023 e remover os superados, citando a fonte que os resolveu;
- eliminar a contradição sobre a ferramenta de validação, mantendo o que estiver registrado na seção "Ferramenta e validação" ou levando a divergência ao autor;
- remover os links para mapas de área;
- manter o `PENDENTE` de autenticação entre serviços, apontando para a TASK-DOC-074;
- submeter a revisão ao autor para aprovação, sem preencher `aprovado_por` nem `aprovado_em`.

## Fora do escopo

- A proposta de autenticação entre serviços, na TASK-DOC-074;
- alterações nos arquivos `*.openapi.yaml`;
- a remoção dos links para mapas de área nos demais documentos, na TASK-DOC-080.

## Regras e referências

- [Convenções do vault Obsidian](../../../docs/00-governanca/convencoes-do-vault-obsidian.md), seção 7;
- AGENTS.md, regra 7 de "Acervo e elaboração", sobre os mapas descontinuados.

## Dependências

- TASK-DOC-074, para o `PENDENTE` de autenticação entre serviços.

## Critérios de aceite

- [ ] Cada `PENDENTE` removido das linhas 301 a 315 tem a fonte que o resolveu citada no texto.
- [ ] O documento não afirma, ao mesmo tempo, uma ferramenta de validação e a falta dela.
- [ ] O documento não tem links para `00-governanca/areas/`.
- [ ] O `PENDENTE` de autenticação entre serviços aponta para a TASK-DOC-074.
- [ ] O documento continua `em-revisao`, com `aprovado_por` e `aprovado_em` vazios, e a revisão foi submetida ao autor.

## Pendências

> **PENDENTE:** identificar o autor do documento, que fará a aprovação.

> **PENDENTE:** confirmar se as TASK-AUTH-032, TASK-AUTH-017 e TASK-AUTH-023 resolvem de fato os `PENDENTE` das linhas 301 a 315; o levantamento só indica que parecem superados.
