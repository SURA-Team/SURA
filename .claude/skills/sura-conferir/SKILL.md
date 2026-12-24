---
name: "sura-conferir"
description: "Confere se dá para começar uma etapa do Spec Kit no SURA: número da spec, dependências, branch e pasta. Acionada pelo gancho `sura.conferir` de `.specify/extensions.yml` antes de specify, plan, tasks e implement."
argument-hint: "Evento do gancho, como before_implement, e o número, a spec ou a parte pedida"
metadata:
  author: "SURA"
user-invocable: true
disable-model-invocation: false
---

# Conferência antes da etapa

Esta skill roda quando uma skill `speckit-*` começa e encontra o gancho `sura.conferir` em `.specify/extensions.yml`. Ela chama o script `scripts/speckit_conferir.py`, que só avisa. As regras estão na seção "Spec-Driven Development" do `AGENTS.md`.

## Passos

1. **Descubra o evento.** É o gancho que chamou esta skill: `before_specify`, `before_plan`, `before_tasks` ou `before_implement`.
2. **Rode o script** a partir da raiz do repositório, antes de escrever qualquer arquivo. Passe só o número, a spec ou a parte que a pessoa pediu. Se ela não pediu nenhum, vale a branch.

   ```bash
   python3 scripts/speckit_conferir.py before_specify [042]
   python3 scripts/speckit_conferir.py before_plan [SPEC-042]
   python3 scripts/speckit_conferir.py before_tasks [SPEC-042]
   python3 scripts/speckit_conferir.py before_implement [SPEC-042-4] [--telas-prontas SPEC-042-3]
   ```

3. **As linhas sem "Atenção" são para você.** A que começa por "Faça só" é o limite da etapa: programe só aquelas tarefas e pare, mesmo que o `tasks.md` tenha outras abertas.
4. **As linhas com "Atenção" são para a pessoa.** Diga o que falta e o caminho, em poucas palavras. Para PO, designer e QA, sem comando nem termo do Git: "esta spec precisa de uma branch própria. Posso criar?". Sem nenhuma, siga a etapa sem comentar a conferência, nem os títulos em inglês que o Spec Kit manda mostrar, como "Extension Hooks".
   - **Branch, pasta ou número errado:** proponha a correção e a faça com o ok dela, antes de seguir. Se há trabalho sem commit (`git status`), pergunte o que fazer com ele antes de trocar de branch.
   - **Parte que espera outra:** recomende o que o script indicou no lugar dela.
   - **Telas:** procure a subtarefa no Suricato com `buscar_tarefas`. Se está concluída, rode de novo com `--telas-prontas`. Sem a conexão, pergunte à pessoa.
   - **Falta o mapa ou o plano:** diga quem faz e mostre o PR, se houver.
5. **Se ela quiser adiantar mesmo assim**, siga, inclusive se já tiver outra parte aberta. Antes, avise que o PR só entra quando o que ele usa estiver na `dev` e recomende terminar a parte aberta. Comece a parte pelo passo 5 da `/sura-proximo`, com branch e PR próprios, para o código não entrar no PR de outra. Pergunte o motivo e anote em "Decisões" no PR.

## O que esta skill não faz

- Não trava a etapa, não cria branch sem o ok e não faz merge.
- Não altera o Suricato.
