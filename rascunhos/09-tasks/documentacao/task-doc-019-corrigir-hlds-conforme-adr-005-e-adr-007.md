---
tipo: task
status: rascunho
identificador: TASK-DOC-019
modulo:
  - autenticacao-e-acessos
  - estrutura-organizacional
area: documentacao
atualizado_em: 2026-09-23
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
  - area/documentacao
  - modulo/autenticacao-e-acessos
  - modulo/estrutura-organizacional
---

# TASK-DOC-019 — Corrigir os HLDs conforme o ADR-005 e o ADR-007

## Objetivo

Alinhar o HLD geral do SURA e o HLD do módulo de Autenticação e Acessos às decisões aprovadas em 2026-09-23.

## Contexto

Áreas de Arquitetura e Documentação. O [ADR-007](../../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) torna Estrutura Organizacional proprietária de perfis e permissões, o que torna **incorreta** a seção 5.3 do HLD geral, que ainda atribui esse controle à Autenticação. O [ADR-005](../../../docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) altera assinatura, validades e o desenho da sessão.

Enquanto essa correção não for feita, o acervo contém duas afirmações contraditórias sobre quem é dono da autorização.

## Escopo

No [HLD geral do SURA](../../../docs/02-arquitetura/hld/hld-geral-sura.md):

- seção 5.3: transferir o controle de perfis e permissões para Estrutura Organizacional;
- seção 7: registrar RS256 e a distribuição da chave pública;
- seção 11: acrescentar ADR-005, ADR-006 e ADR-007 com situação `Aceito`;
- seção 12: remover as pendências resolvidas por esses três ADRs.

No [HLD do módulo de Autenticação e Acessos](../../../docs/03-modulos/autenticacao-e-acessos/hld-do-modulo.md):

- seção 4: registrar o dispositivo no modelo de dados e revisar a entidade `Role` à luz da nova propriedade;
- seção 6.3: substituir a confirmação de atividade pela sessão deslizante;
- seção 7: remover a operação de confirmação e registrar `GET /auth/me/permissions`;
- seção 10: remover os eventos `SessionActivityConfirmationRequested` e `SessionActivityConfirmed`;
- resolver a pendência da seção 4 sobre `User` ser cópia local ou consulta, agora respondida pelo ADR-007.

## Fora do escopo

- Criação do Overview e do HLD de Estrutura Organizacional, que não existem e constituem entrega própria;
- divergência entre o HLD geral e o HLD do módulo quanto a ECS e EC2, que depende de decisão ainda não tomada;
- tabelas de ADRs nos mapas de área, tratadas junto da promoção de cada ADR.

## Regras e referências

- [ADR-005 — Ciclo de vida dos tokens e sessões](../../../docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md);
- [ADR-006 — Proteção e armazenamento de senhas](../../../docs/02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md);
- [ADR-007 — Modelo de autorização](../../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md);
- [Guia para agentes de IA, seção 4](../../../docs/00-governanca/guia-para-agentes-de-ia.md#4-fonte-de-verdade-e-precedência), quanto à precedência do ADR sobre o HLD.

## Entregáveis

Versões atualizadas dos dois HLDs em `rascunhos/`, espelhando o caminho de destino.

## Critérios de aceite

- [ ] A seção 5.3 do HLD geral atribui perfis e permissões a Estrutura Organizacional e não à Autenticação.
- [ ] A seção 7 do HLD geral registra RS256 e a distribuição da chave pública.
- [ ] A tabela da seção 11 do HLD geral lista ADR-005, ADR-006 e ADR-007 como `Aceito`.
- [ ] A seção 12 do HLD geral não contém mais as pendências sobre ciclo de vida de tokens, proteção de senhas e modelo de autorização.
- [ ] A seção 6.3 do HLD do módulo descreve a sessão deslizante e não menciona confirmação de atividade.
- [ ] A seção 7 do HLD do módulo não lista a operação de confirmação e lista `GET /auth/me/permissions`.
- [ ] A seção 10 do HLD do módulo não contém os dois eventos descontinuados.
- [ ] A pendência da seção 4 sobre `User` cita o ADR-007 como resolvida.
- [ ] Nenhum documento do acervo afirma que a Autenticação é proprietária de perfis e permissões.

## Pendências

Nenhuma.

---

**Área:** [Documentação](../../../docs/00-governanca/areas/area-documentacao.md) · **Módulo:** [Autenticação e Acessos](../../../docs/00-governanca/areas/modulo-autenticacao-e-acessos.md) · [Estrutura Organizacional](../../../docs/00-governanca/areas/modulo-estrutura-organizacional.md)
