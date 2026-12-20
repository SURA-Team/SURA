---
tipo: adr
status: aprovado
identificador: ADR-038
decisao: aceito
area: arquitetura
atualizado_em: 2026-11-23
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - area/arquitetura
---

# ADR-038 — Monorepo do SURA

| Campo | Valor |
|---|---|
| Status | Aceito |
| Data | 2026-11-16 |
| Decisores | Tech Lead |

## Contexto

O SURA está dividido em três repositórios: `SURA-Team/SURA` (aplicação web, serviços `auth-api`, `files-api`, `org-api` e `users-api`, pacotes e infraestrutura, com branch padrão `dev`), `SURA-Team/sura-app` (aplicativo React Native) e `SURA-Team/docs-sura` (este acervo, com branch padrão `main`). Uma mesma entrega costuma gerar PRs em mais de um repositório, o que dificulta a leitura da revisão e a localização de cada parte.

O repositório `SURA` já é um monorepo. A reunião que definiu a adoção de Spec-Driven Development (ver o [ADR-039 — Spec-Driven Development com o Spec Kit](ADR-039-spec-driven-development-com-spec-kit.md)) apontou o monorepo como primeiro passo, para que o agente de IA tenha a spec, o contrato e o código no mesmo contexto.

## Decisão

1. **O `docs-sura` e o `sura-app` entram no repositório `SURA-Team/SURA`, com o histórico de commits preservado.** A decisão vale só para o SURA; outros projetos da empresa não são afetados.
2. **Estrutura:**
   - o `docs-sura` é fundido na raiz do `SURA`: `docs/`, `templates/`, `assets/` e `scripts/` mantêm os caminhos atuais, e os links relativos do acervo continuam válidos;
   - o `sura-app` vai para `apps/mobile/`;
   - o `docs/dev/` e o `docs/skills.md` do `SURA` ficam onde estão, já dentro do acervo, e o `AGENTS.md` da raiz os declara fora da fonte de verdade; a classificação do `docs/dev/` continua na TASK-DOC-028;
   - os arquivos que existem nos três repositórios (`AGENTS.md`, `CLAUDE.md`, `README.md`, `LICENSE`, `.gitignore`, `.gitattributes`, `skills-lock.json` e `.claude/`) são unidos em um só por raiz. Regras específicas de uma parte do código ficam em `AGENTS.md` da pasta correspondente.
3. **A branch padrão do monorepo é a `dev`.** A `main` fica para releases. Onde o [ADR-032 — Quem decide e como se aprova](ADR-032-quem-decide-e-como-se-aprova.md) diz que vale como decisão o que está em `docs/` na `main`, passa a valer o que está em `docs/` na `dev`. A regra de que a IA não altera `main` nem `dev` sem pedido explícito continua igual.
4. **Migração com congelamento.**
   - **Corte:** o time foi avisado em 2026-11-16. Até 2026-11-18, todos os PRs abertos nos três repositórios receberam merge ou foram fechados, exceto o PR deste ADR.
   - **Congelamento:** do aviso até o merge do PR da migração, [SURA-Team/SURA#130](https://github.com/SURA-Team/SURA/pull/130), nenhuma Task nova é iniciada. Os PRs que ainda estiverem abertos no `docs-sura` ou no `sura-app` quando a migração receber merge fecham sem merge e não são recriados no monorepo.
   - **PRs no `SURA`** seguem o fluxo normal durante o congelamento, porque o `SURA` é o destino da migração e não perde histórico nem branches.
   - **O que entrou durante o congelamento** fica valendo, porque recebeu merge antes da migração: a TASK-AUTH-044 ([SURA-Team/docs-sura#261](https://github.com/SURA-Team/docs-sura/pull/261)) e o ajuste da TASK-AUTH-021 ([SURA-Team/docs-sura#262](https://github.com/SURA-Team/docs-sura/pull/262)), com merge em 2026-11-19, e a tarefa da TASK-USER-009 criada no Suricato em 2026-11-17.
   - Depois da migração, o `docs-sura` e o `sura-app` são arquivados no GitHub, somente leitura, e as branches dos PRs fechados continuam consultáveis neles.
5. **Automações:** os workflows de CI e CD do `SURA` passam a filtrar por caminho, para que um PR só de documentação não rode a esteira dos serviços, e o workflow de sincronização com o Suricato passa a observar a `dev`.

## Consequências

- Uma entrega passa a ter um único PR com documento e código. A [seção 7 do Guia de execução de tasks](../../00-governanca/guia-de-execucao-de-tasks.md), sobre execução em repositório externo, deixa de se aplicar ao SURA.
- O [Fluxo de alteração do acervo](../../00-governanca/fluxo-de-alteracao-do-acervo.md), o [Guia de execução de tasks](../../00-governanca/guia-de-execucao-de-tasks.md), o `AGENTS.md`, o `CLAUDE.md` e o [Guia de tarefas no Suricato](../../00-governanca/guia-de-tarefas-no-suricato.md) precisam citar a `dev` e o repositório `SURA` no lugar da `main` e do `docs-sura`.
- A pasta `.obsidian/` fica na raiz do monorepo. A [Configuração do Obsidian](../../00-governanca/configuracao-do-obsidian.md) precisa excluir as pastas de código da indexação do vault.
- Links absolutos para arquivos do `docs-sura` e do `sura-app` no GitHub continuam abrindo os repositórios arquivados, mas não recebem atualizações.

## Alternativas consideradas

- **Criar um repositório novo e importar os três:** descartada porque troca as URLs e exige refazer o CI, os segredos e as integrações, sem ganho sobre usar o `SURA`, que já é um monorepo.
- **Copiar o estado atual sem histórico:** descartada porque perde autoria e `blame` dos documentos e do aplicativo.
- **Colocar o `docs-sura` em uma subpasta própria:** descartada porque quebra os links relativos que sobem até a raiz e exige ajustar o workflow do Suricato e o Obsidian.
- **Manter um repositório central de specs ligado aos demais por submódulo Git:** descartada porque mantém a divisão de PRs entre repositórios, que é o problema do contexto.

## Referências

- [ADR-032 — Quem decide e como se aprova](ADR-032-quem-decide-e-como-se-aprova.md)
- [ADR-039 — Spec-Driven Development com o Spec Kit](ADR-039-spec-driven-development-com-spec-kit.md)
- [Guia de execução de tasks](../../00-governanca/guia-de-execucao-de-tasks.md)
- [Fluxo de alteração do acervo](../../00-governanca/fluxo-de-alteracao-do-acervo.md)
