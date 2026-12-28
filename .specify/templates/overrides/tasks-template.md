---

description: "Modelo da lista de tarefas, dividida em partes"
---

# Tarefas: [NOME DA FUNCIONALIDADE]

**Chave**: SPEC-[NNN] | **Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md)

<!--
  ============================================================================
  COMO PREENCHER. Apague este comentário no tasks.md gerado.

  1. A organização é por PARTES, e não pelas fases da skill (Setup, Foundational,
     User Story, Polish). Cada parte é um PR, uma branch e uma subtarefa no Suricato.
     - Setup e Foundational entram na parte do servidor que precisa deles.
     - Polish entra na última parte. A página do módulo é atualizada só na última parte
       do grupo; numa spec sozinha, na última parte dela.
     - Não crie as seções de dependências, paralelismo e estratégia: a tabela já diz.
  2. As partes 1, 2 e 3 são sempre as da tabela. Sem tela nova, apague a parte 3 e
     mantenha a numeração das outras.
  3. O servidor é uma parte só. Se ficar grande para uma pessoa ler de uma vez, vira
     uma parte por história. O app é uma parte por história. Spec pequena pode juntar
     servidor e app. Se só uma história depende de outra spec, ponha o servidor e o app
     dela em partes próprias, para a dependência não segurar as outras.
  4. Cada parte funciona sozinha com o que já está na dev, inclusive os testes dela.
  5. "Usa" lista as PARTES que precisam estar na dev antes, desta spec ou de outra
     (SPEC-022-4). Não liste a spec inteira nem o que não impede de começar.
  6. "Dificuldade" é fácil, média ou difícil, para quem está aprendendo. "Risco" é alto
     ou normal, conforme "Risco alto" em "Branches e pull requests" do AGENTS.md. Sugira
     os dois: o Tech Lead confirma.
  7. O número T001 segue em sequência pela spec inteira. Cada tarefa tem a caixa, o
     número, [P] se puder rodar em paralelo, [US1] se for de uma história e o caminho
     do arquivo.
  8. Cada cenário de aceite do spec.md aparece em ao menos uma tarefa de teste, com o
     número dele: "cenário 2 da US1". A regra se testa no servidor, e o que a pessoa vê,
     no app. Se não der para automatizar, a tarefa descreve a verificação manual.
  ============================================================================
-->

## Partes

Cada parte é um PR. O `/speckit-implement SPEC-[NNN]-4` faz só as tarefas da seção dela e para.

| Parte | Entrega | Quem | Usa | Dificuldade | Risco |
| --- | --- | --- | --- | --- | --- |
| SPEC-[NNN]-1 | Especificação | PO | — | — | — |
| SPEC-[NNN]-2 | Plano, contrato e tarefas | Tech Lead | SPEC-[NNN]-1 | — | — |
| SPEC-[NNN]-3 | Telas no Figma | Designer | SPEC-[NNN]-2 | — | — |
| SPEC-[NNN]-4 | Servidor | Dev | SPEC-[NNN]-2, [SPEC-022-4] | [média] | [alto] |
| SPEC-[NNN]-5 | App: [história 1] | Dev | SPEC-[NNN]-3, SPEC-[NNN]-4 | [fácil] | [normal] |
| SPEC-[NNN]-6 | App: [história 2] | Dev | SPEC-[NNN]-3, SPEC-[NNN]-4 | [média] | [normal] |

## SPEC-[NNN]-3: Telas no Figma

A designer desenha a partir desta lista. O link do frame entra aqui quando a tela fica pronta, no PR do app.

| Tela | O que mostra e permite | História | Frame |
| --- | --- | --- | --- |
| [Nome] | [em uma linha, com os dados que o contrato entrega] | US1 | [link] |

## SPEC-[NNN]-4: Servidor

**Entrega**: [o que passa a funcionar quando esta parte entra na `dev`]

**Como conferir**: [o comando ou a chamada que mostra a parte funcionando]

- [ ] T001 [Migração, entidade ou configuração que as rotas precisam] em services/<servico>/...
- [ ] T002 [US1] [Caso de uso e rota] em services/<servico>/src/<pacote>/...
- [ ] T003 [US1] Testes dos cenários 1 e 2 da US1 em services/<servico>/tests/...
- [ ] T004 Atualizar a marca `x-sura-status` das rotas entregues em docs/04-contratos/...

## SPEC-[NNN]-5: App: [história 1]

**Entrega**: [o que a pessoa consegue fazer no app]

**Como um colega testa**: [até 10 passos, de abrir o app ao resultado esperado]

- [ ] T010 [US1] [Tela ou componente] em apps/mobile/src/...
- [ ] T011 [US1] Testes dos cenários 1 a 3 da US1 em apps/mobile/src/...
- [ ] T012 [US1] Conferir por peça com o frame [link] e pôr a foto no PR

## SPEC-[NNN]-6: App: [história 2]

**Entrega**: [...]

**Como um colega testa**: [...]

- [ ] T013 [US2] [...]
- [ ] T014 Atualizar docs/03-modulos/<modulo>/README.md com o que mudou *(só na última parte do grupo)*
