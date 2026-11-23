<!--
Relatório de impacto da sincronização
- Versão: 1.0.0 → 1.1.0 (MINOR: princípios novos e regras reescritas como DEVE e NÃO DEVE).
- Princípios reescritos com regra, motivo e verificação: I. Fonte de verdade; II. Contrato antes do código; III. Serviços donos dos próprios dados; IV. Segurança, autorização e LGPD; IX. Decisão que falta; X. Português do Brasil.
- Princípios novos: V. Auditoria, histórico e logs; VI. Testes e validação; VII. Telas e estados; VIII. Aplicativo e web.
- Governança: política de versão, forma de alteração e conferência na revisão do PR.
- Modelos afetados: .specify/templates/overrides/plan-template.md (contrato no PR da spec e do plano) e .specify/templates/overrides/tasks-template.md (teste por cenário de aceite).
- Pendências: nenhuma.
-->

# Constituição do SURA

Esta constituição traz as regras do SURA — Sistema Unificado Rede Andrade — que o Spec Kit confere em cada spec, plano e lista de tarefas. Cada princípio tem as regras (DEVE e NÃO DEVE), o motivo e a verificação. As regras vêm do [AGENTS.md](../../AGENTS.md) da raiz e dos ADRs, que continuam sendo a fonte: se esta constituição divergir deles, valem o `AGENTS.md` e o ADR, e a divergência é corrigida aqui.

A adoção do Spec Kit está no [ADR-039 — Spec-Driven Development com o Spec Kit](../../docs/02-arquitetura/adrs/ADR-039-spec-driven-development-com-spec-kit.md).

## Princípios

### I. Fonte de verdade

- A spec e o plano DEVEM se apoiar só no que está em `docs/` e em `specs/` na `dev` e nas respostas decididas na aba Decisões do Suricato, citadas pelo id.
- A spec e o plano NÃO DEVEM usar como fonte o conteúdo de branch, de PR aberto ou de PR fechado sem merge.
- A spec e o plano DEVEM citar pelo identificador (`FEAT-`, `RF-`, `RN-`, `ADR-`, contrato) o que já está decidido, sem copiar o conteúdo.

**Motivo:** uma decisão mora em um lugar só; cópias divergem com o tempo.

**Verificação:** cada regra, requisito ou decisão usada no plano aponta para um arquivo de `docs/` ou de `specs/` na `dev`, ou para um `DEC-…`.

### II. Contrato antes do código

- Quando a funcionalidade cria ou muda uma rota, um campo ou um evento, o contrato oficial em `docs/04-contratos/` DEVE ser alterado no PR da spec e do plano, antes do PR de implementação.
- A pasta `contracts/` da spec NÃO DEVE substituir o contrato oficial.
- O contrato DEVE seguir os ADRs de convenção: [ADR-010](../../docs/02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md) (`camelCase`), [ADR-011](../../docs/02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md) (validação HTTP 400), [ADR-012](../../docs/02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md) (`/api/v1`) e [ADR-019](../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) (respostas de autorização).
- Enquanto o serviço de que depende não existe, o consumidor DEVE usar os mocks gerados do contrato, conforme o [ADR-021](../../docs/02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md) e o [ADR-022](../../docs/02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md).

**Motivo:** com o contrato na `dev` antes do código, frontend e backend trabalham em paralelo, e os mocks já respondem como o serviço vai responder.

**Verificação:** o plano lista os arquivos de `docs/04-contratos/` alterados no mesmo PR, e nenhuma rota do plano fica sem contrato.

### III. Serviços donos dos próprios dados

- Cada serviço DEVE ser dono dos próprios dados e NÃO DEVE ler nem gravar no banco de outro serviço ([ADR-001](../../docs/02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md)); a integração acontece por API ou por contrato documentado.
- `packages/` NÃO DEVE receber regra de negócio de um serviço, acesso a banco de serviço nem dependência circular.
- O plano NÃO DEVE criar serviço que não esteja previsto no [HLD geral do SURA](../../docs/02-arquitetura/hld/hld-geral-sura.md) ou num ADR.

**Motivo:** cada serviço evolui e é implantado sem quebrar os outros.

**Verificação:** o plano não acessa o banco de outro serviço e não cria serviço sem previsão no HLD ou em ADR.

### IV. Segurança, autorização e LGPD

- A autorização DEVE seguir o [ADR-007](../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), e a chamada entre serviços, o [ADR-031](../../docs/02-arquitetura/adrs/ADR-031-autenticacao-entre-servicos-e-rotas-internas.md).
- A resposta pública NÃO DEVE expor detalhe técnico, e as mensagens de login e de recuperação de senha NÃO DEVEM revelar se a conta existe.
- Logs NÃO DEVEM conter senha, token completo, chave nem segredo, e segredos NÃO DEVEM ser versionados.
- Toda decisão que toca segurança, autenticação, permissões ou LGPD é de mão única e DEVE ter ADR, conforme o teste de mão única do `AGENTS.md`.

**Motivo:** o SURA trata dados pessoais de colaboradores e precisa cumprir a LGPD.

**Verificação:** o plano diz como cada operação é autorizada, com o escopo, e aponta o ADR de cada decisão de segurança.

### V. Auditoria, histórico e logs

- Eventos que a regra do módulo manda auditar DEVEM ser registrados conforme o [ADR-008](../../docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md).
- O histórico funcional mostrado ao usuário DEVE ficar separado da auditoria, conforme o [ADR-029](../../docs/02-arquitetura/adrs/ADR-029-historico-funcional-separado-da-auditoria.md).
- Os logs DEVEM ser JSON estruturado, e toda requisição entre serviços DEVE propagar o identificador de correlação.

**Motivo:** auditoria e histórico têm públicos, retenções e garantias diferentes, e a correlação é o que permite seguir um erro entre serviços.

**Verificação:** o plano diz o que é auditado, o que entra no histórico e como a correlação é propagada.

### VI. Testes e validação

- Cada cenário de aceite do `spec.md` DEVE ter ao menos um teste automatizado no `tasks.md`. Quando o cenário não puder ser automatizado, como um detalhe visual, a tarefa DEVE descrever a verificação manual, e o resultado DEVE ir na descrição do PR de implementação.
- Os serviços DEVEM manter a separação de testes `tests/unit`, `tests/contract` e `tests/integration`; o teste de contrato confere as respostas contra o contrato oficial.
- O PR de implementação DEVE cumprir a [Definição de Pronto](../../docs/00-governanca/definicoes-de-pronto-e-preparado.md): testes e CI verdes e contrato sincronizado com o código.
- A validação DEVE ser feita por um dev que não é o dono da spec, conferindo os testes contra os cenários de aceite.

**Motivo:** os cenários de aceite são o que a spec promete; sem teste para cada um, a revisão cruzada não tem o que conferir.

**Verificação:** o `/speckit-analyze` não encontra cenário de aceite sem tarefa de teste ou de verificação manual.

### VII. Telas e estados

- O `spec.md` DEVE registrar o comportamento de cada tela e os estados que se aplicam, entre os do [Guia para agentes de IA](../../docs/00-governanca/guia-para-agentes-de-ia.md): inicial, carregamento, vazio, preenchido, sucesso, erro, indisponível, sem permissão, confirmação e offline.
- O `spec.md` DEVE apontar o frame do Figma de cada tela e os componentes do Design System pelo nome, e NÃO DEVE copiar propriedades visuais. As telas podem ser consultadas pelo MCP do Figma no Claude.
- Tela, fluxo e layout são decididos pela UX/UI.

**Motivo:** o Figma e o Design System são a fonte das propriedades visuais, e estados esquecidos viram bug na entrega.

**Verificação:** cada tela da spec tem link de frame e a lista de estados que se aplicam.

### VIII. Aplicativo e web

- `apps/mobile/` e `apps/web/` NÃO DEVEM conter regra de negócio do backend e DEVEM consumir as APIs pelos contratos.
- O trabalho em `apps/mobile/` DEVE seguir o [`apps/mobile/AGENTS.md`](../../apps/mobile/AGENTS.md), inclusive a documentação versionada do Expo.

**Motivo:** a regra de negócio mora no backend, para o aplicativo e a web se comportarem igual.

**Verificação:** o plano não reimplementa no cliente uma regra que o contrato atribui ao servidor.

### IX. Decisão que falta

- Lacuna NÃO DEVE ser preenchida por suposição. O plano NÃO DEVE seguir para as tarefas com `[NEEDS CLARIFICATION]` em aberto.
- Na funcionalidade nova, as decisões técnicas DEVEM ficar no `plan.md`, escrito pelo Tech Lead (item 4 do ADR-039). Escopo e prioridade DEVEM ir à aba Decisões do Suricato, e tela, fluxo e layout, à UX/UI, conforme o [ADR-032](../../docs/02-arquitetura/adrs/ADR-032-quem-decide-e-como-se-aprova.md).
- Decisão de mão única DEVE virar ADR em `docs/02-arquitetura/adrs/`.

**Motivo:** decisão inventada pelo agente parece regra e passa despercebida na revisão.

**Verificação:** não há `[NEEDS CLARIFICATION]` no plano, e cada decisão de mão única tem ADR.

### X. Português do Brasil

- Spec, plano, tarefas, código, comentários, logs, commits e PRs DEVEM ser escritos em português do Brasil.

**Motivo:** a equipe ainda não tem inglês técnico avançado.

**Verificação:** os arquivos da spec estão em português do Brasil.

## Papéis no ciclo da spec

Quem escreve cada arquivo está no item 4 do ADR-039: o `spec.md` é do PO, com a UX/UI para tela, fluxo e layout; o `plan.md` é do Tech Lead; o `tasks.md` e o código são do dev dono da spec; a validação é de outro dev, por revisão cruzada.

## Governança

- **Alteração:** esta constituição muda por PR, com 1 aprovação de quem não é o autor, como qualquer documento. Uma regra nova entra primeiro no `AGENTS.md` ou num ADR, e aqui entra a regra correspondente, com motivo e verificação. O `/speckit-constitution` pode ser usado para redigir a alteração, dentro desse PR.
- **Versão:** MAJOR quando um princípio é retirado ou redefinido de forma incompatível; MINOR quando um princípio ou uma seção é acrescentado ou ampliado; PATCH quando só o texto é esclarecido. Cada alteração atualiza o relatório de impacto no topo e a linha de versão.
- **Conferência:** quem revisa o PR da spec e do plano confere a seção "Verificação da constituição" do `plan.md`. O `/speckit-analyze` roda antes do `/speckit-implement`, e uma violação de regra DEVE desta constituição é corrigida na spec, no plano ou nas tarefas antes da implementação.

**Versão**: 1.1.0 | **Ratificada em**: 2026-11-23 | **Última alteração**: 2026-11-23
