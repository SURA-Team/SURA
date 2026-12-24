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
2. Trabalhe na branch `docs/mapa-<grupo>`, criada pelo passo 5 da `/sura-proximo`.

## 2. Leia

- O `spec.md` de cada spec do grupo, inteiro. É a fonte principal.
- A página do módulo, em `docs/03-modulos/`, os contratos que as specs tocam, em `docs/04-contratos/`, e os ADRs citados.
- Os outros mapas, em `specs/mapas/`, e as decisões já respondidas (`listar_decisoes`).
- O código, só para saber o que já existe: rotas, tabelas, eventos e componentes de tela.

Não escreva o plano. Se a pergunta é "como fazer", ela é do plano. Se é "quem faz" ou "quem vem antes", é do mapa.

## 3. Passe história por história

Para **cada história de cada spec**, responda às oito perguntas. Anote o que ela cria e o que ela usa, com a história e a regra de onde veio. É aqui que a dependência escondida aparece, então não pule nenhuma, nem quando parecer óbvia.

| Pergunta | O que costuma aparecer |
| --- | --- |
| 1. Por onde a pessoa chega a esta tela, e o que ela abre a partir daqui? | Abrir outra tela num ponto exato, que é entrega de outra spec |
| 2. Quem grava cada dado que ela mostra, filtra ou conta? | Campo que só existe depois de outra spec |
| 3. O que ela faz com um item editado, apagado, vencido ou de quem saiu? | Estado que outra spec cria |
| 4. Quem precisa saber na hora que algo mudou? | Evento ou aviso, que várias specs usam |
| 5. Que rota, corpo de envio, tabela ou tela já existente ela muda? | Outra spec do grupo muda a mesma coisa |
| 6. O que ela pede a outro serviço? A operação existe no contrato e aceita quem vai chamar? | Trabalho em outro módulo, fora do grupo |
| 7. Que regra ou tratamento de texto, data, filtro ou permissão ela repete? | Função com uma dona só |
| 8. O que uma regra desta spec apaga, esconde ou bloqueia nas outras? | Exclusão, retenção ou silêncio que as outras precisam respeitar |

## 4. Escolha as donas e a ordem

- **Uma dona para cada coisa:** a spec que não entrega nada sem ela. Se duas empatam, a que mais specs esperam.
- **Várias specs mudam o mesmo lugar:** a dona cria a forma que aceita crescer, e as outras só acrescentam campos opcionais. Diga isso na linha da dona.
- **História que precisa de duas specs** fica na que entra por último, numa parte só dela.
- **Duas specs esperam uma pela outra:** corte o círculo, mudando uma história de lugar ou deixando uma peça para uma parte final. Diga o corte.
- **Dependência fraca,** que só melhora o resultado, não segura ninguém: marque "sem esperar".

## 5. Escreva `specs/mapas/<grupo>.md`

Até 150 linhas, neste formato. Cada linha das tabelas cita de onde veio, como "033, história 2".

```markdown
# Mapa do grupo: <grupo>

**Ordem dos planos**: SPEC-042, SPEC-044, SPEC-045

## Ordem

<!-- Desenho em mermaid, com uma caixa por spec e a seta de quem libera para quem espera. Abaixo, uma linha por história que espera algo. -->

| História | Espera | Por quê |
| --- | --- | --- |

Podem começar juntas: ...

## Quem cuida de quê

| O que | Dona | Quem usa | Observação |
| --- | --- | --- | --- |

## Fora do grupo

<!-- O que falta em outro serviço, módulo ou fornecedor. Apague se não houver. -->

## Dúvidas

| Nº | Dúvida | Recomendação e motivo | Quem decide | Segura o quê | Resposta |
| --- | --- | --- | --- | --- | --- |
```

Só vira dúvida o que muda dona, ordem ou escopo, e a que as fontes não respondem. Decisão fácil de desfazer segue com a recomendação e vai para o plano. Não invente regra: escreva a recomendação e o motivo.

## 6. Confira antes de mostrar

- Tudo o que uma história espera tem uma linha em "Quem cuida de quê", com uma dona só.
- Cada spec do grupo aparece na ordem, e nenhuma seta forma um círculo.
- Releia as perguntas 1, 3 e 8 de cada spec. São as que mais escapam.

## 7. Mostre ao Tech Lead

1. Em até 6 linhas: a ordem, o que pode começar já e a dependência mais importante que não estava escrita.
2. As dúvidas numeradas, com a recomendação. Termine com: "Responda 'aceito todas' ou diga quais mudar, como 'aceito todas, menos a 3'."
3. Escreva as respostas na coluna "Resposta". A que é de PO vai para a aba Decisões do Suricato, com o ok da pessoa e em até 5 linhas sem termo técnico, e o id fica na tabela.
4. Faça o commit e ofereça enviar, como na `/sura-commit`. Com o mapa na `dev`, os planos podem começar, e a coluna "Usa" do `tasks.md` de cada um sai daqui.

## Quando um plano descobre uma dependência nova

Corrija o mapa no mesmo PR do plano: a linha de quem espera, a dona e, se mudou, a ordem.
