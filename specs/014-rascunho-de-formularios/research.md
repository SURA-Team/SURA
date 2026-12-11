# Pesquisa: Rascunho dos formulários

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-10

Não havia `NEEDS CLARIFICATION` no contexto técnico. As perguntas abaixo saíram dos casos de borda da spec, da T13 do mapa G2 (seção 9) e da DEC-071. As decisões D1 a D11 estão no plano; aqui ficam o motivo e as alternativas.

## R1 — Onde guardar os valores dos campos (D1)

- **Decisão**: SecureStore (`expo-secure-store`), com `WHEN_UNLOCKED_THIS_DEVICE_ONLY`, o JSON dividido em partes de até 2.000 bytes e um índice dos rascunhos.
- **Motivo**: a T13 pede o armazenamento seguro do Expo. O SecureStore cifra com o Keychain (iOS) e o Keystore (Android) e já é usado pela sessão (`services/storage/token-storage.js`), com exclusão do backup do Android ligada pelo plugin. A documentação do SecureStore avisa que valores acima de 2.048 bytes podem falhar; o rascunho do cadastro de propriedade (nome, CNPJ, endereço, contato e descrição da foto) pode passar disso. O SecureStore não lista as chaves, por isso o índice.
- **Alternativas descartadas**:
  - `AsyncStorage`: não cifra e é dependência nova;
  - arquivo cifrado com chave no SecureStore: exige biblioteca de cifra (o `expo-crypto` não cifra), dependência nova (princípio IX);
  - uma chave por campo: muitas chaves e o mesmo problema de enumeração.

## R2 — Onde guardar a cópia da foto e dos arquivos (D2)

- **Decisão**: `Paths.cache/sura-drafts/<userId>/<tipo>/<uuid>.<ext>`, copiado com a classe `File` do `expo-file-system`.
- **Motivo**: arquivos de até 25 MB não cabem no SecureStore. O cache fica na área privada do app, fora do backup automático do Android e do iCloud. Se o sistema limpar o cache, o rascunho volta sem o arquivo e com o aviso da DEC-071 q2, sem perder os campos (T13). O nome gerado evita gravar o nome original (que pode conter dado pessoal) no caminho.
- **Alternativas descartadas**: `Paths.document` (entra no backup automático do Android sem regra própria no `app.json`); guardar só a referência ao arquivo original da galeria (a URI do seletor aponta para um cache temporário do seletor, que some).
- **Limite conhecido**: a proteção do arquivo é a do sistema (área privada do app e cifra de disco do aparelho), sem cifra própria. Vai ao parecer jurídico.

## R3 — Web (D3)

- **Decisão**: valores no `sessionStorage`, sem cópia de arquivo.
- **Motivo**: é o mesmo tratamento da sessão na web; o `sessionStorage` some ao fechar a aba. Guardar arquivo na web exigiria IndexedDB, sem cifra.
- **Alternativa descartada**: nenhum rascunho na web (o formulário da web se comportaria diferente sem motivo de segurança forte).

## R4 — Quando apagar por validade (D4 e D10)

- **Decisão**: varrer os vencidos ao abrir o app, ao voltar ao primeiro plano e ao abrir o cadastro; vencido = mais de 7 × 24 horas desde `updatedAt`, ou `updatedAt` mais de 24 horas no futuro.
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

Conferidos pelo MCP do Figma em 2026-12-10, na página SPEC 014 do arquivo WIREFRAME: PROP 14.01 a 14.10, SET 14.01, CARG 14.01, ARQ 14.01, USR 14.01 e a nota da página. Depois, a spec passou a citar o ARQ 14.03 (selo no envio de arquivo, `c35faee5`, DEC-079 q2), conferido na T026. A página já tem dois frames que a spec ainda não cita: **PROP 14.11 · Rascunho restaurado, foto não está mais no aparelho** (node `3342:9047`) e **ARQ 14.02 · Envio de arquivo — Rascunho restaurado, arquivo não está mais no aparelho** (node `3342:9143`), com o texto da DEC-071 q2. No PROP 14.11, o selo "Rascunho salvo" aparece com os campos restaurados, o que confirma a D11. A nota da página marca como proposta os textos do aviso, do carregamento e da falha ao guardar.
