---
name: "sura-proximo"
description: "Diz o próximo passo de quem trabalha no SURA, conforme a função informada: dev, techlead, po, designer ou qa. Use quando a pessoa perguntar o que fazer agora, qual parte pegar, o que está livre ou quem está com o quê. Com o ok dela, começa a parte: branch, PR em rascunho e responsável."
argument-hint: "A função: dev, techlead, po, designer ou qa. Quem tem duas informa as duas"
metadata:
  author: "SURA"
user-invocable: true
disable-model-invocation: false
---

# O que eu faço agora

Mostra o próximo passo de cada função, a partir do `tasks.md` das specs na `dev`, dos PRs abertos e do Suricato. As regras estão no `AGENTS.md`.

## 1. Descubra a função

A pessoa informa no comando: `/sura-proximo dev`. Se faltar, pergunte qual é, com as cinco opções, e pare aí: não adivinhe pelo nome nem pelo histórico. Aceite duas, como `po designer`.

## 2. Veja o que o Git sabe

```bash
python3 scripts/sura_proximo.py <função> [<função>] [--telas-prontas SPEC-042-3]
```

Se ele avisar que não viu os PRs abertos, resolva isso primeiro: peça à pessoa para rodar `gh auth login` no terminal. A IA precisa do `gh` também para abrir o PR.

## 3. Complete com o Suricato

Só leitura, e só para o que apareceu no passo 2. Ache cada parte com `buscar_tarefas`: `busca: "SPEC-042-4"`, `incluir_subtarefas: true` e `somente_abertas: false`.

| Função | O que conferir |
| --- | --- |
| Todas | A parte que você vai sugerir já tem outro responsável? Então não sugira |
| `dev` | As telas que o script pediu para conferir. Se houver concluídas, rode de novo com `--telas-prontas`. Depois, os ajustes sem responsável: `busca: "AJUSTE"` |
| `techlead` | Quem está sem parte em andamento |
| `po` | Partes `-1` abertas, que são especificações a escrever, e decisões à espera: `listar_decisoes` com `pendente` e `reaberta` |
| `designer` | A tela já está com alguém ou concluída? |
| `qa` | A spec já está em "Concluído"? Então a jornada dela foi homologada |

Sem a conexão, responda com o que o script mostrou e diga que faltou o Suricato.

## 4. Responda

- **Comece por uma recomendação só**, com o motivo em uma frase: "Pegue a SPEC-044-4: é o servidor das mensagens, e o app espera por ele". Com duas funções, vem primeiro o que destrava mais gente. Se a parte é difícil, sugira fazer em par.
- **Dev com uma parte aberta termina antes de pegar outra.** PO, Tech Lead e designer podem ter mais de uma. Diga o que falta para o PR dela entrar na `dev`, conforme "Branches e pull requests" do `AGENTS.md`. Se ela está parada, diga o que a destrava.
- Depois, até 2 alternativas. Para `techlead`, mostre também quem está com o quê e as partes livres.
- **Termine com uma pergunta só**, que já diz o que você vai fazer: "Posso criar a branch, abrir o PR em rascunho e pôr você como responsável?". Esse ok vale para o passo 5 inteiro. Para as telas: "Posso pôr você como responsável?". Para quem já começou uma parte: "Posso terminar as tarefas que faltam e completar a descrição do PR?".

## 5. Comece, com o ok da pessoa

| Trabalho | Branch | Título do PR | Comando seguinte |
| --- | --- | --- | --- |
| Especificação | `feat/SPEC-042-1-especificacao` | `SPEC-042-1 — Especificação: <nome>` | `/speckit-specify` com o número 042 |
| Mapa do grupo | `docs/mapa-<grupo>` | `docs: mapa do grupo <grupo>` | `/sura-mapa <grupo>` |
| Plano | `feat/SPEC-042-2-plano` | `SPEC-042-2 — Plano: <nome>` | `/speckit-plan SPEC-042` |
| Código de uma parte | A que o script ou a `/sura-conferir` mostrou | `SPEC-042-4 — Servidor das conversas` | `/speckit-implement SPEC-042-4` |
| Ajuste | `fix/AJUSTE-015-<nome-curto>` | `AJUSTE-015 — <o que muda>` | Faça o ajuste |
| Telas no Figma | Sem branch nem PR: só o item 6 | — | — |
| Jornada do grupo | Sem branch nem PR | — | `/sura-homologar <grupo>` |

1. `git status`: se houver trabalho sem commit, pare e pergunte o que fazer com ele.
2. `git fetch origin` e `git switch -c <branch> --no-track origin/dev`. Se a branch já existe e é da pessoa, `git switch <branch>` e pule o que já está feito. Se é de outra pessoa, pare: ela já começou.
3. Numa spec, grave a pasta em `.specify/feature.json`: `{"feature_directory": "specs/042-conversas"}`. Faça isso a cada troca de branch, também ao voltar para uma parte já começada. Na especificação, quem grava é o `/speckit-specify`.
4. Commit vazio de início, para a equipe já ver o PR: `git commit --allow-empty -m "feat: SPEC-042-4 — início"`, com `fix:` no ajuste e `docs:` no mapa. Depois, `git push -u origin <branch>`.
5. PR em rascunho: `gh pr create --draft --base dev --title "<título>" --body-file <arquivo>`. O arquivo segue `.github/pull_request_template.md`. Preencha só "O que mudou", com o que o PR vai entregar. O resto se completa no fim, pelo passo 7 da `/sura-commit`.
6. No Suricato, ponha a pessoa (`quem_sou_eu`) como responsável pela tarefa, com `atualizar_tarefa`. O status muda sozinho com o PR; só nas telas, que não têm PR, ponha "Em andamento". Não crie a spec nem as partes à mão, para não duplicar: a spec e as partes 1 e 2 nascem com o primeiro PR dela, e as outras, com o merge do plano. Se a tarefa ainda não aparece, espere o check "Avisar o Suricato" do PR, que leva alguns segundos. O mapa não tem tarefa. Sem a conexão, peça à pessoa para fazer isso na tela.
7. Diga o que ficou pronto, o que falhou e o comando seguinte.

## O que esta skill não faz

- Não faz merge nem liga o merge automático. Só tira o PR do rascunho se a pessoa pedir.
- Não muda tarefa de outra pessoa nem responde decisão.
- Não define a ordem dos grupos: ela é do Tech Lead com PO.
