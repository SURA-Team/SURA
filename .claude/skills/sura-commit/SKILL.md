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

## O que o script garante

- Recusa `main`, `dev` e HEAD destacado. Numa recusa, não tente contornar: diga à pessoa que a etapa ficou sem commit e por quê.
- Commita só a pasta da spec (de `.specify/feature.json`), `docs/` e, em `after_implement` e `after_converge`, também `services/`, `apps/`, `packages/` e `infra/`. O que já estava preparado fora disso continua preparado, sem entrar no commit.
- Nunca commita `.env`, chaves nem credenciais.
- Mensagem `docs(specs): SPEC-NNN — <etapa>` nas etapas de documento e `feat: SPEC-NNN — <etapa>` na implementação e na convergência.

## O que esta skill não faz

- Não faz push, não abre PR e não marca o PR como pronto.
- Não usa `--no-verify` nem pula os ganchos do Git. Se um gancho falhar, mostre o erro e pare.
- Não commita arquivos que ficaram de fora. Se eles fazem parte da etapa, avise a pessoa.
