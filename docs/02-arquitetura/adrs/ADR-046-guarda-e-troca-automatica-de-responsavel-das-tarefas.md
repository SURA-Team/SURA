---
tipo: adr
status: aprovado
identificador: ADR-046
decisao: aceito
modulo: gerenciamento-de-tarefas
area: arquitetura
atualizado_em: 2026-12-18
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - modulo/gerenciamento-de-tarefas
  - area/arquitetura
---

# ADR-046 — Guarda e troca automática de responsável das tarefas

| Campo | Valor |
| --- | --- |
| Status | Aceito |
| Data | 2026-12-04 |
| Decisores | Tech Lead |
| Decisão no Suricato | `DEC-024` (q1 a q3, decididas em 2026-12-02 e confirmadas em reunião em 2026-12-04) e `DEC-035` (q1, decidida em 2026-12-04), na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes) |
| Revisão | Em 2026-12-18, pela [SPEC-038 — Painel da equipe](../../../specs/038-painel-da-equipe/spec.md), decisão do Tech Lead: a guarda dos avisos de tarefa e a leitura da tarefa da equipe pelo gestor estão no [ADR-061 — Avisos de tarefa e painel da equipe](ADR-061-avisos-de-tarefa-e-painel-da-equipe.md), sem mudar este ADR. Em 2026-12-08, pela [SPEC-036 — Minhas tarefas](../../../specs/036-minhas-tarefas/spec.md), decisão do Tech Lead: a tarefa devolvida, sem responsável, cujo criador é inativado passa ao gestor organizacional de quem criou, como na DEC-035 (item 2), e o lembrete excluído pela pessoa conta a guarda da exclusão (item 1) |

## Contexto

A [SPEC-035 — Criar e atribuir tarefa](../../../specs/035-criar-e-atribuir-tarefa/spec.md) precisa saber por quanto tempo as tarefas são guardadas e o que acontece com elas quando o responsável é inativado ou transferido de propriedade (FR-016 a FR-018). A PO respondeu em 2026-12-02. As respostas passam no teste de mão única do [ADR-032 — Quem decide e como se aprova](ADR-032-quem-decide-e-como-se-aprova.md): excluem dados e tocam a LGPD (itens 1 e 3) e mudam quem vê a tarefa (item 3).

O SURA não tem mensageria (HLD geral, seção 5.4), e nenhum serviço avisa o Gerenciamento de Tarefas da inativação ou da transferência.

## Decisão

1. **Guarda (DEC-024 q1):**
   - tarefas, lembretes e o histórico funcional deles são guardados por 5 anos;
   - o prazo conta da conclusão da tarefa e, no lembrete excluído na inativação ou pela pessoa (SPEC-036), da exclusão. A tarefa aberta não é excluída pela guarda;
   - depois do prazo, a tarefa e o histórico dela são apagados automaticamente, por uma rotina com usuário de banco próprio, o único com permissão de exclusão;
   - a trilha de auditoria segue o próprio prazo, do [ADR-008](ADR-008-retencao-e-integridade-da-auditoria.md).
2. **Inativação do responsável (DEC-024 q2):**
   - as tarefas abertas atribuídas a ele passam ao gestor organizacional dele (`RN-ORG-113` a `RN-ORG-115`), resolvido por Estrutura Organizacional;
   - sem gestor ativo, ou quando o gestor é o próprio inativado, voltam para quem criou;
   - se quem criou também estiver inativo, passam ao gestor organizacional de quem criou; sem ele, ficam como estão, e o caso é registrado no log (DEC-035);
   - os lembretes dele são excluídos: saem de toda leitura, mas a linha e o histórico ficam até o fim do prazo de guarda;
   - a tarefa devolvida, que fica sem responsável e é conduzida por quem a criou (SPEC-036), passa ao gestor organizacional de quem criou quando quem criou é inativado, e deixa de estar devolvida. Sem gestor ativo, fica como está, e o caso é registrado no log, como na DEC-035.
3. **Transferência do responsável para outra propriedade (DEC-024 q3):** as tarefas abertas que outras pessoas atribuíram a ele voltam para quem criou. Os lembretes dele continuam com ele.
4. **Registro da troca:** toda troca automática entra no histórico funcional como alteração feita pelo sistema, com o motivo, o responsável anterior e o novo ([ADR-029](ADR-029-historico-funcional-separado-da-auditoria.md)), e gera evento de auditoria.
5. **Como o serviço fica sabendo:** o Serviço de Gerenciamento de Tarefas reconcilia periodicamente os responsáveis das tarefas abertas com o Serviço de Usuários, a cada 15 minutos por padrão. Nenhum outro serviço muda.

## Consequências

- A troca acontece em até um intervalo da reconciliação depois da inativação ou da transferência.
  - O inativado não acessa as tarefas nesse intervalo, porque perde as sessões na hora ([ADR-005](ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md)).
  - O transferido continua vendo, por até 15 minutos, tarefas que já via.
- O serviço guarda a propriedade e o setor do responsável e de quem criou de cada tarefa aberta, porque o vínculo do inativado não fica disponível no Serviço de Usuários.
- A tarefa cujo responsável e cujo criador estão inativos, sem gestor de nenhum dos dois, fica sem quem a conduza até alguém a reatribuir; o caso aparece no log. O mesmo vale para a tarefa devolvida cujo criador foi inativado sem gestor ativo.
- Estrutura Organizacional ganha a operação interna `resolveOrganizationalManager`. Enquanto o responsável do setor não existir (SPEC-009 e SPEC-013), o gestor é o responsável da propriedade.
- O apagamento depois de 5 anos é irreversível. O prazo depende de validação do jurídico ou do DPO, como na DEC-007, e muda por configuração.
- A rotina de guarda precisa de agendamento diário no ambiente que executa o serviço, definido com a escolha do provedor ([ADR-044](ADR-044-provedor-de-nuvem-em-avaliacao.md)), antes de 2031, quando a primeira tarefa completa o prazo.
- Para desfazer a troca automática, é preciso reverter cada troca pelo histórico: o sistema não sabe distinguir uma tarefa movida de uma reatribuída por pessoa depois.

## Alternativas consideradas

| Alternativa | Por que não |
| --- | --- |
| Aviso do Serviço de Usuários ao fim da inativação e da transferência, mais a reconciliação, como na sincronização do Chat proposta pela SPEC-022 | Entrega na hora, mas acrescenta uma chamada e uma operação interna à inativação e à transferência, que já estão sendo alteradas por outros PRs. Fica como evolução se o atraso não bastar |
| Chamada antes do commit, que recusa a inativação se Tarefas falhar | Uma falha de Tarefas impediria o RH de inativar alguém |
| Fila gerenciada | Mensageria exige ADR novo (HLD geral, seção 5.4), e o volume não pede |
| Manter as tarefas com o inativado | Ninguém conduziria a demanda, contra a dor que o módulo resolve |
| Guarda sem prazo | Mantém dado pessoal sem finalidade, contra a LGPD |

## Referências

- [SPEC-035 — Criar e atribuir tarefa](../../../specs/035-criar-e-atribuir-tarefa/spec.md), FR-016 a FR-018 e casos de borda, e o [plano da SPEC-035](../../../specs/035-criar-e-atribuir-tarefa/plan.md), decisões D10, D11, D12 e D14;
- [SPEC-036 — Minhas tarefas](../../../specs/036-minhas-tarefas/spec.md), FR-009 e FR-010, e a [pesquisa da SPEC-036](../../../specs/036-minhas-tarefas/research.md), decisões D5, D9 e D13;
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md), `RN-ORG-113` a `RN-ORG-115` e `RN-ORG-118`;
- [ADR-008 — Retenção e integridade da auditoria](ADR-008-retencao-e-integridade-da-auditoria.md);
- [ADR-029 — Histórico funcional separado da auditoria](ADR-029-historico-funcional-separado-da-auditoria.md).
