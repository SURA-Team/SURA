# Guia de validação: Vínculos — setores do tipo, cargos do setor e cargo superior

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-04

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
| 2 | Abrir **Hotéis**, marcar um setor e desmarcar outro | "X de Y selecionados" atualizado; barra fixa com **Cancelar** e **Salvar alterações (2)** | VINC 03.2 |
| 3 | **Limpar seleção** e salvar | "0 de Y"; erro de nenhum setor selecionado; nada enviado | — |
| 4 | Remarcar, salvar | **Esta troca vale para todo o tipo** com **Salvar troca** e **Voltar** | VINC 14 |
| 5 | **Salvar troca** | "Alterações salvas"; botão volta a **Salvar alterações** desabilitado | VINC 09.1 |
| 6 | Mudar uma marca e tocar em **Voltar** do cabeçalho | **Descartar alterações?** com **Sim, descartar** | VINC 10.1 |
| 7 | Retirar o setor marcado no mock com usuários ativos e salvar | Pop-up de bloqueio com as propriedades e os usuários ativos, **Ver colaboradores** e **Entendi**; lista sem mudança; nenhum convite citado como impedimento; **Ver colaboradores** abre Usuários filtrada pelo setor | VINC 12.1 |
| 8 | Simular versão alterada (fixture de conflito) e salvar | "Esta lista foi alterada" e **Recarregar e revisar** | VINC 11.1 |
| 9 | Marcar um setor e tocar em **+ Adicionar setor**; cadastrar um setor | Volta à seleção com os dois marcados e **Salvar alterações (2)**; nada gravado ainda | — |
| 10 | **Setores**: buscar um termo inexistente | "Nenhum setor encontrado" com **Limpar busca** | VINC 04.1.3 |
| 11 | Abrir um setor, retirar o cargo com ocupantes e salvar | "Não é possível retirar o cargo" com os ocupantes, **Ver colaboradores** e **Entendi**; **Ver colaboradores** abre Usuários filtrada pelo cargo | VINC 12.2 |
| 12 | **+ Adicionar cargo** e cadastrar um cargo com um perfil | Volta com o cargo marcado | — |
| 13 | **Cargos**: abrir um cargo | "Cargo superior — {cargo}", bloco "Árvore de cargos", sem o próprio cargo nem os de baixo no seletor | VINC 05.2 |
| 14 | Escolher outro cargo e salvar | **Salvar alterações (1)**; "Alterações salvas"; a lista mostra o novo cargo superior | VINC 09 |
| 15 | Simular ciclo (fixture) e salvar | Mensagem no campo; escolha mantida; salvar desabilitado | VINC 13.1 |
| 16 | Entrar com usuário só de leitura | Seleções sem barra, caixas desabilitadas, sem **Limpar seleção** e sem "+ Adicionar" | — |

## 3. Roteiro no modo API (depois da SPEC-010)

Repita os passos 5, 7, 8, 11 e 14 com o `org-api` e o `users-api` locais e confira:

- convite pendente sem usuário ativo não bloqueia a retirada, e o complemento informa os convites que serão cancelados;
- com o `users-api` parado, a retirada recebe 503 e a tela mostra o aviso de erro de gravação, sem perder a seleção.

## 4. Verificação manual dos detalhes visuais

Confira contra os frames do `spec.md` a barra fixa sobre a área segura inferior (Android e iOS), o botão de contorno no fim da lista, a posição de **Limpar seleção** e o erro no campo do cargo superior. Registre o resultado e os prints na descrição do PR.
