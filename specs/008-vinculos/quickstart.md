# Guia de validação: Vínculos — setores do tipo, cargos do setor e cargo superior

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-04, revista em 2026-12-07 (DEC-045)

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

Resultado esperado: tudo verde, incluindo os testes de `src/features/links/__tests__/` com as tabelas das seções 1 a 5A de [contracts/regras-do-aplicativo.md](contracts/regras-do-aplicativo.md), e os testes do cadastro de setor e de cargo com o parâmetro `origin=links`.

Não há mudança no `org-api`; a suíte dele não precisa rodar por esta spec.

## 2. Roteiro no aplicativo (modo de mock)

Entre com um usuário `admin` do mock e abra **Vínculos**.

| # | Passo | Resultado esperado | Frame |
| --- | --- | --- | --- |
| 1 | **Propriedades** | Sede e Hotéis com "N setores" e "Pode editar", sem quantidade de propriedades | VINC 03.1 |
| 2 | Abrir **Hotéis** | Só os setores do tipo, todos marcados, "Y de Y selecionados"; **+ Adicionar setor** no fim da lista | VINC 03.2 |
| 3 | Tocar em **+ Adicionar setor** | "Adicionar setor" / "Escolha setores já cadastrados para o tipo Hotéis."; os setores do tipo marcados, esmaecidos e "· já vinculado"; "0 novos selecionados"; "Mostrando 8 de N setores" e **Mostrar mais 8**; **Adicionar** desabilitado | VINC 15 |
| 4 | Escolher **Qualidade**, buscar "zzz", limpar a busca, **Mostrar mais 8** e escolher **Tecnologia** | "Nenhum resultado" com a orientação durante a busca; a escolha de Qualidade se mantém; "2 novos selecionados" e **Adicionar 2 setores** | VINC 15 |
| 5 | Escolher mais um e tocar em **Cancelar** | **Descartar alterações?**; **Continuar editando** mantém a escolha (DEC-046 q2) | VINC 10.1 |
| 6 | Desfazer a escolha extra e tocar em **Adicionar 2 setores** | Volta à seleção com Qualidade e Tecnologia acrescentadas e marcadas; "Y+2 de Y+2 selecionados"; **Salvar alterações (2)**; nada gravado ainda | VINC 03.2 |
| 7 | **Limpar seleção** e salvar | "0 de Y+2"; erro de nenhum setor selecionado; nada enviado | — |
| 8 | Remarcar, salvar | **Esta troca vale para todo o tipo** com **Salvar troca** e **Voltar** | VINC 14 |
| 9 | **Salvar troca** | "Alterações salvas"; botão volta a **Salvar alterações** desabilitado | VINC 09.1 |
| 10 | Mudar uma marca e tocar em **Voltar** do cabeçalho | **Descartar alterações?** com **Sim, descartar** | VINC 10.1 |
| 11 | Retirar o setor marcado no mock com usuários ativos e salvar | Pop-up de bloqueio com as propriedades e os usuários ativos, **Ver colaboradores** e **Entendi**; lista sem mudança; nenhum convite citado como impedimento; **Ver colaboradores** abre Usuários filtrada pelo setor | VINC 12.1 |
| 12 | Abrir **Sede**, acrescentar **Qualidade** pela lista completa e salvar (o mock simula outra pessoa incluindo Qualidade antes) | "Esta lista foi alterada" e **Recarregar e revisar**; recarregada, a lista já traz Qualidade, e a nova tentativa grava | VINC 11.1 |
| 13 | Em **Hotéis**, **+ Adicionar setor** → **+ Cadastrar novo setor**; cadastrar um setor | Volta à lista completa com o setor novo escolhido e "1 novo selecionado"; **Adicionar 1 setor** volta à seleção com ele marcado e **Salvar alterações (1)**; nada gravado ainda | VINC 15 |
| 14 | **Setores**: buscar um termo inexistente | "Nenhum setor encontrado" com **Limpar busca** | VINC 04.1.3 |
| 15 | Abrir um setor, retirar o cargo com ocupantes e salvar | "Não é possível retirar o cargo" com os ocupantes, **Ver colaboradores** e **Entendi**; **Ver colaboradores** abre Usuários filtrada pelo cargo | VINC 12.2 |
| 16 | **+ Adicionar cargo** | "Adicionar cargo" / "Escolha cargos já cadastrados para vincular ao setor {setor}."; os cargos do setor "· já vinculado" | VINC 16 |
| 17 | Buscar "Camareiro" | "Nenhum resultado" / "Nenhum cargo encontrado para "Camareiro". Confira a escrita ou cadastre um novo cargo."; **+ Cadastrar novo cargo** | VINC 16.1 |
| 18 | **+ Cadastrar novo cargo** e cadastrar um cargo com um perfil; depois **Adicionar 1 cargo** | Volta à lista completa com o cargo escolhido; depois, à seleção com o cargo marcado | VINC 16 |
| 19 | **Cargos**: abrir um cargo | "Cargo superior — {cargo}", bloco "Árvore de cargos", sem o próprio cargo nem os de baixo no seletor | VINC 05.2 |
| 20 | Escolher outro cargo e salvar | **Salvar alterações (1)**; "Alterações salvas"; a lista mostra o novo cargo superior | VINC 09 |
| 21 | Ciclo no cargo superior: não reproduzível no modo de mock, porque o seletor já esconde os cargos de baixo e o ciclo só acontece se outra pessoa mudar a árvore depois da carga. Coberto pelo teste automatizado T043, em `src/features/links/__tests__/link-job-title-parent.test.js`; registre assim na descrição do PR | Mensagem no campo; escolha mantida; salvar desabilitado | VINC 13.1 |
| 22 | Entrar com usuário só de leitura | Seleções sem barra, caixas desabilitadas, sem **Limpar seleção** e sem "+ Adicionar" | — |
| 23 | Entrar com usuário que edita os setores do tipo sem `structures.sectors.create` | **+ Adicionar setor** abre a lista completa, sem **+ Cadastrar novo setor** | VINC 15 |

Os textos dos estados vazios, a paginação da lista completa e o descarte do passo 5 seguem as recomendações da [DEC-046](https://suricatotask.lovable.app/decisoes), ainda sem resposta da UX/UI; confira-os de novo depois dela.

## 3. Roteiro no modo API (depois da SPEC-010)

Repita os passos 9, 11, 12, 15 e 20 com o `org-api` e o `users-api` locais e confira:

- convite pendente sem usuário ativo não bloqueia a retirada, e o complemento informa os convites que serão cancelados;
- com o `users-api` parado, a retirada recebe 503 e a tela mostra o aviso de erro de gravação, sem perder a seleção.

## 4. Verificação manual dos detalhes visuais

Confira contra os frames do `spec.md` a barra fixa sobre a área segura inferior (Android e iOS), o botão de contorno no fim da lista, as linhas "· já vinculado" esmaecidas da lista completa (VINC 15 e 16), a posição de **Limpar seleção** e o erro no campo do cargo superior. Registre o resultado na descrição do PR, sem prints.
