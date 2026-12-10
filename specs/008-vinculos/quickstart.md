# Guia de validação: Vínculos — setores do tipo, cargos do setor e cargo superior

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-04, revista em 2026-12-07 (DEC-045) e em 2026-12-09 (esclarecimento de 2026-12-09 do `spec.md`)

Este guia mostra como conferir que a funcionalidade está pronta. As regras e os casos de teste estão em [contracts/regras-do-aplicativo.md](contracts/regras-do-aplicativo.md); o estado das telas, no [modelo de dados](data-model.md).

## Pré-requisitos

- Dependências do aplicativo instaladas em `apps/mobile/`, conforme o [`apps/mobile/AGENTS.md`](../../apps/mobile/AGENTS.md).
- Modo de mock do aplicativo, conforme [`apps/mobile/docs/mocks.md`](../../apps/mobile/docs/mocks.md), para todos os cenários.
- Para o modo API dos bloqueios de retirada (cenário 7 da história 1 e cenário 5 da história 2): merge da SPEC-010 na `dev`, novo merge da `dev` nesta branch e o ambiente local do [README.md](../../README.md) com o `org-api` e o `users-api` (ADR-022).
- Para os cenários 1 e 2 da história 4: merge da SPEC-006, da SPEC-007 e da SPEC-014 na `dev` e novo merge nesta branch.

## 1. Testes automatizados

Em `apps/mobile/`:

```bash
npm test
npm run lint
npx tsc --noEmit
```

Resultado esperado: tudo verde, incluindo os testes de `src/features/links/__tests__/` com as tabelas das seções 1 a 5 de [contracts/regras-do-aplicativo.md](contracts/regras-do-aplicativo.md), e os testes do cadastro de setor e de cargo com o parâmetro `origin=links`.

Não há mudança no `org-api`; a suíte dele não precisa rodar por esta spec.

## 2. Roteiro no aplicativo (modo de mock)

Entre com um usuário `admin` do mock e abra **Vínculos**.

| # | Passo | Resultado esperado | Frame |
| --- | --- | --- | --- |
| 1 | **Propriedades** | Sede e Hotéis com "N setores" e "Pode editar", sem quantidade de propriedades | VINC 03.1 |
| 2 | Abrir **Hotéis** | Todos os setores ativos, com os do tipo marcados, "X de Y selecionados"; **+ Adicionar setor** no fim da lista | VINC 08.06 |
| 3 | Marcar **Qualidade** e **Tecnologia** | "X+2 de Y selecionados"; **Salvar alterações (2)**; nada gravado ainda | VINC 08.07 |
| 4 | Tocar em **+ Adicionar setor** e cancelar o cadastro | Volta à seleção sem nada novo marcado | — |
| 5 | Tocar em **+ Adicionar setor** e cadastrar um setor | Volta à seleção com o setor novo marcado, "Setor cadastrado e marcado. Salve para aplicar." e **Salvar alterações (3)**; nada gravado ainda | VINC 08.13 |
| 6 | Mudar uma marca e tocar em **Cancelar** | **Descartar alterações?**; **Continuar editando** mantém a seleção | VINC 08.18 |
| 7 | **Limpar seleção** e salvar | "0 de Y"; erro de nenhum setor selecionado; nada enviado | VINC 08.11 |
| 8 | Remarcar, salvar | **Esta troca vale para todo o tipo** com **Salvar troca** e **Voltar** | VINC 14 |
| 9 | **Salvar troca** | "Alterações salvas"; botão volta a **Salvar alterações** desabilitado | VINC 09.1 |
| 10 | Mudar uma marca e tocar em **Voltar** do cabeçalho | **Descartar alterações?** com **Sim, descartar** | VINC 10.1 |
| 11 | Retirar o setor marcado no mock com usuários ativos e salvar | Pop-up de bloqueio com as propriedades e os usuários ativos e só **Entendi**; lista sem mudança; nenhum convite citado como impedimento | VINC 08.20 |
| 12 | Abrir **Sede**, marcar **Qualidade** e salvar (o mock simula outra pessoa incluindo Qualidade antes) | "Esta lista foi alterada" e **Recarregar e revisar**; recarregada, a lista já traz Qualidade marcada, e a nova tentativa grava | VINC 08.19 |
| 13 | Entrar com usuário sem nenhum setor ativo no mock e abrir **Hotéis** | "Nenhum setor ativo cadastrado" com **Adicionar setor** | VINC 08.15 |
| 14 | **Setores**: buscar um termo inexistente | "Nenhum setor encontrado" com **Limpar busca** | VINC 04.1.3 |
| 15 | Abrir um setor, retirar o cargo com ocupantes e salvar | "Não é possível retirar o cargo" com os ocupantes e só **Entendi** | VINC 08.41 |
| 16 | Ver a seleção do setor | Todos os cargos ativos do catálogo, com os do setor marcados, "X de Y selecionados" | VINC 08.29 |
| 17 | Entrar com usuário sem `canCreateJobTitle` | Sem **+ Adicionar cargo** | — |
| 18 | Com `admin`, **+ Adicionar cargo** e cadastrar um cargo com um perfil | Volta à seleção com o cargo marcado, "Cargo cadastrado e marcado. Salve para aplicar." e **Salvar alterações (1)** | VINC 08.34 |
| 19 | **Cargos**: abrir um cargo | "Cargo superior — {cargo}", bloco "Árvore de cargos", sem o próprio cargo nem os de baixo no seletor | VINC 05.2 |
| 20 | Escolher outro cargo e salvar | **Salvar alterações (1)**; "Alterações salvas"; a lista mostra o novo cargo superior | VINC 09 |
| 21 | Ciclo no cargo superior: não reproduzível no modo de mock, porque o seletor já esconde os cargos de baixo e o ciclo só acontece se outra pessoa mudar a árvore depois da carga. Coberto pelo teste automatizado T043, em `src/features/links/__tests__/link-job-title-parent.test.js`; registre assim na descrição do PR | Mensagem no campo; escolha mantida; salvar desabilitado | VINC 13.1 |
| 22 | Entrar com usuário só de leitura | Seleções sem barra, caixas desabilitadas, sem **Limpar seleção** e sem "+ Adicionar" | — |
| 23 | Entrar com usuário que edita os setores do tipo sem `structures.sectors.create` | Seleção editável, sem **+ Adicionar setor** | VINC 08.06 |

## 3. Roteiro no modo API (depois da SPEC-010)

Repita os passos 9, 11, 12, 15 e 20 com o `org-api` e o `users-api` locais e confira:

- convite pendente sem usuário ativo não bloqueia a retirada, e o complemento informa os convites que serão cancelados;
- com o `users-api` parado, a retirada recebe 503 e a tela mostra o aviso de erro de gravação, sem perder a seleção.

## 4. Verificação manual dos detalhes visuais

Confira contra os frames do `spec.md` a barra fixa sobre a área segura inferior (Android e iOS), o botão de contorno no fim da lista, o aviso "… cadastrado e marcado. Salve para aplicar." (VINC 08.13 e 08.34), a posição de **Limpar seleção** e o erro no campo do cargo superior. Registre o resultado na descrição do PR, sem prints.
