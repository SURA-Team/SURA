---
tipo: indice
aliases:
  - Tasks
  - Tasks do SURA
status: em-revisao
area: governanca
atualizado_em: 2026-09-23
aprovado_por:
aprovado_em:
tags:
  - tipo/indice
  - status/em-revisao
  - area/governanca
---

# Tasks

Este diretório concentra **todas as tasks do SURA**, independentemente do módulo ou da área que as originou. A separação é feita por **categoria de execução**, em subdiretórios.

Uma Task é o documento curto, executável e verificável que orienta uma entrega. O desenvolvedor deve compreender aproximadamente 80% do trabalho apenas lendo a Task; os demais documentos servem como aprofundamento.

## Categorias

| Categoria | Diretório | Quando utilizar |
|---|---|---|
| Backend | [`backend/`](backend/) | Implementação de serviços, APIs, regras e persistência no backend em Python |
| Frontend | [`frontend/`](frontend/) | Implementação de interfaces no frontend React e no aplicativo React Native |
| Testes | [`testes/`](testes/) | Automação e execução de testes unitários, de integração e de aceite |
| Infraestrutura | [`infraestrutura/`](infraestrutura/) | Ambientes, CI/CD, deploy, monitoramento e observabilidade |
| UX/UI | [`ux-ui/`](ux-ui/) | Preparação de documentação ou ativos compartilhados de UX/UI |
| Documentação | [`documentacao/`](documentacao/) | Preparação, revisão e validação de documentação técnica compartilhada |

Uma task pertence a uma única categoria. Quando uma entrega exigir trabalho em mais de uma categoria, crie uma task por categoria e conecte-as por identificador e link relativo.

## Índice

| Task | Categoria | Entrega | Status |
| --- | --- | --- | --- |
| [TASK-DOC-016](../../rascunhos/09-tasks/documentacao/task-doc-016-elaborar-visao-do-produto-do-sura.md) | Documentação | Elaborar a Visão do Produto do SURA | `rascunho` |

A Task listada está em elaboração em `rascunhos/` e não vale como requisito ou decisão até sua validação humana e promoção ao acervo.

Os identificadores `TASK-AUTH-001` a `TASK-AUTH-013`, `TASK-DOC-001` a `TASK-DOC-014` e `TASK-UX-001` a `TASK-UX-008` pertenceram a Tasks removidas do repositório e não devem ser reutilizados.

## Identificadores e nomes de arquivo

Utilize o padrão de identificador definido no [Guia para agentes de IA](../00-governanca/guia-para-agentes-de-ia.md#10-identificadores-e-rastreabilidade):

```text
TASK-<MODULO-OU-AREA>-<NNN>
```

A sequência numérica pertence ao módulo ou à área, não à categoria. Antes de criar uma task, pesquise o prefixo no repositório, identifique a maior sequência válida e não reutilize números removidos.

O arquivo recebe o nome do identificador em minúsculas, seguido de um título curto:

```text
docs/09-tasks/backend/task-auth-001-implementar-login-por-credenciais.md
docs/09-tasks/ux-ui/task-ux-001-documentar-fluxos-de-usuario.md
```

## Estrutura da task

Utilize a estrutura definida na seção [8.1 do Guia para agentes de IA](../00-governanca/guia-para-agentes-de-ia.md#81-task-ou-especificação-de-desenvolvimento):

```markdown
# TASK-<MODULO>-<NUMERO> — <Título>

## Objetivo

## Contexto

## Escopo

## Fora do escopo

## Regras e referências

## Requisitos técnicos

## Critérios de aceite

## Pendências
```

Tasks transversais de UX/UI e de documentação podem substituir os requisitos técnicos por dependências e entregáveis.

## Rastreabilidade

Cada task deve informar, em `Contexto` ou em `Regras e referências`:

- o módulo ou a área a que pertence;
- a Feature Spec de origem, por identificador e link relativo, quando existir;
- requisitos funcionais e regras de negócio por identificador, como `RF-...` e `RN-...`;
- contratos, ADRs e demais documentos internos por link relativo;
- as tasks relacionadas em outras categorias, quando a entrega for compartilhada.

No sentido inverso, a Feature Spec e o `README.md` do módulo devem apontar para as tasks correspondentes por link relativo, já que as tasks não ficam mais dentro do diretório do módulo.

## Criação de uma task

1. Confirme que a entrega é curta, executável e verificável; se não for, divida-a.
2. Identifique a categoria e o módulo ou a área.
3. Pesquise o prefixo do identificador e defina o próximo número.
4. Crie o arquivo no subdiretório da categoria.
5. Escreva critérios de aceite objetivos e verificáveis, cobrindo sucesso e erros relevantes.
6. Registre como `PENDENTE` o que depender de decisão humana.
7. Inclua a task no índice deste documento.

---

**Área:** [Governança](../00-governanca/areas/area-governanca.md)
