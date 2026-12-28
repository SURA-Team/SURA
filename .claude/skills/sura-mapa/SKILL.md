---
name: "sura-mapa"
description: "Escreve o mapa de um grupo de specs do SURA antes dos planos: que spec cuida de cada dado, rota, evento, regra e peça de tela, em que ordem as histórias entram e que dúvidas faltam responder. Use quando as especificações do grupo já estão na dev, ou quando um plano descobrir uma dependência nova."
argument-hint: "O grupo, como está no spec.md. Ex.: chat"
metadata:
  author: "SURA"
user-invocable: true
disable-model-invocation: false
---

# Mapa do grupo

O mapa é um plano raso do grupo inteiro, feito antes dos planos de cada spec. Ele acha cedo as dependências, que quase nunca estão escritas nas especificações: a história diz "a lista mostra quantas tarefas a pessoa tem", e não diz que quem conta é outra spec. O Tech Lead pede o mapa e responde às dúvidas. As regras estão em "Mapa e dependências", no `AGENTS.md`.

## 1. Prepare

1. Veja as specs do grupo em `python3 scripts/sura_proximo.py techlead`. Se PO ainda vai escrever outra para o grupo, avise: ela pode mudar a ordem.
2. Trabalhe na branch `docs/mapa-<grupo>`. Se ela não existe, crie a partir da `dev` atualizada e abra o PR em rascunho.

## 2. Leia

- O `spec.md` de cada spec do grupo, inteiro. É a fonte principal.
- Os ADRs, e não só os citados: a especificação quase nunca cita os que mais decidem.
  - Os do módulo e os que falam das specs ou das decisões do grupo: `git grep -lE "modulo/<módulo>|SPEC-042|DEC-123" -- docs/02-arquitetura/adrs`. O nome do módulo é o da pasta em `docs/03-modulos/`, e pode ser diferente do nome do grupo.
  - Os que valem para todos os módulos: ADR-019 (respostas de acesso), ADR-029 (histórico), ADR-030 (permissões por cargo) e ADR-031 (chamada entre serviços).
- Os contratos que as specs tocam, em `docs/04-contratos/`. São arquivos longos: comece por `grep -nE "operationId|x-sura-status|x-sura-consumidor"`.
- A página do módulo, se houver, os outros mapas, em `specs/mapas/`, e as decisões, também as que esperam resposta (`listar_decisoes`).
- O código, só para saber o que já existe: serviços, rotas, tabelas, eventos e componentes de tela.

Não escreva o plano. Se a pergunta é "como fazer", ela é do plano. Se é "quem faz" ou "quem vem antes", é do mapa.

## 3. Passe história por história

Para **cada história de cada spec**, responda às nove perguntas. Faça o mesmo com o caso de borda e com a regra que não aparecem em nenhuma história: é ali que ficam as dependências mais caras. Não pule nenhuma, nem quando parecer óbvia. Anote para você o que cada uma cria e o que usa, com a fonte; o mapa leva só o resultado.

| Pergunta | O que costuma aparecer |
| --- | --- |
| 1. Por onde a pessoa chega a esta tela, o que ela abre a partir daqui e para onde volta? | Abrir outra tela num ponto exato, que é entrega de outra spec |
| 2. Quem grava cada dado que ela mostra, filtra ou conta? | Campo que só existe depois de outra spec |
| 3. O que ela faz com um item editado, apagado, vencido ou de quem saiu? | Estado que outra spec cria |
| 4. Quem precisa saber na hora que algo mudou? | Evento ou aviso, que várias specs usam |
| 5. Que rota, corpo de envio, tabela ou tela já existente ela muda? | Outra spec do grupo muda a mesma coisa |
| 6. O que ela pede a outro serviço? A operação existe no contrato e aceita quem vai chamar? | Trabalho em outro módulo, fora do grupo |
| 7. Que regra ou tratamento de texto, data, filtro ou permissão ela repete? | Função com uma dona só |
| 8. O que uma regra desta spec apaga, esconde ou bloqueia nas outras? | Exclusão, retenção ou silêncio que as outras precisam respeitar |
| 9. Quem pode usar isto, e como a permissão chega a essa pessoa? | Permissão que só o `admin` tem até entrar no perfil do cargo. Em serviço novo, também o contrato, o banco e o cadastro na Autenticação |

## 4. Escolha as donas e a ordem

- **Uma dona para cada coisa:** a spec que não entrega nada sem ela. Se duas empatam, a que mais specs esperam.
- **Várias specs mudam o mesmo lugar:** a dona cria a forma que aceita crescer, e as outras só acrescentam campos opcionais. Diga isso na linha da dona.
- **História que precisa de duas specs** fica na que entra por último, numa parte só dela. Se a outra é de outro grupo, escreva a mesma linha no mapa dele.
- **Duas specs esperam uma pela outra:** corte o círculo, mudando uma história de lugar ou deixando uma peça para uma parte final. Escreva o corte na coluna "Observação".
- **Falta algo em outro serviço, e nenhuma spec cobre:** fica com a primeira spec do grupo que precisa.
- **Um ADR ou um contrato contradiz a especificação:** vale o ADR, e a correção vai para "Correções no spec.md". ADR que ainda não está na `dev` não é fonte: diga quem vai trazê-lo. Decisão do Suricato mais nova, que contradiz um ADR, vira dúvida.
- **Dependência fraca,** que só melhora o resultado, não segura ninguém: marque "sem esperar".

## 5. Escreva `specs/mapas/<grupo>.md`

Até 150 linhas, neste formato. Cada linha das tabelas cita de onde veio, como "033, história 2". "Observação" tem até 2 frases: o detalhe fica no plano.

```markdown
# Mapa do grupo: <grupo>

**Ordem dos planos**: SPEC-042, SPEC-044, SPEC-045

## Ordem

<!-- Desenho em mermaid, com a seta de quem libera para quem espera. Uma caixa por spec, e outra para a parte que ficou para o fim. Abaixo, uma linha por história que espera algo, também de fora do grupo. -->

| História ou parte | Espera | Por quê |
| --- | --- | --- |

Podem ser programadas ao mesmo tempo: ...

## Quem cuida de quê

| O que | Dona | Quem usa | Observação |
| --- | --- | --- | --- |

## Fora do grupo

<!-- O que falta em outro serviço, módulo ou fornecedor. Apague se não houver. -->

| O que falta | Quem faz | Quem espera | Observação |
| --- | --- | --- | --- |

## Correções no spec.md

<!-- O que o Tech Lead corrige no PR de cada plano. Apague se não houver. -->

| Spec | O que corrigir | Fonte |
| --- | --- | --- |

## Dúvidas

| Nº | Dúvida | Recomendação e motivo | Quem decide | Segura o quê | Resposta |
| --- | --- | --- | --- | --- | --- |
```

Vira dúvida só o que as fontes não respondem **e** que muda dona, ordem ou escopo. Decisão que já espera resposta no Suricato não vira outra: cite o id. Decisão fácil de desfazer segue com a recomendação e vai para o plano. Não invente regra: escreva a recomendação e o motivo.

## 6. Confira antes de mostrar

- Cruze as tabelas: cada item da coluna "Espera" tem uma linha em "Quem cuida de quê", com uma dona só, ou em "Fora do grupo".
- Cada spec do grupo aparece na ordem, e nenhuma seta forma um círculo.
- Releia as perguntas 1, 3 e 8 de cada spec. São as que mais escapam.

## 7. Mostre ao Tech Lead

1. Em até 6 linhas: a ordem, o que pode começar já e a dependência mais importante que não estava escrita.
2. As dúvidas numeradas, com a recomendação. Termine com: "Responda 'aceito todas' ou diga quais mudar, como 'aceito todas, menos a 3'."
3. Escreva as respostas na coluna "Resposta". A que é de PO vai para a aba Decisões do Suricato, com o ok da pessoa e em até 5 linhas sem termo técnico, e o id fica na tabela.
4. Faça o commit e ofereça enviar, como na `/sura-commit`. Com o mapa na `dev`, os planos podem começar, e a coluna "Usa" do `tasks.md` de cada um sai daqui.

## Quando um plano descobre uma dependência nova

Corrija o mapa no mesmo PR do plano: a linha de quem espera, a dona e, se mudou, a ordem.
