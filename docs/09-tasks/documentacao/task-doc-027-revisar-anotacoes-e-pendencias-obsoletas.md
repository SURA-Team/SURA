---
tipo: task
status: aprovado
identificador: TASK-DOC-027
area: documentacao
execucao: concluida
atualizado_em: 2026-09-28
aprovado_por: Eduardo Kipper
aprovado_em: 2026-09-28
tags:
  - tipo/task
  - status/aprovado
  - area/documentacao
  - execucao/concluida
---

# TASK-DOC-027 — Revisar anotações e pendências obsoletas

## Objetivo

Revisar as 44 anotações `PENDENTE` que citam ADRs no acervo, remover ou substituir as 18 pendências que ficaram obsoletas após a aceitação dos ADRs `ADR-001` a `ADR-024` e manter explícito o encaminhamento das pendências que continuam válidas.

## Contexto

Categoria: documentação. Área de origem: arquitetura.

Os 24 ADRs do SURA estão `aceito` e `aprovado`, com decisão humana registrada em 2026-09-23. Entretanto, documentos ainda `em-revisao` conservam anotações escritas quando essas decisões estavam propostas. Uma busca por blocos `> **PENDENTE:**` que citam `ADR-<NNN>` encontra 44 anotações em 13 documentos.

A revisão preliminar identificou 18 pendências obsoletas porque pedem aprovação, decisão ou registro que já ocorreu nos ADRs. As outras 26 não podem ser removidas automaticamente: algumas registram trabalho documental, implementação, conflito residual ou validação de Produto que continua necessário mesmo depois da decisão arquitetural.

### Inventário inicial

| Documento | Anotações que citam ADRs |
| --- | ---: |
| Módulo de Arquivos — documento removido | 1 |
| Módulo de Usuários — documento removido | 1 |
| [Requisitos não funcionais de Autenticação e Acessos](../../02-arquitetura/requisitos-nao-funcionais/autenticacao-e-acessos.md) | 3 |
| [HLD do módulo de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/hld-do-modulo.md) | 15 |
| [Overview de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/README.md) | 4 |
| [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md) | 6 |
| [Requisitos funcionais de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/requisitos-funcionais.md) | 2 |
| [FEAT-AUTH-001 — Login por e-mail e senha](../../03-modulos/autenticacao-e-acessos/features/feat-auth-001-login-por-email-e-senha.md) | 1 |
| [FEAT-AUTH-002 — Renovação do acesso](../../03-modulos/autenticacao-e-acessos/features/feat-auth-002-renovacao-do-acesso.md) | 2 |
| [FEAT-AUTH-005 — Identidade do usuário autenticado](../../03-modulos/autenticacao-e-acessos/features/feat-auth-005-identidade-do-usuario-autenticado.md) | 2 |
| [FEAT-AUTH-006 — Redefinição de senha](../../03-modulos/autenticacao-e-acessos/features/feat-auth-006-redefinicao-de-senha.md) | 5 |
| [FEAT-AUTH-007 — Limite de requisições](../../03-modulos/autenticacao-e-acessos/features/feat-auth-007-limite-de-requisicoes-nas-rotas-de-autenticacao.md) | 1 |
| [FEAT-AUTH-008 — Auditoria dos eventos de autenticação](../../03-modulos/autenticacao-e-acessos/features/feat-auth-008-auditoria-dos-eventos-de-autenticacao.md) | 1 |
| **Total** | **44** |

## Escopo

- Inventariar as 44 anotações por arquivo, trecho identificável, ADR citado e motivo original;
- comparar cada anotação com a decisão vigente no ADR citado, sem usar documentos de `rascunhos/` como fonte;
- classificar cada anotação como `obsoleta`, `ainda válida`, `trabalho documental`, `trabalho de implementação` ou `conflito residual`;
- remover as 18 pendências obsoletas quando o texto inteiro perdeu a finalidade;
- substituir a marcação `PENDENTE` por uma afirmação sustentada pelo ADR quando a decisão já permite fechar a lacuna, preservando a referência de proveniência;
- reescrever as pendências que continuam válidas para que descrevam somente a ação ainda aberta, sem afirmar que o ADR permanece proposto ou não decidido;
- encaminhar trabalho autônomo para a Task ou para o documento adequado, citando o identificador quando existir;
- registrar um inventário final com o tratamento dado às 44 anotações.

## Fora do escopo

- Alterar o conteúdo ou a situação dos ADRs aprovados;
- executar mudanças de código, infraestrutura, contrato ou interface indicadas pelas anotações;
- resolver validações de Produto, segurança ou negócio que não tenham resposta nos ADRs aprovados;
- apagar uma pendência apenas porque ela cita um ADR aceito;
- revisar as demais anotações `PENDENTE` do acervo que não citam ADRs.

## Regras e referências

- [Diretório de ADRs](../../02-arquitetura/adrs/), fonte das decisões arquiteturais vigentes;
- [Guia para agentes de IA](../../00-governanca/guia-para-agentes-de-ia.md), especialmente as regras de precedência, pendências e alterações incrementais;
- [Convenções do vault Obsidian](../../00-governanca/convencoes-do-vault-obsidian.md), especialmente as regras de proveniência e referências por identificador;
- [TASK-DOC-015 — Decidir e formalizar os ADRs propostos](../../09-tasks/documentacao/task-doc-015-decidir-e-formalizar-adrs-propostos.md), origem da rodada que tornou parte das anotações obsoleta.

Uma anotação é obsoleta somente quando sua ação já foi integralmente satisfeita pela decisão aceita. Se a decisão arquitetural resolveu a escolha, mas ainda exige atualização documental ou implementação, a anotação deve ser reescrita ou encaminhada, não simplesmente removida.

## Dependências e entregáveis

- Dependência: acesso aos 24 ADRs aprovados e aos 13 documentos do inventário inicial;
- entregável: [Inventário final da TASK-DOC-027](inventario-task-doc-027.md), com as 44 anotações classificadas e seu tratamento;
- entregável: 18 pendências obsoletas removidas ou substituídas por texto vigente;
- entregável: 26 anotações remanescentes reescritas ou confirmadas com ação atual e rastreável;
- entregável: revisões dos documentos aprovados em `rascunhos/`, no caminho espelhado, e edições incrementais no próprio arquivo apenas quando seu `status` permitir.

## Critérios de aceite

- [x] O inventário final contém exatamente as 44 anotações do inventário inicial e registra arquivo, ADR citado, classificação e tratamento de cada uma.
- [x] Exatamente 18 anotações classificadas como obsoletas deixaram de aparecer como `PENDENTE`.
- [x] Nenhuma anotação foi classificada como obsoleta apenas porque cita um ADR aceito.
- [x] As 26 anotações restantes descrevem uma ação ainda necessária, um conflito residual ou um encaminhamento rastreável, sem tratar ADR aceito como proposta.
- [x] Toda afirmação incorporada ao texto preserva a referência ao ADR que a sustenta.
- [x] Nenhum documento afirma que um dos ADRs `ADR-001` a `ADR-024` permanece `proposto`, sem aprovação ou sem decisão.
- [x] Nenhum ADR aprovado foi alterado.
- [x] Documentos aprovados que precisaram de revisão receberam versão espelhada em `rascunhos/`, sem preenchimento de `aprovado_por` ou `aprovado_em` pela IA, e foram promovidos somente após aprovação humana.
- [x] Links relativos para documentos existentes e identificadores afetados foram validados; links legados para os mapas de área e de módulo descontinuados não fazem parte dessa validação e não exigem a recriação dos mapas.

## Pendências

Nenhuma.

---

**Task vigente:** [TASK-DOC-027](../../09-tasks/documentacao/task-doc-027-revisar-anotacoes-e-pendencias-obsoletas.md)
