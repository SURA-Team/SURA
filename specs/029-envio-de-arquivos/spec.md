# Especificação da funcionalidade: Envio de arquivos — imagens, documentos e áudio

**Branch da spec**: `feat/SPEC-029-envio-de-arquivos`

**Tarefa no Suricato**: SPEC-029 — Envio de arquivos: imagens, documentos e áudio

**Criada em**: 2026-11-24

**Entrada**: descrição de quem pediu: "Funcionalidade 'Envio de arquivos' (documentos, imagens e áudio) do quadro 'Chat - Mapa Mental' do Suricato, com a decisão DEC-005."

**Módulo**: Chat (sigla `CHAT`, conforme a DEC-009).

## Referências do acervo

- [Decisões do Suricato](https://suricatotask.lovable.app/decisoes):
  - **DEC-005 q1** — imagens JPEG, PNG, HEIC e WebP, convertidas conforme o ADR-023; documentos PDF, DOCX, XLSX, PPTX, TXT e CSV; áudio no formato gravado pelo aplicativo; sem ZIP e sem executáveis. **Condição:** documento e áudio só são liberados depois de revisar o ADR-023, ou de criar um ADR novo, com o antivírus obrigatório; até lá, o Chat aceita só imagem.
  - **DEC-005 q2** — 25 MB por documento ou áudio; imagens seguem o teto do ADR-015.
  - **DEC-005 q3** — 5 minutos por áudio.
  - **DEC-007 q1** — anexos ficam guardados por 5 anos, como as mensagens.
- [ADR-023 — Verificação de conteúdo e antimalware](../../docs/02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md): reprocessamento das imagens e quarentena antes da leitura.
- [ADR-015 — Fotos pelo Serviço de Arquivos](../../docs/02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md): teto de tamanho das imagens.
- [ADR-003 — Armazenamento de arquivos em buckets privados](../../docs/02-arquitetura/adrs/ADR-003-armazenamento-de-arquivos-em-buckets-privados.md) e a [constituição do SURA](../../.specify/memory/constitution.md), princípios IV e VIII: arquivos em bucket privado, lidos e enviados por URL assinada emitida pelo Serviço de Arquivos.
- [Contrato OpenAPI de Arquivos](../../docs/04-contratos/openapi/arquivos.openapi.yaml): o envio de arquivo que o Chat reaproveita.
- [SPEC-024 — Envio e recebimento de mensagens em tempo real](../024-mensagens-em-tempo-real/spec.md): o anexo é enviado como mensagem da conversa.
- [Pesquisa de dores operacionais e comunicação](../../docs/01-produto/discovery-e-pesquisas/pesquisa-de-dores-operacionais-e-comunicacao.md), seção 4.7: 56,3% pedem anexos para confiar no Chat.

## Dependências entre specs

Dependências declaradas neste `spec.md` com specs que ainda não têm merge na `dev`:

- SPEC-024 — Envio e recebimento de mensagens em tempo real: o anexo é enviado como mensagem da conversa, com as regras de quem pode escrever (FR-007), a legenda como texto comum e o "não enviada" com tentar de novo (confirmar na trilha de specs).
- SPEC-026 — Histórico persistente e rolagem: quem saiu de um grupo vê os anexos até a data de saída, como o histórico (confirmar na trilha de specs).
- SPEC-028 — Notificações e silenciar conversa: o nome do arquivo não aparece no push (confirmar na trilha de specs).
- SPEC-031 — Edição e exclusão de mensagens: a mensagem com anexo apagada pelo autor deixa de mostrar o anexo (confirmar na trilha de specs).

## Telas e frames do Figma

Frames da página SPEC 029 — ENVIO DE ARQUIVOS, seção Mobile, do arquivo WIREFRAME ([página](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2887-4611)). Os frames trazem os textos e os estados de cada tela; esta spec não copia propriedades visuais.

| Tela | Frames | Estados que se aplicam | Depende de |
| --- | --- | --- | --- |
| Anexar e prévia | [CHAT 29.01 · Anexar, opções](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2899-4633), [CHAT 29.02 · Prévia de imagem](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2899-4731), [CHAT 29.03 · Prévia de álbum (até 10)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2899-4776) | Inicial, preenchido; documento e áudio "Em breve" até a liberação do antivírus | SPEC-024 (confirmar na trilha) |
| Envio e verificação | [CHAT 29.04 · Enviando com progresso](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2899-4850), [CHAT 29.05 · Em verificação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2899-4939), [CHAT 29.06 · Imagem, documento e áudio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2899-5078), [CHAT 29.07 · Recusado e falha no envio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2899-5240) | Carregamento, em verificação, preenchido, erro (recusado por tipo, tamanho ou verificação; não enviada, com tentar de novo) | SPEC-024 (confirmar na trilha) |
| Imagem e áudio | [CHAT 29.08 · Imagem em tela cheia](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2899-5273), [CHAT 29.09 · Gravando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2899-5350), [CHAT 29.10 · Ouvir antes de enviar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2899-5445), [CHAT 29.11 · Limite de 5 minutos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2899-5540) | Preenchido, gravando, confirmação (enviar ou descartar) | SPEC-024 (confirmar na trilha) |
| Permissão e conexão | [CHAT 29.12 · Sem permissão, câmera ou galeria](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2899-5600), [CHAT 29.13 · Sem permissão, microfone](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2899-5621), [CHAT 29.14 · Anexar sem conexão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2899-5703) | Sem permissão (com o caminho para conceder no celular), offline (anexar indisponível; anexos já carregados continuam visíveis) | SPEC-024 (confirmar na trilha) |

Componentes do Design System: Avatar e Button. Componentes do Chat, ainda no arquivo de wireframe: `Chat / Cabeçalho da conversa`, `Chat / Balão de mensagem`, `Chat / Campo de escrever` e os ícones `ic/…` (Phosphor Regular).

> **Telas a desenhar:** a recusa de uma imagem acima do teto do ADR-015 (o CHAT 29.07 mostra só a recusa de documento acima de 25 MB), o álbum já enviado na conversa, a recusa de mais de 10 imagens e o álbum com uma imagem reprovada na verificação (cenários 3, 8, 9 e 10 da história 1) não têm frame. A UX/UI desenha.

> **Frame sem requisito:** o CHAT 29.10 deixa ouvir o áudio gravado antes de enviar; nenhum cenário nem FR pede essa escuta. A PO decide se entra na spec.

## Cenários de usuário e testes *(obrigatório)*

### História de usuário 1 - Enviar imagem numa conversa (Prioridade: P1)

O colaborador escolhe uma foto da galeria ou tira uma com a câmera e envia na conversa, com uma legenda opcional. Os participantes veem a imagem na conversa e podem abri-la em tela cheia.

**Por que esta prioridade**: é o único tipo liberado no MVP pela DEC-005 q1, e foto é o anexo mais comum da operação (avaria, quarto, nota).

**Teste independente**: enviar uma foto JPEG com legenda e conferir que os participantes a veem e a abrem; tentar uma imagem acima do teto e conferir a recusa.

**Cenários de aceite**:

1. **Dado** uma conversa em que o colaborador pode escrever, **quando** ele envia uma imagem JPEG, PNG, HEIC ou WebP, **então** os participantes veem a imagem na conversa, com autor, data e hora (CHAT 29.06), depois de conferir a prévia (CHAT 29.02).
2. **Dado** uma imagem com legenda, **quando** ela é enviada, **então** a legenda aparece junto com a imagem (CHAT 29.02 e 29.06).
3. **Dado** uma imagem acima do teto do ADR-015, **quando** o colaborador tenta enviar, **então** o envio é recusado, com aviso do tamanho máximo.
4. **Dado** uma imagem enviada, **quando** ela ainda está em verificação (ADR-023), **então** os participantes veem a indicação de processamento, e a imagem só aparece depois de aprovada (CHAT 29.04 e 29.05).
5. **Dado** uma imagem reprovada na verificação, **quando** a verificação termina, **então** a imagem não fica disponível, e o autor vê o aviso de que ela não pôde ser enviada (CHAT 29.07).
6. **Dado** uma imagem na conversa, **quando** um participante a abre, **então** ela abre em tela cheia (CHAT 29.08).
7. **Dado** alguém que não participa da conversa, **quando** tenta abrir o arquivo, **então** o acesso é recusado.
8. **Dado** até 10 imagens escolhidas de uma vez, **quando** o colaborador envia, **então** elas aparecem agrupadas num álbum, numa única mensagem, com uma legenda opcional (prévia no CHAT 29.03; decisão da PO de 2026-11-26).
9. **Dado** mais de 10 imagens escolhidas, **quando** o colaborador tenta enviar, **então** o envio é recusado, com aviso do limite de 10 por álbum.
10. **Dado** um álbum em que uma das imagens foi reprovada na verificação, **quando** a verificação termina, **então** o álbum mostra as aprovadas, e o autor vê o aviso de qual não pôde ser enviada.

---

### História de usuário 2 - Enviar documento (Prioridade: P2)

O colaborador envia um documento PDF, DOCX, XLSX, PPTX, TXT ou CSV de até 25 MB. Os participantes veem o nome, o tipo e o tamanho e podem abri-lo ou baixá-lo.

**Por que esta prioridade**: escalas, planilhas e procedimentos circulam hoje pelo WhatsApp, mas a DEC-005 q1 condiciona o documento à revisão do ADR-023 com antivírus obrigatório.

**Teste independente**: com o ADR do antivírus aprovado, enviar um PDF de 5 MB e conferir que é aberto pelos participantes; enviar um ZIP e conferir a recusa.

**Cenários de aceite**:

1. **Dado** que o ADR-023 revisado (ou um ADR novo) com antivírus obrigatório ainda não teve merge, **quando** o colaborador tenta anexar um documento, **então** a opção fica indisponível, marcada "Em breve" (CHAT 29.01), e o servidor recusa a tentativa feita direto na API.
2. **Dado** o antivírus liberado, **quando** o colaborador envia um documento de um tipo aceito e de até 25 MB, **então** os participantes veem o nome, o tipo e o tamanho e podem abri-lo ou baixá-lo depois da verificação (CHAT 29.06).
3. **Dado** um documento acima de 25 MB, **quando** o colaborador tenta enviar, **então** o envio é recusado, com aviso do limite (CHAT 29.07).
4. **Dado** um ZIP, um executável ou outro tipo fora da lista, **quando** o colaborador tenta enviar, **então** o envio é recusado, com aviso dos tipos aceitos (CHAT 29.07).
5. **Dado** um arquivo cujo conteúdo não corresponde à extensão, **quando** a verificação roda, **então** o arquivo é recusado.
6. **Dado** um documento reprovado pelo antivírus, **quando** a verificação termina, **então** ele não fica disponível, e o autor é avisado (CHAT 29.07).

---

### História de usuário 3 - Gravar e enviar áudio (Prioridade: P3)

O colaborador grava um áudio de até 5 minutos no aplicativo e envia. Os participantes ouvem na própria conversa.

**Por que esta prioridade**: recado de voz é comum na operação, mas tem a mesma condição de antivírus do documento (DEC-005 q1) e depende de permissão do microfone.

**Teste independente**: com o antivírus liberado, gravar 30 segundos, enviar e ouvir em outro aparelho; gravar até 5 minutos e conferir a parada automática.

**Cenários de aceite**:

1. **Dado** que o antivírus ainda não foi liberado, **quando** o colaborador procura gravar áudio, **então** a opção não está disponível, com o aviso "Documentos e áudio chegam em breve." (CHAT 29.01).
2. **Dado** o antivírus liberado e a permissão do microfone concedida, **quando** o colaborador grava e envia, **então** os participantes ouvem o áudio na conversa, com a duração indicada (CHAT 29.09 e 29.06).
3. **Dado** uma gravação que chega a 5 minutos, **quando** o tempo acaba, **então** a gravação para, e o colaborador pode enviar ou descartar (CHAT 29.11).
4. **Dado** uma gravação em andamento, **quando** o colaborador cancela, **então** nada é enviado (CHAT 29.09, "Deslize para cancelar").
5. **Dado** a permissão do microfone negada, **quando** o colaborador tenta gravar, **então** vê o aviso com o caminho para conceder a permissão (CHAT 29.13).

---

### Casos de borda

- Conexão cai durante o envio: o anexo fica marcado como não enviado, com tentar de novo, como na SPEC-024 (CHAT 29.07).
- Anexo numa conversa em que o colaborador não pode escrever (canal geral sem permissão, pessoa restrita, conversa só leitura): a opção não aparece, e o servidor recusa.
- Mensagem com anexo apagada pelo autor: o anexo deixa de aparecer, conforme a [SPEC-031](../031-edicao-e-exclusao-de-mensagens/spec.md), e segue guardado pelo prazo da DEC-007 q1.
- Quem saiu de um grupo: continua vendo os anexos até a data de saída, como o histórico da [SPEC-026](../026-historico-de-mensagens/spec.md).
- Link de acesso ao arquivo vencido: o aplicativo pede um novo sem o colaborador perceber, enquanto ele tiver acesso à conversa.
- O nome do arquivo não aparece no push ([SPEC-028](../028-notificacoes/spec.md)).

## Requisitos *(obrigatório)*

### Requisitos funcionais

- **FR-001**: O sistema DEVE aceitar imagens JPEG, PNG, HEIC e WebP, convertidas conforme o ADR-023, até o teto do ADR-015 (DEC-005 q1 e q2), uma a uma ou em álbum de até 10 imagens numa única mensagem.
- **FR-002**: O sistema DEVE aceitar documentos PDF, DOCX, XLSX, PPTX, TXT e CSV e áudio gravado pelo aplicativo, até 25 MB, só depois do merge do ADR que torna o antivírus obrigatório (DEC-005 q1 e q2).
- **FR-003**: O sistema DEVE limitar o áudio a 5 minutos (DEC-005 q3).
- **FR-004**: O sistema DEVE recusar ZIP, executáveis e qualquer tipo fora da lista, conferindo o conteúdo do arquivo, e não só a extensão.
- **FR-005**: O arquivo DEVE ficar em quarentena até ser aprovado na verificação e só então ficar disponível aos participantes (ADR-023).
- **FR-006**: O servidor DEVE permitir abrir um anexo só a quem pode ler a mensagem dele, por URL assinada de validade curta (constituição, princípios IV e VIII).
- **FR-007**: O servidor DEVE aplicar ao anexo as mesmas regras de quem pode escrever da SPEC-024.
- **FR-008**: O anexo DEVE seguir o prazo de guarda das mensagens (DEC-007 q1).

### Entidades principais

- **Anexo**: arquivo ligado a uma mensagem, com tipo, tamanho, nome, situação da verificação (em verificação, aprovado, reprovado) e, no áudio, duração. O arquivo em si é guardado pelo Serviço de Arquivos.

## Critérios de sucesso *(obrigatório)*

### Resultados mensuráveis

- **SC-001**: Uma foto de até 5 MB fica visível aos participantes em até 10 segundos depois do envio, numa conexão 4G.
- **SC-002**: Nenhum arquivo é acessível antes de aprovado na verificação.
- **SC-003**: Nenhum arquivo de tipo fora da lista é aceito, verificado nos testes de contrato com arquivos renomeados.
- **SC-004**: Nenhum anexo é aberto por quem não pode ler a mensagem dele.

## Premissas

- No MVP, só imagem. Documento e áudio entram nesta mesma spec, mas só são liberados depois do merge do ADR do antivírus obrigatório (condição da DEC-005 q1); até lá, as histórias 2 e 3 ficam bloqueadas.
- O Chat reaproveita o Serviço de Arquivos para guardar, verificar e entregar os arquivos; como, fica no `plan.md`.
- Há uma spec com PR aberto sobre envio e prévia de arquivo (SPEC-001), que é proposta e não foi usada como fonte; quando tiver merge, esta spec deve ser conferida contra ela.
- A legenda da imagem é texto comum de mensagem, com as regras da SPEC-024.
