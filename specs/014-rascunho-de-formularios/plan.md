# Plano de implementação: Rascunho dos formulários

**Branch da spec**: `feat/SPEC-014-rascunho-de-formularios` | **Data**: 2026-12-10 | **Spec**: [spec.md](spec.md)

**Entrada**: especificação da funcionalidade em `specs/014-rascunho-de-formularios/spec.md` (passada da UX/UI e PO no commit `3eb6008e`; frame ARQ 14.03 acrescentado em `c35faee5`)

**Observação**: este arquivo é do Tech Lead (ADR-039, item 4): as decisões técnicas da funcionalidade ficam aqui. Uma dúvida do dev durante a implementação indica que o plano precisa de ajuste. Plano feito no modo direto: as decisões técnicas de mão dupla que faltavam foram aplicadas com a recomendação e estão marcadas como "Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10)".

> **Parecer de LGPD (FR-013):** o parecer do Jurídico (PENDENTE, DOC-056 q5) não bloqueia o código do mecanismo, e sim a ligação dele a um cadastro real (DEC-104 q1). Até lá, nenhum tipo de cadastro fica ligado na configuração (D12). Prazo menor, nenhuma cópia de arquivo ou menos cadastros mudam só a configuração; outra exigência, como cifra própria, muda o `spec.md` e este plano antes de ligar o primeiro cadastro.

## Resumo

O aplicativo ganha um mecanismo único de rascunho para os cinco cadastros (propriedade, setor, cargo, envio de arquivo e convite de colaborador), sem tela própria e sem contrato. O mecanismo é um gancho React (`useFormDraft`) sobre um armazenamento local:

- os valores dos campos ficam no armazenamento seguro do Expo (`expo-secure-store`, Keychain e Keystore), numa chave por usuário e por tipo de cadastro (T13);
- a cópia da foto ou dos arquivos escolhidos fica no diretório de cache privado do app (`expo-file-system`, `Paths.cache`), fora do backup do aparelho;
- o rascunho vence 7 dias depois da última alteração e é apagado ao concluir o cadastro no servidor, no logout, na expiração da sessão, na troca de usuário e na reinstalação (FR-009, FR-010, FR-016 e T13);
- o gancho expõe o estado que cada formulário desenha: aviso "Continuar de onde parou?", selo "Rascunho salvo", aviso flutuante "O rascunho anterior foi descartado." (DEC-071 q1), aviso do arquivo que sumiu do aparelho (DEC-071 q2; DEC-103 q1), falha ao guardar (PROP 14.09) e falha só na cópia do arquivo (FR-019).

Ligar o gancho em cada formulário, desenhar o aviso e o selo e trocar o "Cancelar" de cada cadastro ficam para depois do merge desta spec (fora do escopo da spec; DEC-095 e DEC-099). Esta spec prova o comportamento com um formulário de teste.

## Contexto técnico

**Linguagem e versão**: JavaScript (React 19.3, React Native 0.88, Expo SDK 58), em `apps/mobile`. Sem TypeScript novo.

**Dependências principais**: `expo-secure-store` (~58.0.2), `expo-file-system` (~58.0.11, API de classes `File`, `Directory` e `Paths`), `expo-crypto` (~58.0.7, `randomUUID` para o nome da cópia) e `react-native` (`AppState`, `Platform`). **Nenhuma dependência nova.** Antes do código, ler a documentação versionada do Expo 58 de `expo-secure-store` e `expo-file-system` (regra de `apps/mobile/AGENTS.md`).

**Armazenamento**: só no aparelho (FR-001). Valores em SecureStore (nativo) ou `sessionStorage` (web); cópias de arquivo em `Paths.cache/sura-drafts/`. Formato no [modelo de dados](data-model.md).

**Testes**: Jest com `jest-expo` e `react-test-renderer`, como no restante do app, com `expo-secure-store` e `expo-file-system` simulados (padrão de `services/__tests__/device-unlock-and-renewal.test.js`). Unitários das regras puras, do armazenamento, da limpeza e do gancho; testes de componente com um formulário de teste para os cenários de aceite. Sem testes de contrato nem de integração de backend: não há rota nem serviço (ver "Verificação da constituição", princípio VI).

**Plataforma alvo**: Android e iOS; na web, só os campos, sem cópia de arquivo (D3).

**Partes afetadas**: só `apps/mobile`:

- `src/services/drafts/` (novo): armazenamento, cópia de arquivo, regras de validade e limpeza;
- `src/features/drafts/` (novo): gancho `useFormDraft`, tipos de cadastro e textos;
- `src/providers/AuthProvider.jsx`, `src/services/auth/session-resume.js` e `src/services/storage/install-marker.js`: limpeza no fim da sessão, na troca de usuário e na reinstalação;
- `apps/mobile/docs/`: `architecture.md`, `security-and-data.md`, `testing.md` e `product-status.md`.

Nenhuma alteração em `docs/04-contratos/`, `services/`, `packages/` ou `infra/`.

**Metas de desempenho**: gravar os campos ao sair de um campo em menos de 100 ms no aparelho de referência, sem travar a digitação (gravação assíncrona, a última gravação vence); ler o rascunho ao abrir o cadastro em menos de 300 ms, com o estado de carregamento do PROP 14.02 enquanto isso; a cópia de arquivo roda em segundo plano e não bloqueia o formulário.

**Restrições**:

- LGPD: o rascunho guarda dados pessoais (contato da propriedade; e-mail e data de admissão do convidado) e cópias de arquivos; nenhum cadastro é ligado antes do parecer (FR-013, D12);
- nenhum valor do rascunho vai para log, analytics ou relatório de erro (princípio IV);
- o rascunho não valida nada do servidor (FR-014): guarda os valores como estão;
- funciona sem conexão (PROP 14.10).

**Escala e escopo**: no máximo 5 rascunhos por usuário (um por tipo, FR-004) e um usuário com rascunho por aparelho de cada vez (T13). O envio de arquivo aceita vários arquivos (FR-005; FR-003 da SPEC-001); o tamanho de cada um segue o limite do Serviço de Arquivos.

## Verificação da constituição

*Conferida antes da pesquisa e de novo depois do desenho da Fase 1: passa, sem violações a justificar.*

| Princípio | Situação |
| --- | --- |
| I. Spec primeiro | Passa. `spec.md` na branch, sem detalhe de implementação; este plano antes do código; as decisões técnicas ficam aqui. |
| II. Contrato primeiro | Passa. Não há rota, campo nem evento novo: o rascunho é local (FR-001). Nenhum contrato muda; a pasta `contracts/` desta spec descreve só a interface interna do gancho. |
| III. Dados por serviço | Não se aplica: nenhum serviço nem banco. Nada é replicado de outro serviço. |
| IV. Segurança e LGPD | Passa. Nenhum cadastro guarda rascunho antes do parecer: a configuração começa sem tipo ligado (D12, DEC-104 q1). Valores no armazenamento seguro do Expo (T13), cópias no cache privado e fora do backup, chave por usuário, apagamento no logout, na expiração da sessão, na troca de usuário, na reinstalação e na validade. Nenhum token, senha ou valor do rascunho em log. O tratamento dos dados é o que o parecer jurídico avalia (FR-013). |
| V. Auditoria e observabilidade | Não se aplica: nada chega ao servidor. Falhas do rascunho não são registradas com conteúdo. |
| VI. Testes em camadas | Passa. Unitários (regras, armazenamento, limpeza, gancho) e de componente para cada cenário de aceite. Sem `tests/contract` nem `tests/integration` porque não há resposta HTTP nem banco nesta spec. |
| VII. Telas e estados | Passa. O gancho expõe todos os estados da tabela "Estados da interface" da spec; os frames do Figma são conferidos por história (tarefas de conferência). O desenho do aviso e do selo fica com as specs de cada módulo. |
| VIII. Cliente sem regra de negócio | Passa. O rascunho guarda valores, não valida nem decide nada do servidor (FR-014); a validação do cadastro continua no envio. |
| IX. Simplicidade | Passa. Nenhuma dependência nova, nenhum serviço; um gancho e um módulo de armazenamento. Sem tarefa em segundo plano (D4). |

## Contratos e decisões do acervo

- **Contratos**: nenhum alterado. O rascunho fica no aparelho (seção 4.5 da [Especificação de UX/UI — Estrutura Organizacional](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md); FR-001). A interface interna do gancho está em [contracts/use-form-draft.md](contracts/use-form-draft.md).
- **ADRs seguidos**: [ADR-005 — Ciclo de vida dos tokens e sessões](../../docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) (quando a sessão termina; o rascunho acompanha o fim dela) e [ADR-015 — Fotos pelo Serviço de Arquivos](../../docs/02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md) (a foto restaurada segue o envio de sempre). Nenhum ADR novo: o armazenamento local foi decidido na TASK-DOC-056, e a T13 (mapa G2, seção 9) é de mão dupla.
- **Decisões do Suricato aplicadas** ([aba Decisões](https://suricatotask.lovable.app/decisoes)): DEC-071 q1 (o aviso "O rascunho anterior foi descartado." vira requisito) e q2 (arquivo que sumiu do aparelho: os outros campos voltam, o campo do arquivo fica vazio e aparece o aviso "O arquivo escolhido antes não está mais no aparelho. Escolha de novo.", texto como proposta); DEC-074 q4 (o autocadastro da SPEC-017 não tem rascunho, FR-015). A DEC-071 está no `spec.md` (FR-017 e FR-018). DEC-103 q1 a q6, decidida em 2026-12-11: caso parcial dos arquivos e selo (FR-003 e FR-018; D8 e D11), falha só na cópia (FR-019; D9), fechamento dos avisos (FR-020), selo do PROP 14.04 (vale o FR-003) e aviso na web (D3). DEC-104 q1: o código do mecanismo não espera o parecer, e nenhum cadastro é ligado antes dele (FR-013; D12). DEC-095 q1 e DEC-099 q1 e q2: quando e onde o rascunho é ligado a cada cadastro (ver "Riscos e coordenação com outras specs").
- **Decisão do Tech Lead aplicada**: T13 do mapa G2 (seção 9, 2026-12-09): apaga no logout, na expiração da sessão e na troca de usuário; chave por usuário; armazenamento seguro do Expo; falha ao guardar o arquivo não perde os campos.

### Decisões técnicas desta spec

Detalhes e alternativas na [pesquisa](research.md).

- **D1 — Valores em SecureStore, em partes, com índice.** Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10): os valores do rascunho são um JSON gravado no SecureStore com `WHEN_UNLOCKED_THIS_DEVICE_ONLY`, dividido em partes de até 2.000 bytes (o SecureStore avisa acima de 2.048 bytes por valor), nas chaves `sura.draft.<userId>.<tipo>.<n>`; uma chave de índice (`sura.drafts.index`) lista os rascunhos existentes, porque o SecureStore não enumera chaves. Motivo: cumpre a T13 sem dependência nova e sem cifra própria. Como desfazer: trocar o módulo `draft-store` por outro armazenamento (por exemplo, arquivo cifrado) mantendo a interface; os rascunhos antigos vencem em 7 dias.
- **D2 — Cópias no cache privado.** Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10): a cópia da foto e dos arquivos vai para `Paths.cache/sura-drafts/<userId>/<tipo>/`, com nome gerado (`randomUUID`) e a extensão original; o nome original fica só nos metadados do rascunho. Motivo: o cache fica fora do backup automático do Android e do iCloud, e, se o sistema o limpar por falta de espaço, o caso já está coberto pelo aviso da DEC-071 q2. Arquivo grande não cabe no SecureStore. Como desfazer: mudar a pasta para `Paths.document` com exclusão de backup no `app.json`.
- **D3 — Na web, só os campos.** Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10): na web, os valores ficam no `sessionStorage` (como a sessão, em `token-storage.js`) e nenhuma cópia de arquivo é guardada; o rascunho guarda só os metadados do arquivo escolhido, com `localUri` nulo, para saber, ao restaurar, que havia arquivo e mostrar o aviso da DEC-071 q2 (DEC-103 q6). Não copiar na web não é falha e não liga `fileSaveFailed`. Motivo: a web não tem armazenamento seguro de arquivo sem dependência nova, e a versão web ainda espera revisão de segurança (`apps/mobile/docs/security-and-data.md`). Como desfazer: `draft-files.web.js` com IndexedDB.
- **D4 — Varredura dos vencidos na abertura e na volta ao app.** Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10): os rascunhos vencidos são apagados ao abrir o app, quando ele volta ao primeiro plano (`AppState` `active`) e ao abrir o cadastro. Sem tarefa em segundo plano. Motivo: o app fechado não roda código sem dependência nova (`expo-background-task`), e o rascunho vencido nunca é oferecido. Consequência: com o app sem abrir, os dados vencidos continuam no aparelho, protegidos pelo armazenamento seguro, até a próxima abertura; vai à Bianca como ajuste do FR-011 e entra no pedido de parecer. Como desfazer: acrescentar a tarefa em segundo plano.
- **D5 — Quando a sessão "termina" para o rascunho.** Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10), detalhando a T13: todos os rascunhos do aparelho são apagados no `signOut`, no HTTP 401 depois da renovação (`setSessionEndedHandler`), na renovação recusada pelo servidor na retomada, na sessão restrita descartada sem a senha temporária e na reinstalação (`ensureFreshInstallState`). No login, os rascunhos de outro usuário são apagados (troca de usuário). Desbloqueio cancelado, aparelho sem conexão e falha de rede na renovação **não** apagam: a sessão não terminou, e os tokens continuam no aparelho. Motivo: o rascunho acompanha a sessão, como os tokens. Como desfazer: remover as chamadas de limpeza do `AuthProvider`.
- **D6 — Só o mecanismo, com os textos num lugar só.** Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10): a spec entrega o gancho e o armazenamento, sem componente visual (fora do escopo da spec e da TASK-ORG-064). Os textos que o mecanismo provoca (título do aviso, aviso de descartado, aviso do arquivo que sumiu) ficam em `features/drafts/draft-messages.js`, para os cinco cadastros usarem os mesmos (SC-005). Os textos marcados como proposta na nota da página do Figma ficam marcados como proposta no código. Como desfazer: mover os textos para cada formulário.
- **D7 — O que conta como "começar a preencher".** Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10): com o aviso aberto, a primeira mudança que deixa um campo com valor (texto não vazio, opção escolhida ou arquivo escolhido) descarta o rascunho anterior e as cópias dele, fecha o aviso e liga o aviso flutuante "O rascunho anterior foi descartado." (DEC-071 q1). Tocar num campo sem escrever não descarta (cenário 1.2). Motivo: é o que o FR-007 e o PROP 14.04 descrevem; esperar a saída do campo deixaria o aviso aberto com o campo já preenchido. Como desfazer: trocar o gatilho para a saída do campo.
- **D8 — Arquivos que sumiram em parte.** Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10): ao restaurar, cada cópia é conferida; as que existem voltam, as que sumiram saem do rascunho, e o aviso da DEC-071 q2 aparece se faltar ao menos uma, com o número dos que sumiram quando outros voltaram (DEC-103 q1). Motivo: no envio de vários arquivos, perder um não deve apagar os outros. Como desfazer: tratar a falta de um como falta de todos.
- **D9 — Falha ao guardar.** Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10): se a gravação dos valores falhar, o formulário segue com os valores em memória, o estado `saveFailed` liga o aviso do PROP 14.09 e a próxima saída de campo tenta de novo. Se só a cópia do arquivo falhar (por exemplo, sem espaço), os valores dos campos continuam guardados, o arquivo fica escolhido em memória para o envio, o selo continua e aparece a faixa do PROP 14.09 com o texto próprio do FR-019 (estado `fileSaveFailed`; T13; DEC-103 q3; ver R9 da pesquisa). A saída de campo seguinte tenta a cópia de novo, e a faixa some só quando a cópia dá certo ou o arquivo sai do campo: gravar outro campo não basta (FR-020). Como desfazer: esconder o aviso e só tentar de novo.
- **D10 — Contagem da validade.** Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10): o rascunho guarda `updatedAt` (relógio do aparelho, em milissegundos) a cada gravação; vence quando `agora - updatedAt` passa de `validityDays` × 24 horas (7 dias, D12), ou quando `updatedAt` está mais de 24 horas no futuro (relógio adiantado e depois corrigido). Como desfazer: ficar só com a primeira condição.
- **D11 — Selo depois de restaurar.** Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10): ao aceitar o aviso, o estado `savedBadgeVisible` fica ligado, como desenha o PROP 14.03; enquanto o aviso está aberto com o formulário vazio, fica desligado (FR-003). Exceção: no tipo `fileUpload`, se um ou mais arquivos sumiram, o selo fica desligado ao restaurar e liga na próxima gravação, como desenha o ARQ 14.02 (FR-018; DEC-103 q2). Como desfazer: ligar o selo só na próxima saída de campo.
- **D12 — Configuração num lugar só.** Decisão (2026-12-13, DEC-104 q1): `services/drafts/draft-config.js` exporta `DRAFT_CONFIG`, um objeto congelado com `validityDays` (7), `keepFileCopies` (`true`) e `enabledFormTypes` (lista vazia). Com o tipo fora de `enabledFormTypes`, o gancho fica inerte, como sem usuário: não lê, não grava e não mostra aviso nem selo. Com `keepFileCopies` em `false`, vale no celular o que a D3 faz na web: só os metadados, sem cópia, e o aviso do FR-018 ao restaurar. A limpeza e a varredura rodam sempre, com qualquer configuração. O rodapé do aviso usa `validityDays`. Quem liga um cadastro acrescenta o tipo à lista, com o parecer registrado. Motivo: o parecer pode mudar o prazo, a cópia ou os cadastros, e a lista vazia garante no código que nada é guardado antes dele. É uma constante do aplicativo, sem tela nem configuração do servidor (princípio IX). Como desfazer: fixar os valores nas regras e tirar a lista.

## Estrutura do projeto

### Documentação (desta funcionalidade)

```text
specs/014-rascunho-de-formularios/
├── spec.md              # Especificação (passada da UX/UI e PO, 3eb6008e)
├── plan.md              # Este arquivo
├── research.md          # Fase 0: pesquisa e decisões
├── data-model.md        # Fase 1: rascunho, índice e cópia de arquivo
├── quickstart.md        # Fase 1: como validar
├── contracts/
│   └── use-form-draft.md  # Interface interna do gancho (não é contrato de API)
├── checklists/
│   └── requirements.md
└── tasks.md             # Fase 2 (comando /speckit-tasks)
```

### Código-fonte (raiz do repositório)

```text
apps/mobile/src/
├── services/
│   ├── drafts/
│   │   ├── draft-config.js        # prazo, cópia de arquivos e tipos ligados (D12)
│   │   ├── draft-policy.js        # regras puras: chave, validade (D10), valor vazio, partes (D1)
│   │   ├── draft-store.js         # SecureStore em partes + índice (D1), nativo
│   │   ├── draft-store.web.js     # sessionStorage (D3)
│   │   ├── draft-files.js         # cópia, conferência e remoção em Paths.cache (D2)
│   │   ├── draft-files.web.js     # sem cópia (D3)
│   │   └── draft-cleanup.js       # apagar todos, apagar os de outro usuário, varrer vencidos (D4, D5)
│   ├── auth/session-resume.js     # sinaliza a sessão encerrada pela renovação recusada (D5)
│   ├── storage/install-marker.js  # reinstalação apaga os rascunhos (D5)
│   └── __tests__/                 # draft-policy, draft-store(.web), draft-files(.web), draft-sweep, auth-draft-cleanup, fresh-install-drafts
├── features/
│   └── drafts/
│       ├── draft-form-types.js    # os cinco tipos (FR-004, FR-015)
│       ├── draft-messages.js      # textos (D6; DEC-071)
│       ├── useFormDraft.js        # o gancho
│       ├── __fixtures__/          # DraftTestForm (formulário de teste)
│       └── __tests__/             # draft-save, draft-resume, draft-missing-file, draft-cancel, draft-states, draft-discard, draft-submit, draft-expiry, draft-form-types e no-draft-screens
└── providers/AuthProvider.jsx     # limpeza no fim da sessão e na troca de usuário; varredura na volta ao app
```

**Decisão de estrutura**: o armazenamento fica em `services/drafts/`, ao lado de `services/storage/`, com a divisão entre nativo e web pelo sufixo `.web.js`, como em `services/files/local-file.js`. O gancho e os textos ficam em `features/drafts/`, porque servem a formulários de três módulos. As regras puras ficam separadas para os testes unitários.

### Ordem de implementação sugerida

1. Configuração, regras puras e tipos (`draft-config`, `draft-policy`, `draft-form-types`, `draft-messages`).
2. Armazenamento e cópias (`draft-store`, `draft-files`), com os testes.
3. Gancho `useFormDraft` e formulário de teste (histórias 1 e 2).
4. Validade e varredura (história 3).
5. Limpeza na sessão e na reinstalação (`draft-cleanup`, `AuthProvider`, `session-resume`, `install-marker`).
6. Documentação do app e conferência dos frames.

### Riscos e coordenação com outras specs

- **Quem liga o gancho**: nenhuma spec atual. No envio de arquivo, uma spec de continuação da SPEC-001, aberta depois do merge desta spec e do parecer do Jurídico (DEC-095 q1). Nos cadastros de propriedade, setor e cargo e no convite, o rascunho saiu das SPEC-005, 006, 007 e 015 e só volta depois do merge desta, com o parecer (DEC-099 q1); até lá, "Cancelar" sai sem guardar rascunho (DEC-099 q2). Nenhum contrato em comum.
- **SPEC-017 (autocadastro)**: sem rascunho (FR-015; DEC-074 q4). `draft-form-types.js` não tem o tipo do autocadastro, e um teste garante isso.
- **`AuthProvider.jsx`**: outras specs do app que mexem na sessão (por exemplo, a 016, reativação com senha temporária) podem conflitar no mesmo arquivo; as mudanças daqui são chamadas pontuais, fáceis de juntar.
- **SecureStore com várias chaves**: a gravação em partes não é atômica; o índice só é atualizado depois das partes, e uma leitura com parte faltando ou JSON inválido trata o rascunho como inexistente e o apaga.

### Ajustes do `spec.md` levados à PO e à UX/UI (análise de 2026-12-10)

O `/speckit-analyze` não achou violação da constituição. Os pontos abaixo são do `spec.md` e não bloqueiam as tarefas, que já os tratam. Os sete foram aplicados no `spec.md` (FR-017, FR-018, FR-016, FR-011, Premissas, FR-003 e Referências):

1. Acrescentar o FR do aviso "O rascunho anterior foi descartado." (DEC-071 q1) e tirar a nota "Frame sem requisito" do PROP 14.04.
2. Acrescentar o FR e o cenário do arquivo que sumiu do aparelho (DEC-071 q2), citar os frames PROP 14.11 e ARQ 14.02, que já estão na página, e tirar a nota "Telas a desenhar".
3. Ampliar o FR-016 e o cenário 2.4 com a expiração da sessão e a troca de usuário, e citar a chave por usuário (T13).
4. Ajustar o FR-011: o apagamento depois da validade acontece na próxima abertura do app (D4).
5. Registrar como premissa que, na web, o rascunho guarda só os campos, sem cópia de arquivo (D3).
6. Registrar que o selo aparece no rascunho restaurado, como no PROP 14.03 e no PROP 14.11 (D11).
7. Informar nas Referências que a SPEC-015 e as specs de Estrutura Organizacional e de Arquivos ligam o mecanismo depois do merge desta.

## Acompanhamento de complexidade

Sem violações da constituição a justificar.
