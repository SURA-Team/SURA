---
name: "sura-commit"
description: "Commita, no padrão do SURA, o resultado de uma etapa do Spec Kit. Acionada pelo gancho `sura.commit` de `.specify/extensions.yml` depois de specify, clarify, plan, tasks, analyze, checklist, converge e implement."
argument-hint: "Evento do gancho, como after_plan"
metadata:
  author: "SURA"
user-invocable: true
disable-model-invocation: false
---

# Commit da etapa do Spec Kit

Esta skill roda quando uma skill `speckit-*` termina e encontra o gancho `sura.commit` em `.specify/extensions.yml`. Ela commita o resultado da etapa na branch da spec, com o script `scripts/speckit_commit.py`. As regras de processo estão na seção "Spec-Driven Development" do `AGENTS.md`.

## Passos

1. **Descubra o evento.** É o gancho que chamou esta skill, como `after_plan` ou `after_implement`. Se a skill foi chamada à mão, use o argumento recebido. Sem evento, pergunte qual etapa terminou.
2. **Escreva o corpo da mensagem** (opcional, recomendado em `after_plan`, `after_clarify` e `after_implement`): de 2 a 6 linhas em português do Brasil, dizendo o que a etapa produziu e citando os identificadores do acervo (`RN-`, `ADR-`, `DEC-`). Grave o texto num arquivo temporário com a ferramenta de escrita de arquivos, nunca com `echo` no shell, e passe o caminho em `--corpo-arquivo`.
3. **Coautoria.** Se a sessão tem uma linha de atribuição para commits, passe o nome e o e-mail dela em `--co-autor`, sem o prefixo `Co-Authored-By:`.
4. **Rode o script** a partir da raiz do repositório:

   ```bash
   python3 scripts/speckit_commit.py <evento> [--corpo-arquivo <caminho>] [--co-autor "Nome <email>"]
   ```

5. **Informe o resultado** em uma ou duas linhas: o commit criado ou "nada a commitar", os arquivos que ficaram de fora e o motivo de uma recusa.
6. **Ofereça enviar, com um ok só.** O commit está só nesta máquina: sem o envio, a equipe não o vê, e o número da spec não fica reservado. São dois comandos: `git push -u origin <branch>` e, se a branch ainda não tem PR, `gh pr create --draft --base dev --title "<chave — assunto>" --body-file <arquivo>`, com o modelo `.github/pull_request_template.md`. Se a tarefa da parte ainda não tem responsável no Suricato, inclua no mesmo ok o item 6 do passo 5 da `/sura-proximo`.
7. **Diga o próximo passo:** a etapa que vem depois ou o que falta para o PR entrar na `dev`, conforme "Branches e pull requests" do `AGENTS.md`. No código, são as tarefas abertas da parte, o `/code-review` e a foto da tela. Quando as tarefas acabarem, complete a descrição com `gh pr edit --body-file <arquivo>`: "O que mudou" no passado, "Como conferir", "Decisões" e só as caixas verdadeiras. Pergunte à pessoa "O que eu aprendi" e escreva as palavras dela. O PR sai do rascunho quando ela pedir, e o merge é sempre dela.

## O que o script garante

- Recusa `main`, `dev`, HEAD destacado e a pasta de uma spec na branch de outra. Numa recusa, não tente contornar: diga à pessoa que a etapa ficou sem commit e proponha o caminho que a mensagem indica.
- Commita só a pasta da spec (de `.specify/feature.json`), `specs/mapas/`, `docs/` e, em `after_implement` e `after_converge`, também `services/`, `apps/`, `packages/` e `infra/`. O que já estava preparado fora disso continua preparado, sem entrar no commit.
- Nunca commita `.env`, chaves nem credenciais.
- Mensagem `docs(specs): SPEC-042-2 — <etapa>` nas etapas de documento e `feat: SPEC-042-4 — <etapa>` na implementação e na convergência, com a chave da parte.

## O que esta skill não faz

- Não envia, não abre PR nem o tira do rascunho sem a pessoa pedir ou dar o ok. Não faz merge.
- Não usa `--no-verify` nem pula os ganchos do Git. Se um gancho falhar, mostre o erro e pare.
- Não commita arquivos que ficaram de fora. Se eles fazem parte da etapa, avise a pessoa.
