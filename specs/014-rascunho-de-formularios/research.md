# Pesquisa: Rascunho dos formulários

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-10

Não havia `NEEDS CLARIFICATION` no contexto técnico. As perguntas abaixo saíram dos casos de borda da spec, da T13 do mapa G2 (seção 9) e da DEC-071. As decisões D1 a D12 estão no plano; aqui ficam o motivo e as alternativas.

## R1 — Onde guardar os valores dos campos (D1)

- **Decisão**: SecureStore (`expo-secure-store`), com `WHEN_UNLOCKED_THIS_DEVICE_ONLY`, o JSON dividido em partes de até 2.000 bytes e um índice dos rascunhos.
- **Motivo**: a T13 pede o armazenamento seguro do Expo. O SecureStore cifra com o Keychain (iOS) e o Keystore (Android) e já é usado pela sessão (`services/storage/token-storage.js`), com exclusão do backup do Android ligada pelo plugin. A documentação do SecureStore avisa que valores acima de 2.048 bytes podem falhar; o rascunho do cadastro de propriedade (nome, CNPJ, endereço, contato e descrição da foto) pode passar disso. O SecureStore não lista as chaves, por isso o índice.
- **Alternativas descartadas**:
  - `AsyncStorage`: não cifra e é dependência nova;
  - arquivo cifrado com chave no SecureStore: exige biblioteca de cifra (o `expo-crypto` não cifra), dependência nova (princípio IX);
  - uma chave por campo: muitas chaves e o mesmo problema de enumeração.

- **Conferência com a documentação do Expo 58 (T002, 2026-12-13)**: a página do `expo-secure-store` não fixa limite próprio; diz que valores grandes podem ser recusados pela plataforma e que algumas versões do iOS recusaram valores acima de cerca de 2.048 bytes. As partes de até 2.000 bytes continuam valendo. `keychainAccessible` só tem efeito no iOS, e as chaves aceitam letras, números, `.`, `-` e `_`, como diz a seção Chaves do modelo de dados.

## R2 — Onde guardar a cópia da foto e dos arquivos (D2)

- **Decisão**: `Paths.cache/sura-drafts/<userId>/<tipo>/<uuid>.<ext>`, copiado com a classe `File` do `expo-file-system`.
- **Motivo**: arquivos de até 25 MB não cabem no SecureStore. O cache fica na área privada do app, fora do backup automático do Android e do iCloud. Se o sistema limpar o cache, o rascunho volta sem o arquivo e com o aviso da DEC-071 q2, sem perder os campos (T13). O nome gerado evita gravar o nome original (que pode conter dado pessoal) no caminho.
- **Alternativas descartadas**: `Paths.document` (entra no backup automático do Android sem regra própria no `app.json`); guardar só a referência ao arquivo original da galeria (a URI do seletor aponta para um cache temporário do seletor, que some).
- **Limite conhecido**: a proteção do arquivo é a do sistema (área privada do app e cifra de disco do aparelho), sem cifra própria. Vai ao parecer jurídico.

- **Conferência com a documentação do Expo 58 (T002, 2026-12-13)**: `File.copy(destino)` é assíncrono (devolve `Promise<void>`; há `copySync`), aceita `File` ou `Directory` como destino e não sobrescreve sem `{ overwrite: true }`. `File.exists` e `Directory.exists` são propriedades; `Directory.create({ intermediates, idempotent })` e `Directory.delete()` são síncronos, e `delete()` apaga o conteúdo. A página só diz que `Paths.cache` pode ser limpo pelo sistema com pouco espaço; não fala do backup automático do Android nem do iCloud. PENDENTE (Tech Lead): confirmar a exclusão do cache do backup na documentação do Android e do iOS, para o pedido de parecer.

## R3 — Web (D3)

- **Decisão**: valores no `sessionStorage`, sem cópia de arquivo.
- **Motivo**: é o mesmo tratamento da sessão na web; o `sessionStorage` some ao fechar a aba. Guardar arquivo na web exigiria IndexedDB, sem cifra.
- **Alternativa descartada**: nenhum rascunho na web (o formulário da web se comportaria diferente sem motivo de segurança forte).
- **Aviso na web** (DEC-103 q6): ao restaurar na web um rascunho que tinha foto ou arquivo, aparece a mesma mensagem do celular, "O arquivo escolhido antes não está mais no aparelho. Escolha de novo." (FR-018), embora na web o arquivo nunca tenha sido guardado. Para o aviso aparecer, o rascunho da web guarda os metadados do arquivo, sem cópia (D3). Alternativa descartada por ora: texto próprio da web, definido pela UX/UI.

## R4 — Quando apagar por validade (D4 e D10)

- **Decisão**: varrer os vencidos ao abrir o app, ao voltar ao primeiro plano e ao abrir o cadastro; vencido = mais de `validityDays` × 24 horas desde `updatedAt` (7 dias, D12), ou `updatedAt` mais de 24 horas no futuro.
- **Motivo**: o React Native não roda código com o app fechado sem tarefa em segundo plano, que o sistema agenda quando quer (dependência nova e sem garantia de horário). O rascunho vencido nunca é oferecido, e é apagado no primeiro contato do app.
- **Alternativa descartada**: `expo-background-task` (dependência nova, sem garantia de execução; princípio IX).
- **Consequência**: o FR-011 ("nenhum dado pessoal nem arquivo DEVE permanecer no aparelho depois da validade") só é cumprido na próxima abertura do app. Ajuste de texto proposto à Bianca e ponto do pedido de parecer.

## R5 — Fim da sessão e troca de usuário (D5)

- **Decisão**: apagar todos os rascunhos nos pontos em que o `AuthProvider` apaga os tokens porque a sessão acabou (logout, 401 depois da renovação, renovação recusada, sessão restrita descartada) e na reinstalação; no login, apagar os rascunhos de outro usuário.
- **Motivo**: a T13 pede o apagamento no logout, na expiração da sessão e na troca de usuário. Desbloqueio cancelado e falta de conexão não encerram a sessão: os tokens continuam guardados, e o mesmo usuário volta a ela.
- **Pontos no código atual**:
  - `signOut` e `setSessionEndedHandler` em `providers/AuthProvider.jsx`;
  - `attemptSessionResume` em `services/auth/session-resume.js` apaga os tokens quando a renovação falha sem ser por rede; passa a devolver `sessionEnded: true` nesse caso;
  - a sessão restrita sem a senha temporária, em `resumeAccess`;
  - `ensureFreshInstallState` em `services/storage/install-marker.js` (no iOS, o Keychain sobrevive à desinstalação, e o rascunho também sobreviveria);
  - `signIn`: `clearDraftsExceptUser(nextSession.user.id)`.
- **Alternativa descartada**: chamar a limpeza dentro de `clearSession()` (ela também roda quando a gravação da sessão falha e na retomada descartada, que não encerram a sessão do usuário).

## R6 — Forma do mecanismo (D6, D7, D11)

- **Decisão**: um gancho `useFormDraft({ formType, userId })` que devolve o estado (carregando, aviso, ativo), as ações (`accept`, `fieldChanged`, `fieldLeft`, `attachFiles`, `clearAfterSuccess`, `cancel`) e os avisos. Interface em [contracts/use-form-draft.md](contracts/use-form-draft.md).
- **Motivo**: os cinco formulários usam o mesmo código (FR-012, SC-005) e só ligam o gancho; o formulário continua dono dos próprios valores.
- **Alternativas descartadas**: componente que embrulha o formulário (mistura visual, fora do escopo); salvar a cada tecla (a decisão é salvar ao sair do campo, FR-002).

## R7 — Frames do Figma conferidos no planejamento

Conferidos pelo MCP do Figma em 2026-12-10, na página SPEC 014 do arquivo WIREFRAME: PROP 14.01 a 14.10, SET 14.01, CARG 14.01, ARQ 14.01, USR 14.01 e a nota da página. Depois, a spec passou a citar o ARQ 14.03 (selo no envio de arquivo, `c35faee5`, DEC-079 q2), conferido na T026. A página tem também dois frames que a spec passou a citar em 2026-12-10 (FR-018): **PROP 14.11 · Rascunho restaurado, foto não está mais no aparelho** (node `3342:9047`) e **ARQ 14.02 · Envio de arquivo — Rascunho restaurado, arquivo não está mais no aparelho** (node `3342:9143`), com o texto da DEC-071 q2. No PROP 14.11, o selo "Rascunho salvo" aparece com os campos restaurados, o que confirma a D11. A nota da página marca como proposta os textos do aviso, do carregamento e da falha ao guardar.

## R8 — Arquivos que sumiram em parte (D8, FR-018)

Decidido na DEC-103 q1 e q2 em 2026-12-11, a partir da revisão do PR SURA#194.

- **Situação**: no envio de arquivo, ao aceitar o aviso "Continuar de onde parou?", um ou mais arquivos voltam e um ou mais não estão mais no aparelho. O ARQ 14.02 desenhava só o caso em que nenhum arquivo volta, e a DEC-071 q2 tratava de um arquivo só.
- **Decisão**: vale a tela do ARQ 14.02, com os arquivos que voltaram na lista. A faixa amarela mostra o número de arquivos que sumiram: "1 arquivo escolhido antes não está mais no aparelho. Escolha de novo." ou "{n} arquivos escolhidos antes não estão mais no aparelho. Escolha de novo.". Não há frame novo.
- **Motivo**: as leis de UX pedem que o aviso mostre a quantidade, e não um texto genérico como "alguns arquivos". A tela do ARQ 14.02 já existe e cobre o caso sem frame novo.
- **Alternativas descartadas**:
  - frame novo da UX/UI juntando a lista do ARQ 14.03 e a faixa do ARQ 14.02 (mesmo resultado, com mais trabalho de desenho);
  - mostrar só a lista do ARQ 14.03, sem aviso (a pessoa não percebe que um arquivo sumiu e envia sem ele; contraria o aviso pedido pela DEC-071 q2);
  - aviso com o nome de cada arquivo que sumiu (descartado em favor do número);
  - aviso genérico, sem número ("alguns arquivos não estão mais no aparelho");
  - limitar o FR-018 ao caso do ARQ 14.02 e tratar a falta de um arquivo como falta de todos (a pessoa perderia os arquivos que ainda existem).
- **Final das mensagens**: as duas terminam com "Escolha de novo.", no mesmo padrão do texto desenhado no ARQ 14.02 e no PROP 14.11 (DEC-103 q1). Alternativa descartada: terminar sem "Escolha de novo." (a mensagem só informaria o que aconteceu, sem dizer o que fazer, e sairia do padrão do Figma).
- **Selo nesse caso**: a tela segue o ARQ 14.02 e abre sem o selo "Rascunho salvo", que aparece na próxima alteração (FR-003). O mesmo vale quando nenhum arquivo volta, que é o caso desenhado no ARQ 14.02 (conferido no Figma em 2026-12-13). Motivo: na maior parte dos casos, a pessoa altera algo logo em seguida (escolhe de novo o arquivo que sumiu), e o selo volta a aparecer normalmente. Alternativa descartada: mostrar o selo ao restaurar, como no PROP 14.11 e na D11 (mantém os cinco cadastros iguais, SC-005, mas foge do frame do ARQ 14.02). Consequência aceita: o envio de arquivo e o cadastro de propriedade se comportam diferente nesse ponto, e, se a pessoa seguir sem alterar nada, a tela não mostra o selo.

## R9 — Falha só na cópia da foto ou dos arquivos (D9, FR-019)

Decidido na DEC-103 q3 em 2026-12-11, a partir da revisão do PR SURA#194. Os textos são proposta da UX/UI.

- **Situação**: os campos são guardados, mas a cópia da foto ou dos arquivos falha (por exemplo, sem espaço no aparelho). A versão anterior da D9 usava o aviso do PROP 14.09, "Não foi possível guardar o rascunho neste celular. Você pode continuar o cadastro normalmente.", que foi desenhado para quando nada é guardado.
- **Decisão**: a mesma faixa amarela do PROP 14.09, com texto próprio: "Não foi possível guardar a foto neste celular. Os outros dados do rascunho foram salvos." (cadastro de propriedade) ou "Não foi possível guardar os arquivos neste celular. Os outros dados do rascunho foram salvos." (envio de arquivo). O selo "Rascunho salvo" continua, porque os campos foram salvos. Não há frame novo.
- **Motivo**: o texto diz o que de fato aconteceu, e a pessoa não acha que perdeu tudo. A faixa já existe no PROP 14.09.
- **Alternativas descartadas**:
  - manter a D9 anterior, com o mesmo aviso do PROP 14.09 (o texto diz que nada foi guardado, mas os campos foram);
  - não avisar nada (a pessoa só descobre ao voltar ao cadastro, pelo aviso do arquivo que sumiu, PROP 14.11 ou ARQ 14.02);
  - tratar como falha total e não guardar nada (a pessoa perde o que digitou; contraria o caso de borda da spec e a T13);
  - frame novo da UX/UI (mesmo resultado da decisão, com mais trabalho de desenho).

## R10 — Como os avisos do rascunho somem (FR-020)

Decidido na DEC-103 q4 em 2026-12-11, a partir da revisão do PR SURA#194.

- **Situação**: o contrato tinha `dismissNotice()` ("Fecha o aviso"), mas nenhum aviso desenhado (PROP 14.04, 14.08, 14.09, 14.10, 14.11 e ARQ 14.02) tem botão de fechar, e a spec não dizia quando cada um some. O app ainda não tem componente de aviso flutuante.
- **Decisão**: nenhum aviso tem botão de fechar; cada um some sozinho. O aviso flutuante "O rascunho anterior foi descartado." some em 5 segundos. O do arquivo que sumiu some quando a pessoa escolhe a foto ou os arquivos de novo ou sai da tela. O de falha ao guardar (PROP 14.09) some na próxima gravação bem-sucedida; o de falha só na cópia (FR-019), quando a cópia dá certo ou o arquivo sai do campo, porque gravar outro campo não resolve o problema (D9). O de envio que falhou (PROP 14.08) some ao tocar em "Tentar novamente" ou ao sair da tela. O de sem internet (PROP 14.10) some quando a conexão volta. Não há frame novo.
- **Motivo**: segue o que os frames desenham (sem "X"), e cada faixa some quando o problema dela deixa de existir.
- **Alternativas descartadas**:
  - botão "X" em todas as faixas (exige frame novo e deixa a pessoa esconder um aviso sem resolver o problema, como o do arquivo que sumiu);
  - nenhum aviso some, todos ficam até sair da tela (o aviso flutuante ficaria por cima do formulário, e o "Sem internet" continuaria depois de a conexão voltar);
  - mista: o aviso flutuante some sozinho e as faixas ficam até sair da tela (mesmo problema com o "Sem internet" e com a falha ao guardar já resolvida).

## R11 — Começar antes do parecer do Jurídico (D12, FR-013)

- **Situação**: o FR-013 travava todo o código até o parecer de LGPD, que ainda não foi pedido. O parecer trata do prazo, dos dados pessoais (inclusive os do convidado, que é outra pessoa) e da cópia dos arquivos.
- **Decisão** (DEC-104 q1): o mecanismo é feito agora, e a trava passa para a ligação a um cadastro real. Prazo, cópia e tipos ligados ficam em `DRAFT_CONFIG`, com a lista de tipos vazia.
- **Motivo**: sem cadastro ligado, nenhum dado pessoal é guardado; as mudanças mais prováveis do parecer viram configuração.
- **Alternativas descartadas**:
  - esperar o parecer para começar (a spec fica parada sem data);
  - só deixar o prazo configurável e ligar os cadastros (o prazo não responde se os dados e as cópias podem ser guardados);
  - configuração vinda do servidor (exige contrato e contraria o FR-001, sem necessidade agora).
- **Risco aceito**: retrabalho se o parecer pedir algo fora da configuração, como cifra própria.
