---
tipo: task
status: rascunho
identificador: TASK-UX-014
execucao: concluida
modulo: estrutura-organizacional
area: ux-ui
atualizado_em: 2026-10-16
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-16
tags:
  - tipo/task
  - status/rascunho
  - area/ux-ui
  - modulo/estrutura-organizacional
  - execucao/concluida
---

# TASK-UX-014 — Definir o conteúdo e as mensagens das telas de Estrutura Organizacional

## Objetivo

Definir os textos das mensagens das telas de propriedades, setores e cargos do MVP que não constam dos frames do Figma, para que a [especificação de UX/UI de Estrutura Organizacional](../../05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md) e as Tasks de frontend usem uma redação única.

## Contexto

Categoria: UX/UI. Módulo: Estrutura Organizacional.

A [TASK-UX-011 — Especificar as telas de Estrutura Organizacional do MVP](task-ux-011-especificar-telas-de-estrutura-organizacional.md) exige mensagens especificadas por tela, mas nenhuma fonte aprovada define os textos de sucesso, duplicidade, validação, bloqueio de inativação, conflito de edição, falta de permissão e indisponibilidade de serviço vizinho. Esta Task reúne esses textos em um documento próprio de Conteúdo e Mensagens, no mesmo formato do documento de [Conteúdo e Mensagens — Recuperação e Política de Senha](../../05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-recuperacao-e-politica-de-senha.md), de Autenticação e Acessos.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/concluir-task-ux-014`
- **Branch base:** `main`

## O que deve ser feito (escopo)

- Redigir as mensagens comuns: acesso, carregamento e falhas, sucesso, validação de campo e conflito de edição concorrente;
- redigir as mensagens de propriedades: CNPJ duplicado, foto, inativação com confirmação e bloqueio, e alteração dos setores do tipo de propriedade;
- redigir as mensagens de setores: nome duplicado, inativação com confirmação e bloqueio, e relatório;
- redigir as mensagens de cargos: nome duplicado, inativação com confirmação e bloqueio, e colaboradores indisponíveis;
- registrar como `PENDENTE` os textos que dependem de decisão ainda em aberto, sem escolher uma solução.

## O que não deve ser feito (fora do escopo)

- Textos que já constam dos frames do Figma, como títulos, rótulos, placeholders e os estados de lista vazia, sem resultados e erro de carregamento;
- propriedades visuais, posicionamento e componentes, que pertencem ao Figma e ao Design System;
- mensagens de histórico, hierarquia e transferência de usuários, cujo recorte é `posterior`;
- decidir regras de negócio, códigos de erro ou o formato do contrato em aberto.

## Regras e referências

- [ADR-011 — Validação HTTP 400 segura e estrita](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md), quanto a não devolver o valor recebido;
- [ADR-015 — Fotos pelo Serviço de Arquivos](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md), [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md), [ADR-018 — Exportação CSV direta e localizada](../../02-arquitetura/adrs/ADR-018-exportacao-csv-direta-localizada.md), [ADR-019 — Respostas e erros de autorização](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) e [ADR-020 — Catálogo de cargos em rota própria](../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md);
- Feature Specs FEAT-ORG-001 a FEAT-ORG-005 e FEAT-ORG-007, e as [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão);
- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), quanto aos códigos de erro;
- [Design System do SURA](../../05-experiencia-do-usuario/design-system/design-system-do-sura.md) e [Referências do Figma](../../05-experiencia-do-usuario/figma/referencias-do-figma.md).

## Dependências

- Especificação de UX/UI de Estrutura Organizacional, da [TASK-UX-011](task-ux-011-especificar-telas-de-estrutura-organizacional.md), que cita as seções deste documento;
- decisões em aberto registradas nas pendências abaixo, para os textos que dependem delas.

## Entregáveis

Documento de Conteúdo e Mensagens em `rascunhos/05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-estrutura-organizacional.md`, com destino em `docs/05-experiencia-do-usuario/conteudo-e-mensagens/`.

Subsidia: [TASK-ORG-012](../frontend/task-org-012-telas-de-propriedades.md) e [TASK-ORG-013](../frontend/task-org-013-telas-de-setores-e-cargos.md).

## Critérios de aceite

- [x] O documento define as mensagens de sucesso, validação, duplicidade, bloqueio de inativação, conflito de edição, falta de permissão e indisponibilidade de serviço das telas de propriedades, setores e cargos.
- [x] Nenhuma mensagem repete o valor digitado pelo colaborador.
- [x] Nenhuma mensagem mostra o nome da permissão exigida.
- [x] A mensagem de bloqueio da inativação de propriedade informa a quantidade de colaboradores vinculados, no singular e no plural.
- [x] A mensagem de retirada bloqueada de setor lista as propriedades que impediram a retirada.
- [x] Cada mensagem é citada pela especificação de UX/UI de Estrutura Organizacional pela seção correspondente.
- [x] Os textos que dependem de decisão em aberto estão registrados como `PENDENTE`, sem texto inventado.

## Pendências

> **PENDENTE:** definir o responsável pela Task e a branch de trabalho. O rascunho do documento foi elaborado na branch da TASK-UX-011.

Os campos obrigatórios de propriedade e de setor foram decididos por Eduardo Kipper em 2026-10-09 e 2026-10-13 (`RN-ORG-198` e `RN-ORG-200`), e estão registrados na [TASK-DOC-042](../documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md): na propriedade, tipo, nome, CNPJ, situação, CEP, UF, cidade, logradouro e responsável; no setor, nome e tipo. As mensagens de "Campo obrigatório." valem para esses campos. O código interno não aparece nas telas e não tem mensagem.

> **PENDENTE:** o texto da foto segue o ADR-015 (JPEG, PNG, WebP ou HEIC de até 10 MB), e os frames orientam "JPG ou PNG de até 5 MB". Alinhar o frame ao ADR ou rever a decisão.

> **PENDENTE:** definir o código de erro da inativação de cargo bloqueada por convites pendentes: o contrato de Estrutura Organizacional usa `JOB_TITLE_HAS_LINKED_USERS` como desenho provisório. O bloqueio em si já está decidido: convites pendentes impedem a inativação de propriedade, de setor e de cargo (`RN-ORG-16`, `RN-ORG-63` e `RN-ORG-100`, decisão de Eduardo Kipper de 2026-10-07 na subtask 041.5 da [TASK-DOC-041](../documentacao/task-doc-041-atualizar-acervo-para-cadastro-por-convite.md)), e o contrato usa `PROPERTY_HAS_LINKED_USERS` e `SECTOR_HAS_LINKED_USERS`.

> **PENDENTE:** o catálogo de erros do ADR-019 não tem código para nome de cargo duplicado, para inativação de setor bloqueada nem para inativação de cargo bloqueada, e o formato de `details` de `SECTOR_HAS_LINKED_USERS` não está definido no contrato.

> **PENDENTE:** redigir a mensagem de retirada de cargo de um setor com ocupantes ativos ou convites pendentes. O modelo do vínculo foi decidido na [TASK-DOC-038](../documentacao/task-doc-038-completar-contrato-de-estrutura-para-as-features.md) (`RN-ORG-201`), e a retirada é recusada com `JOB_TITLE_HAS_LINKED_USERS`, código ainda provisório no contrato. A tela passa para o menu Vínculos, tratado na [TASK-DOC-043](../documentacao/task-doc-043-documentar-o-menu-de-vinculos.md).
