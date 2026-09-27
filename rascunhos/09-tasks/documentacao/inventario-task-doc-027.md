---
tipo: referencia
status: rascunho
area: documentacao
atualizado_em: 2026-09-27
aprovado_por:
aprovado_em:
tags:
  - tipo/referencia
  - status/rascunho
  - area/documentacao
---

# Inventário de anotações da TASK-DOC-027

## Objetivo

Registrar a classificação e o tratamento das 44 anotações `PENDENTE` que citavam ADRs no inventário inicial da [TASK-DOC-027 — Revisar anotações e pendências obsoletas](../../../docs/09-tasks/documentacao/task-doc-027-revisar-anotacoes-e-pendencias-obsoletas.md).

## Reconciliação do inventário

O acervo atual continha 42 das 44 anotações. As outras duas pertenciam aos mapas `modulo-arquivos.md` e `modulo-usuarios.md`, removidos do acervo pelo commit `51ed8db`. O texto anterior à remoção foi consultado apenas como evidência histórica para fechar o inventário; não foi tratado como requisito vigente nem restaurado.

Resultado da classificação:

| Classificação | Quantidade |
| --- | ---: |
| `obsoleta` | 18 |
| `trabalho documental` | 12 |
| `trabalho de implementação` | 9 |
| `conflito residual` | 4 |
| `ainda válida` | 1 |
| **Total** | **44** |

As 18 anotações obsoletas deixaram de aparecer como `PENDENTE`. Das 26 restantes, 24 permanecem nos documentos atuais com a ação reescrita e duas estão preservadas neste inventário porque seus documentos de origem foram removidos.

## Inventário final

| Item | Documento e anotação original | ADR citado | Classificação | Tratamento |
| --- | --- | --- | --- | --- |
| INV-001 | Mapa do módulo Arquivos, removido — definir tipos, tamanhos e retenção para usos de arquivo além de fotos | ADR-015 e ADR-023 | `trabalho documental` | O mapa não foi restaurado. A ação continua registrada aqui até existir documentação própria do módulo de Arquivos. |
| INV-002 | Mapa do módulo Usuários, removido — ausência de Task para as rotas atribuídas ao Serviço de Usuários | ADR-016 | `trabalho documental` | O mapa não foi restaurado. Registrar uma Task do módulo de Usuários continua necessário quando o contrato do módulo existir. |
| INV-003 | [Requisitos não funcionais de Autenticação e Acessos](../../../docs/02-arquitetura/requisitos-nao-funcionais/autenticacao-e-acessos.md) — avaliar exposição de `details.requiredPermission` | ADR-019 | `obsoleta` | Substituída pela decisão vigente: o campo é sempre exposto a usuários internos autenticados, com risco aceito pelo ADR. |
| INV-004 | Requisitos não funcionais de Autenticação e Acessos — aprovar validade, tentativas e reenvio do código | ADR-014 | `obsoleta` | Substituída pelos limites aprovados no ADR-014. |
| INV-005 | Requisitos não funcionais de Autenticação e Acessos — definir convenção dos eventos | ADR-010 | `obsoleta` | Substituída pela decisão de usar `camelCase` nos nomes e campos dos eventos. |
| INV-006 | [HLD do módulo de Autenticação e Acessos](../../../docs/03-modulos/autenticacao-e-acessos/hld-do-modulo.md) — resolver propriedade de perfis e permissões | ADR-007 | `obsoleta` | Substituída pela atribuição de propriedade a Estrutura Organizacional. |
| INV-007 | HLD do módulo de Autenticação e Acessos — confirmar arquitetura de entrada e execução | ADR-002 | `obsoleta` | Substituída pela arquitetura aceita de API Gateway e ECS com Fargate. |
| INV-008 | HLD do módulo de Autenticação e Acessos — definir persistência final | ADR-001 | `trabalho de implementação` | Reescrita para exigir a migração do repositório em memória para PostgreSQL com banco lógico, credenciais e migrations próprios. |
| INV-009 | HLD do módulo de Autenticação e Acessos — decidir consulta ou cópia local de `User` | ADR-001 e ADR-016 | `conflito residual` | Mantida a escolha em aberto, preservando o Serviço de Usuários como proprietário e exigindo estratégia explícita caso exista cópia local. |
| INV-010 | HLD do módulo de Autenticação e Acessos — revisar `PasswordResetRequest` | ADR-014 | `trabalho documental` | Reescrita com as duas credenciais decididas e encaminhada para `TASK-DOC-021`. |
| INV-011 | HLD do módulo de Autenticação e Acessos — confirmar a ordem do limite na renovação | ADR-005 e ADR-009 | `obsoleta` | Substituída pela afirmação de que o limite é verificado antes da emissão e impede novos tokens. |
| INV-012 | HLD do módulo de Autenticação e Acessos — confirmar canal e responsável pela recuperação | ADR-014 | `ainda válida` | A decisão de canal foi removida da pendência; permanece apenas a definição do componente responsável pelo envio e pela operação do e-mail. |
| INV-013 | HLD do módulo de Autenticação e Acessos — definir raiz do usuário autenticado | ADR-013 e ADR-019 | `obsoleta` | Substituída pela raiz única `/auth/me` e `/auth/me/permissions`. |
| INV-014 | HLD do módulo de Autenticação e Acessos — conciliar claims do access token | ADR-005 | `conflito residual` | Mantida para alinhar contrato e implementação ao conjunto de claims aceito. |
| INV-015 | HLD do módulo de Autenticação e Acessos — confirmar assinatura e *pepper* do refresh token | ADR-005 | `conflito residual` | Reescrita com a decisão de token opaco e hash SHA-256 com *pepper*; implementação encaminhada para `TASK-AUTH-016`. |
| INV-016 | HLD do módulo de Autenticação e Acessos — aprovar itens de autorização | ADR-007 | `obsoleta` | Substituída pelas decisões de escopo, propriedade, conteúdo do token e invalidação. |
| INV-017 | HLD do módulo de Autenticação e Acessos — unificar nomes de eventos | ADR-010 | `obsoleta` | Substituída pela decisão de `camelCase`; atualização da tabela encaminhada para `TASK-DOC-020`. |
| INV-018 | HLD do módulo de Autenticação e Acessos — definir eventos do fluxo de recuperação | ADR-014 | `trabalho documental` | Mantida com as operações ainda sem cobertura por regras de auditoria. |
| INV-019 | HLD do módulo de Autenticação e Acessos — registrar *fail closed* | ADR-009 | `obsoleta` | Substituída pela decisão vigente de HTTP 503 com `AUTH_RATE_LIMIT_UNAVAILABLE`. |
| INV-020 | HLD do módulo de Autenticação e Acessos — revisar ambientes e deploy | ADR-004 | `trabalho documental` | Mantida para revisar a fonte legada contra a decisão aceita e encaminhar conteúdo operacional aplicável. |
| INV-021 | [Overview de Autenticação e Acessos](../../../docs/03-modulos/autenticacao-e-acessos/README.md) — decidir entre os fluxos de recuperação | ADR-014 | `trabalho de implementação` | Reescrita para implementar o fluxo decidido; encaminhada para `TASK-AUTH-027`. |
| INV-022 | Overview de Autenticação e Acessos — decidir convenção de nomes | ADR-010 | `trabalho de implementação` | Reescrita como migração para `camelCase`; encaminhada para `TASK-AUTH-023` e `TASK-AUTH-024`. |
| INV-023 | Overview de Autenticação e Acessos — validar capacidades sem requisito | ADR-013, ADR-014 e ADR-019 | `trabalho documental` | Mantida como validação de Produto, sem tratar os ADRs como propostas. |
| INV-024 | Overview de Autenticação e Acessos — aprovar itens do modelo de autorização | ADR-007 | `obsoleta` | Substituída pela propriedade e pelo fluxo de consulta definidos no ADR-007. |
| INV-025 | [Regras de negócio de Autenticação e Acessos](../../../docs/03-modulos/autenticacao-e-acessos/regras-de-negocio.md) — aprovar rotação e reutilização | ADR-005 | `obsoleta` | Substituída pela decisão vigente de rotação e revogação da cadeia. |
| INV-026 | Regras de negócio de Autenticação e Acessos — validar duração da comprovação | ADR-014 | `obsoleta` | Substituída pela validade de 10 minutos para código e `resetToken`. |
| INV-027 | Regras de negócio de Autenticação e Acessos — aplicar validade às duas credenciais | ADR-014 | `trabalho documental` | Reescrita para distinguir código e `resetToken` em `RN-AUTH-09`. |
| INV-028 | Regras de negócio de Autenticação e Acessos — distribuir limites entre regras | ADR-014 | `trabalho documental` | Mantida para distribuir uso único, tentativas e invalidação entre `RN-AUTH-09` e `RN-AUTH-11`. |
| INV-029 | Regras de negócio de Autenticação e Acessos — confirmar vocabulário de papéis | ADR-013 | `obsoleta` | Substituída pela enumeração fechada dos sete papéis. |
| INV-030 | Regras de negócio de Autenticação e Acessos — definir HTTP 401 e HTTP 403 | ADR-019 | `trabalho documental` | Reescrita para atualizar regras e contrato com a distinção já decidida. |
| INV-031 | [Requisitos funcionais de Autenticação e Acessos](../../../docs/03-modulos/autenticacao-e-acessos/requisitos-funcionais.md) — criar requisitos de validação e reenvio | ADR-014 | `trabalho documental` | Mantida como validação de Produto para capacidades já definidas pelo ADR. |
| INV-032 | Requisitos funcionais de Autenticação e Acessos — criar requisito de papéis e permissões | ADR-007, ADR-013 e ADR-019 | `trabalho documental` | Mantida como validação de Produto, retirando a aprovação de ADR como pré-condição. |
| INV-033 | [FEAT-AUTH-001 — Login por e-mail e senha](../../../docs/03-modulos/autenticacao-e-acessos/features/feat-auth-001-login-por-email-e-senha.md) — aprovar validades | ADR-005 | `trabalho de implementação` | Reescrita com as validades decididas e a divergência do backend; sessão encaminhada para `TASK-AUTH-015`. |
| INV-034 | [FEAT-AUTH-002 — Renovação do acesso](../../../docs/03-modulos/autenticacao-e-acessos/features/feat-auth-002-renovacao-do-acesso.md) — aprovar rotação e reutilização | ADR-005 | `obsoleta` | Substituída pela afirmação da decisão aceita. |
| INV-035 | FEAT-AUTH-002 — aplicar *pepper* ao refresh token | ADR-005 | `trabalho de implementação` | Mantida e encaminhada para `TASK-AUTH-016`. |
| INV-036 | [FEAT-AUTH-005 — Identidade do usuário autenticado](../../../docs/03-modulos/autenticacao-e-acessos/features/feat-auth-005-identidade-do-usuario-autenticado.md) — confirmar vocabulário de papéis | ADR-013 | `trabalho de implementação` | Reescrita para validar o backend contra a enumeração aceita; encaminhada para `TASK-AUTH-026`. |
| INV-037 | FEAT-AUTH-005 — conciliar claims | ADR-005 | `conflito residual` | Mantida com o conjunto de claims vigente e encaminhada para `TASK-AUTH-014`; o arquivo dessa Task não está presente no acervo atual. |
| INV-038 | [FEAT-AUTH-006 — Redefinição de senha](../../../docs/03-modulos/autenticacao-e-acessos/features/feat-auth-006-redefinicao-de-senha.md) — decidir fluxo de recuperação | ADR-014 | `trabalho de implementação` | Reescrita para implementar as três etapas; encaminhada para `TASK-AUTH-027`. |
| INV-039 | FEAT-AUTH-006 — validar duração da comprovação | ADR-014 | `trabalho de implementação` | Reescrita para migrar de 1800 para 600 segundos e distinguir as credenciais; encaminhada para `TASK-AUTH-027`. |
| INV-040 | FEAT-AUTH-006 — confirmar canal | ADR-014 | `obsoleta` | Substituída pela decisão de usar somente e-mail. |
| INV-041 | FEAT-AUTH-006 — definir política da nova senha | ADR-006 | `trabalho de implementação` | Reescrita com a política aceita de 8 a 72 bytes e quatro classes; encaminhada para `TASK-AUTH-017`. |
| INV-042 | FEAT-AUTH-006 — definir eventos do novo fluxo | ADR-014 | `trabalho documental` | Mantida com as quatro operações ainda sem cobertura de auditoria. |
| INV-043 | [FEAT-AUTH-007 — Limite de requisições](../../../docs/03-modulos/autenticacao-e-acessos/features/feat-auth-007-limite-de-requisicoes-nas-rotas-de-autenticacao.md) — registrar *fail closed* | ADR-009 | `obsoleta` | Substituída pela decisão vigente do ADR-009. |
| INV-044 | [FEAT-AUTH-008 — Auditoria](../../../docs/03-modulos/autenticacao-e-acessos/features/feat-auth-008-auditoria-dos-eventos-de-autenticacao.md) — aprovar retenção e integridade | ADR-008 | `obsoleta` | Substituída pelos prazos e pelo armazenamento imutável definidos no ADR-008. |

## Revisões adicionais

O critério que proíbe tratar ADRs aceitos como propostas alcançou menções fora das 44 anotações:

- a tabela de decisões do [HLD geral do SURA](../../../docs/02-arquitetura/hld/hld-geral-sura.md) foi atualizada de `Proposto` para `Aceito`;
- a referência da [FEAT-AUTH-003 — Confirmação de atividade da sessão](../../../docs/03-modulos/autenticacao-e-acessos/features/feat-auth-003-confirmacao-de-atividade-da-sessao.md) foi atualizada para `Aceito`;
- `TASK-AUTH-017` e `TASK-AUTH-020` são documentos aprovados e receberam versões espelhadas em `rascunhos/`, com campos de aprovação vazios, para corrigir as referências ao ADR-006 sem alterar diretamente o acervo aprovado.

## Pendência de governança

Os mapas de área e de módulo exigidos pelas convenções foram removidos do acervo pelo commit `51ed8db`. Por isso este documento não inclui links de rodapé para arquivos inexistentes. A divergência entre as convenções vigentes e a estrutura atual do repositório precisa ser resolvida pela governança documental.

---

**Área:** Documentação · **Task:** [TASK-DOC-027](../../../docs/09-tasks/documentacao/task-doc-027-revisar-anotacoes-e-pendencias-obsoletas.md)
