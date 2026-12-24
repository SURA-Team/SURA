---
tipo: adr
status: aprovado
identificador: ADR-065
decisao: aceito
area: arquitetura
atualizado_em: 2026-12-24
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - area/arquitetura
---

# ADR-065 — Specs em partes e `dev` liberada pela CI

| Campo | Valor |
| --- | --- |
| Status | Aceito |
| Data | 2026-12-24 |
| Decisores | Tech Lead |
| Substitui | [ADR-032 — Quem decide e como se aprova](ADR-032-quem-decide-e-como-se-aprova.md) e [ADR-039 — Spec-Driven Development com o Spec Kit](ADR-039-spec-driven-development-com-spec-kit.md) |

## Contexto

Em um mês de Spec-Driven Development, o time entregou 41 specs e passou a entender melhor o sistema. A diretoria recebeu bem o resultado. As specs e a IA ficam. O que atrasou foi o processo em volta delas:

| O que travou | Medida |
| --- | --- |
| Specs que dependem umas das outras | 34 de 40 dependiam. Esperaram 16 dias, em mediana, pelo plano; as outras 6 esperaram 5 dias |
| Dependência descoberta tarde | Só 28% estavam escritas na spec antes do plano |
| Spec inteira num PR só | Cerca de 9,6 mil linhas por PR. O contrato e quase 90% do servidor da SPEC-022 estavam prontos em 2026-12-02 e só entraram na `dev` em 2026-12-07; a SPEC-024 esperou por eles |
| Tela conferida por inteiro | Telas com peças de até 5 specs. Peça de outra spec era escondida do frame e virava "erro" quando entrava na `dev` |
| Pergunta que era formalidade | 97% das recomendações foram aceitas como propostas |
| Homologação numa pessoa só | 21 cenários por spec, em mediana, mais a revisão de código |

Além disso, as regras de processo estavam repetidas em mais de dez documentos e às vezes se contradiziam.

## Decisão

1. **As regras de processo moram só no [AGENTS.md](../../../AGENTS.md)**, e os princípios de engenharia, na [constituição](../../../.specify/memory/constitution.md). Este ADR guarda só o motivo. Ajuste no processo muda o `AGENTS.md` por PR, sem ADR novo.
2. **Spec só para o que muda o sistema:** funcionalidade ou tela nova, contrato, dado salvo ou permissão. Ajuste no que já existe vai direto para PR.
3. **Cada spec anda em partes.** Especificação, plano com contrato, telas, servidor e app entram na `dev` separados, cada um com seu PR. A dependência passa a ser entre partes, e não entre specs.
4. **Specs que se relacionam andam em grupo, com um mapa feito antes dos planos.** Cada dado, rota, evento e peça de tela tem uma spec dona.
5. **A CI verde libera a `dev`; a aprovação de outra pessoa libera a `main`.**
6. **As telas são desenhadas depois do plano e conferidas por peça**, e não pela tela inteira.
7. **Decisão fácil de desfazer segue com a recomendação.** Só espera resposta a decisão de mão única.
8. **A homologação é pela jornada do grupo**, com a ajuda de quem fez, de um colega e do Tech Lead.

## Consequências

- O que fica pronto destrava as outras specs assim que entra na `dev`, em PRs pequenos.
- Perde-se a revisão de outra pessoa antes da `dev`. No lugar dela ficam a CI, a revisão da IA, o teste de um colega, a jornada do QA e a aprovação para a `main`. O código de risco alto continua com revisão do Tech Lead.
- A `dev` pode ter funcionalidade incompleta. Por isso, cada parte só entra se funcionar com o que já está lá, e o contrato ainda sem código leva a marca `x-sura-status`.
- O ADR-032 e o ADR-039 ficam como histórico. Os documentos que os citam continuam certos sobre a data em que foram escritos.
- Depois do piloto e de duas sprints, o time mede a espera pelo plano, o tamanho do PR e o tempo do QA por jornada. O que não melhorar é revisto.

## Alternativas consideradas

- **Continuar com um PR por spec e empilhar branches:** descartada, porque o contrato e o servidor prontos continuariam esperando o app.
- **Voltar aos PRs separados de spec e plano com aprovação em cada um**, como até 2026-11-24: descartada, porque havia 19 PRs esperando revisão. Agora há PRs separados, mas sem espera.
- **Passar o plano para os devs:** descartada, porque a espera vinha da dependência entre specs, e não de quem escreve o plano.
- **Dispensar a spec quando o trabalho cabe em um PR:** descartada, porque toda spec já era um PR. O que decide é o que muda.

## Referências

- [AGENTS.md](../../../AGENTS.md)
- [Constituição do SURA](../../../.specify/memory/constitution.md)
