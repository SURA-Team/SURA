---
tipo: task
status: aprovado
identificador: TASK-DOC-057
execucao: concluida
modulo:
  - estrutura-organizacional
  - usuarios
area: documentacao
atualizado_em: 2026-11-17
aprovado_por: Bianca Volpato
aprovado_em: 2026-10-29
tags:
  - tipo/task
  - status/aprovado
  - area/documentacao
  - modulo/estrutura-organizacional
  - modulo/usuarios
  - execucao/concluida
---

# TASK-DOC-057 — Definir o filtro de situação e o status múltiplo nas listagens

## Objetivo

Levar à UX e ao PO a decisão sobre as opções do filtro de situação das listas de Estrutura Organizacional e de Usuários e sobre o filtro por mais de um `status`, e registrá-la nas especificações, nas regras e nos contratos.

## Contexto

Categoria: documentação. Módulos: Estrutura Organizacional e Usuários. Origem: levantamento de impactos da revisão de telas de 2026-10-28.

- Os frames PROP 01.1, SET 01.7 e CARG 01.7 da REVIEW TELAS mostram "Todas / Ativas / Inativas", contra a decisão de Bianca Volpato de 2026-10-23, na seção 4.1 da [Especificação de UX/UI — Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md): "Situação" sem a opção "Todas", com "Ativas" por padrão.
- O [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) aceita um `status` por vez, e a `RN-ORG-169` diz que, sem `status`, a lista traz as ativas e as em implantação.
- "Em implantação" sumiu do filtro e dos selos nos frames.
- Em Usuários, "Convite pendente" reúne `invited` e `invitation_expired`, e o aplicativo faz uma requisição por status e junta as páginas no cliente (`sura-app`, `users-service.api.js:52-78`).

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-057-filtro-de-situacao-nas-listagens`
- **Branch base:** `main`
- **Responsável:** Bianca Volpato

## Escopo

- Levar à UX e ao PO as perguntas da seção Pendências e registrar as respostas, com quem decidiu e a data;
- registrar as opções do filtro de situação por entidade na seção 4.1 da Especificação de UX/UI de Estrutura Organizacional e na [Especificação de UX/UI — Usuários](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md);
- registrar na `RN-ORG-169`, nas [Regras de Negócio — Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão), o comportamento decidido;
- registrar nos contratos de Estrutura Organizacional e de [Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml) se o parâmetro `status` aceita mais de um valor, ou a decisão de não aceitar;
- propor as novas versões dos documentos `aprovado` em `rascunhos/`, no caminho espelhado; editar as regras de negócio no lugar.

## Fora do escopo

- Escolher as opções do filtro sem decisão;
- implementar o status múltiplo, na TASK-ORG-050 e na TASK-USER-037;
- revisar as Tasks visuais afetadas, na TASK-DOC-079.

## Regras e referências

- `RN-ORG-169`, nas [Regras de Negócio — Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão);
- [Especificação de UX/UI — Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), seção 4.1;
- [Especificação de UX/UI — Usuários](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md), seções 4.1 e 9;
- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) e [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml), parâmetro `status` de `listProperties`, `listSectors`, `listJobTitles` e `listUsers`.

## Dependências

- Decisão da UX e do PO;
- destrava a TASK-ORG-050 (status múltiplo no backend) e a TASK-USER-037;
- afeta as Tasks visuais [TASK-ORG-029](../../../docs/09-tasks/frontend/task-org-029-atualizar-a-lista-de-propriedades.md), [TASK-ORG-036](../../../docs/09-tasks/frontend/task-org-036-atualizar-a-lista-de-setores.md), [TASK-ORG-041](../../../docs/09-tasks/frontend/task-org-041-atualizar-a-lista-de-cargos.md) e [TASK-USER-023](../../../docs/09-tasks/frontend/task-user-023-atualizar-a-lista-de-usuarios.md), cuja revisão fica na TASK-DOC-079.

## Critérios de aceite

- [x] As opções do filtro de situação estão registradas para propriedade, setor, cargo e usuário, indicando onde aparece "Em implantação" no filtro e nos selos.
- [x] A presença ou ausência da opção "Todas" está registrada, com referência à decisão de 2026-10-23.
- [x] O contrato de cada listagem citada declara se `status` aceita múltiplos valores, ou a decisão de não aceitar está registrada com a alternativa para "Convite pendente".
- [x] A `RN-ORG-169` está coerente com a decisão.
- [x] Cada decisão traz quem decidiu e a data; o que não foi decidido continua como `PENDENTE`.

## Pendências

> **Registro — decisões.** Por Bianca Volpato e Eduardo Kipper em 2026-10-28, em resposta às pendências desta Task:
> - o filtro de situação das listas de propriedades, setores e cargos volta a oferecer "Todas", que é o padrão e inclui os inativos, e substitui a decisão de 2026-10-23;
> - na lista de propriedades, "Em implantação" é uma opção própria do filtro e um selo no card, e "Ativas" deixa de incluir as em implantação;
> - a lista de usuários mantém as opções, com "Todos" como padrão e sem os inativos;
> - o parâmetro `status` de `listProperties`, `listSectors`, `listJobTitles` e `listUsers` aceita mais de um valor, e "Convite pendente" passa a uma única requisição, com `status=invited&status=invitation_expired`; `exportSectorsReport` acompanha `listSectors`.
>
> A delimitação da exceção da `RN-ORG-167` às listas principais, sem as listas de seleção, é decisão de Bianca Volpato de 2026-10-28.

> **Registro — entrega.** Evidências dos critérios marcados, no PR [SURA-Team/docs-sura#222](https://github.com/SURA-Team/docs-sura/pull/222):
> - critério 1: seção 4.1 e conteúdo do card da seção 5.1 da [Especificação de UX/UI — Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md) e seção 9 da [Especificação de UX/UI — Usuários](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md);
> - critério 2: a decisão de 2026-10-28 e a decisão substituída de 2026-10-23, na seção 4.1 da Especificação de UX/UI — Estrutura Organizacional;
> - critério 3: parâmetro `status` de `listProperties`, `listSectors`, `listJobTitles` e `exportSectorsReport` no [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) e de `listUsers` no [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml);
> - critério 4: `RN-ORG-169` nas [Regras de Negócio — Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão), com a ordenação registrada como pendência;
> - critério 5: cada decisão cita quem decidiu e a data, e as pendências abaixo continuam abertas.

> **Registro — Task refeita pela DEC-012, 2026-11-17.** Depois do merge do `SURA-Team/docs-sura#222`, a Task foi refeita no `SURA-Team/docs-sura#257`, pela decisão DOC-057 (q2 e q3) do Tech Lead, de 2026-10-28, e pela DEC-012 do Tech Lead, de 2026-11-16, que substituem as decisões de 2026-10-28 registradas acima sobre "Em implantação" e sobre o status múltiplo:
>
> - o parâmetro `status` de `listProperties`, `listSectors`, `listJobTitles`, `exportSectorsReport` e `listUsers` aceita um valor por vez; nas listas de Estrutura Organizacional, "Todas" envia `status=all` (schema `StatusFilter`);
> - não há opção nem selo próprio para "Em implantação" na lista de propriedades;
> - "Convite pendente" faz duas requisições, com `invited` e com `invitation_expired`, juntadas no aplicativo;
> - a ordem padrão das listas é alfabética por nome, sem prioridade por situação, e a `RN-ORG-169` e a `RN-ORG-170` têm títulos novos.
>
> Com isso, saem as pendências da ordenação, dos títulos das regras, dos frames de "Em implantação" e do escopo da TASK-ORG-050. Pela DEC-012 (q1, atualizada em 2026-11-17), a [TASK-ORG-050](../../../docs/09-tasks/backend/task-org-050-status-multiplo-nas-listagens.md) foi revista no lugar e implementa o `status=all` no `org-api`, sem `listUsers`; no aplicativo, ele entra nas [TASK-ORG-029](../../../docs/09-tasks/frontend/task-org-029-atualizar-a-lista-de-propriedades.md), [TASK-ORG-036](../../../docs/09-tasks/frontend/task-org-036-atualizar-a-lista-de-setores.md) e [TASK-ORG-041](../../../docs/09-tasks/frontend/task-org-041-atualizar-a-lista-de-cargos.md), que já têm "Todas" no escopo. Os critérios 1, 3 e 4 passam a ter como evidência o `SURA-Team/docs-sura#257`.
