# Especificação da funcionalidade: Envio e pré-visualização de arquivo

**Branch da spec**: `feat/SPEC-001-envio-e-previa-de-arquivo`

**Tarefa no Suricato**: SPEC-001 — Envio e pré-visualização de arquivo (chave provisória `SPEC-001`, enquanto o Suricato não der chave à tarefa criada à mão)

**Criada em**: 2026-11-23

**Entrada**: descrição de quem pediu: "Envio e pré-visualização de arquivo. Use o número 001 e o nome curto `envio-e-previa-de-arquivo` (pasta specs/001-envio-e-previa-de-arquivo/). Use como base as Tasks TASK-ARQ-009, TASK-ARQ-010, TASK-ARQ-011, TASK-ARQ-012, TASK-DOC-076, TASK-DOC-063 (docs/09-tasks/), a referência FEAT-ARQ-001, 002, 003, 006 e 007 e as decisões já registradas no acervo. Descreva só o que ainda falta fazer, sem repetir o que já está entregue."

## Referências do acervo

Esta spec descreve só o que muda ou falta em relação ao que já existe. O comportamento atual, as regras e o contrato ficam nas fontes abaixo e não são copiados aqui.

- [FEAT-ARQ-001 — Envio de arquivo com detalhes](../../docs/03-modulos/arquivos/features/feat-arq-001-envio-de-arquivo.md): fluxo, situações do arquivo e critérios do envio e da verificação.
- [FEAT-ARQ-002 — Pré-visualização de arquivo](../../docs/03-modulos/arquivos/features/feat-arq-002-pre-visualizacao-de-arquivo.md): acesso temporário de 15 minutos, arquivo em verificação e falta de permissão.
- [FEAT-ARQ-003 — Alteração e exclusão de arquivo](../../docs/03-modulos/arquivos/features/feat-arq-003-alteracao-e-exclusao-de-arquivo.md) e [FEAT-ARQ-006 — Histórico do arquivo](../../docs/03-modulos/arquivos/features/feat-arq-006-historico-do-arquivo.md): recorte `posterior`. Entram aqui só como limite de escopo (versões e "nova versão").
- [FEAT-ARQ-007 — Busca de arquivos](../../docs/03-modulos/arquivos/features/feat-arq-007-busca-de-arquivos.md): origem do filtro e do chip "Enviado por".
- [Especificação de UX/UI — Arquivos](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-arquivos.md), seções 4, 5, 6, 7 e 11: textos, estados e divergências já registrados. Inclui a decisão [DEC-011](https://suricatotask.lovable.app/decisoes) (arquivo em verificação não aparece na busca) e a seção 4.4 da TASK-DOC-056 (etapas "Etapa X de 3 · cerca de 1 min" e rascunho do envio).
- [Contrato OpenAPI de Arquivos](../../docs/04-contratos/openapi/arquivos.openapi.yaml): operações `createFile`, `getFile`, `getFilePreviewUrl` e `searchFiles`, já implementadas, e as pendências `x-sura-pendencias`.
- [ADR-015](../../docs/02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md), [ADR-023](../../docs/02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md), [ADR-019](../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) e [ADR-003](../../docs/02-arquitetura/adrs/ADR-003-armazenamento-de-arquivos-no-amazon-s3.md).
- Tasks substituídas por esta spec (ADR-039), em `docs/09-tasks/`: TASK-ARQ-009, TASK-ARQ-010, TASK-ARQ-011, TASK-ARQ-012, TASK-DOC-076 e TASK-DOC-063.

**Já entregue e fora desta spec**: o Serviço de Arquivos com envio, ciclo de vida, quarentena e pré-visualização (TASK-ARQ-001 a 003), as telas de arquivos no aplicativo (TASK-ARQ-005) e a leitura do arquivo local no envio (TASK-ARQ-007). **Também fora**: lista e busca (TASK-ARQ-008), rascunho do envio (TASK-ORG-064), alteração, exclusão, versões, histórico, pastas e download de arquivo.

## Esclarecimentos

### Sessão 2026-12-04

Decisões já registradas na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes), aplicadas sem nova pergunta:

- Q: "Enviar nova versão" é reenvio simples ou controle de versões? → A: reenvio simples, que substitui o arquivo, sem controle de versões (DOC-076 q1, Bee, 2026-11-10).
- Q: Como a pessoa é avisada quando o arquivo é liberado? → A: pela notificação do aplicativo, o mesmo mecanismo da DOC-066 c3; a frase do ARQ 02.9 passa a dizer, por exemplo, "Você será avisado nas notificações quando o arquivo for liberado" (DOC-076 q2, Bee, 2026-11-10).
- Q: "Solicitar novo acesso" entra no MVP? → A: não; a UX/UI tira a ação dos frames (DOC-076 q3, Bee, 2026-11-10).
- Q: O envio mostra tempo restante? → A: não; mostra percentual e tamanho enviado ("x de y MB"), sem tempo restante (DOC-076 q4, Bee, 2026-11-10).
- Q: De onde vem o nome de quem enviou o arquivo? → A: o Serviço de Arquivos guarda só o `uploadedById`; os nomes vêm da consulta de usuários em lote do Serviço de Usuários (até 100 ids), e `getFileUploaderOptions` devolve os ids de quem enviou, com os nomes resolvidos por essa consulta (DOC-076 q5, Bee, 2026-11-10).
- Q: A nova tentativa reaproveita ou recria o registro do arquivo? → A: reaproveita o registro criado na primeira tentativa (DOC-076 q6, Bee, 2026-11-10).
- Q: Sair do envio pede confirmação? → A: não; "Cancelar" volta e mantém o rascunho no aparelho, e ao reabrir aparece "Continuar de onde parou?" (DOC-056 q5, Eduardo Kipper e Bianca Volpato, 2026-10-29). O pop-up do ARQ 02.4 deixa de ser usado.

Perguntas desta sessão:

- Q: Que formatos a biblioteca de arquivos da rede aceita no MVP? → A: imagens (JPEG, PNG, WebP e HEIC, até 10 MB, ADR-015) e documentos (PDF, DOCX, XLSX, PPTX, TXT e CSV, até 25 MB, como a DEC-005); os documentos dependem da revisão do ADR-023 com antivírus obrigatório.
- Q: Quais tipos têm pré-visualização? → A: imagens, inclusive HEIC convertido para JPEG na entrada, e PDF; DOCX, XLSX, PPTX, TXT e CSV mostram "Pré-visualização indisponível", e o exemplo do ARQ 03.1 deixa de ser HEIC.
- Q: O que a etapa Detalhes pede? → A: só o nome, obrigatório, preenchido com o nome do arquivo escolhido e editável; categoria, vínculo e permissão de visualização ficam fora, e o acesso vem da pasta (SPEC-002).
- Q: O envio aceita vários arquivos de uma vez? → A: sim, no MVP; a UX/UI desenha a seleção, o andamento e o resultado por arquivo, e o plano trata o limite e a falha parcial.
- Q: A tela "Arquivo recusado" mostra o motivo da recusa? → A: não; mostra um texto genérico, por exemplo "O arquivo não passou na verificação e foi removido", com "Enviar nova versão", sem mudar o contrato.

## Telas e frames do Figma

Frames da página REVIEW TELAS, seção ARQUIVOS → Mobile, do arquivo WIREFRAME ([seção](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-15862)). O comportamento e os textos de cada tela estão na Especificação de UX/UI — Arquivos; esta spec não copia propriedades visuais.

| Tela | Frames | Estados que se aplicam |
| --- | --- | --- |
| Envio de arquivo, etapas | [ARQ 02.1 · Arquivo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-16340), [ARQ 02.2 · Detalhes](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-16414), [ARQ 02.3 · Revisão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-16472) | Inicial, preenchido |
| Envio, erros de validação | [ARQ 02.5 · Tipo não aceito](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-17417), [ARQ 02.6 · Tamanho acima do máximo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-17496), [ARQ 02.7 · Campos com erro de validação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-17575), [ARQ 02.14 · Nenhum arquivo escolhido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-18147), [ARQ 02.15 · Revisar dados do arquivo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-18226) | Erro |
| Envio, andamento e falha | [ARQ 02.8 · Enviando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-17638), [ARQ 02.12 · Falha no envio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-17712) | Carregamento, erro, offline |
| Envio, resultado | [ARQ 02.9 · Enviado e em verificação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-17792), [ARQ 02.10 · Arquivo liberado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-17832), [ARQ 02.11 · Arquivo recusado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-17873) | Sucesso, em verificação, recusado |
| Envio, confirmação e permissão | [ARQ 02.4 · Descartar envio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-17402), [ARQ 02.13 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-17410) | Confirmação, sem permissão |
| Pré-visualização | [ARQ 03](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-16546), [ARQ 03.1 · Formato não suportado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-16590), [ARQ 03.2 · Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-17913), [ARQ 03.3 · Em verificação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-17949), [ARQ 03.4 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-17996), [ARQ 03.5 · Acesso expirado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-18031), [ARQ 03.6 · Arquivo indisponível](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-18066), [ARQ 03.7 · Erro de carregamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-18101) | Carregamento, preenchido, em verificação, sem permissão, acesso expirado, indisponível, erro |

Componentes do Design System, citados pelo nome (seção 12 da Especificação de UX/UI — Arquivos): Stepper (etapas), Input (nome do arquivo), Button (ações), Card (resumo e "Informações"), Badge & Chip (tipo e situação), Alert (erros e falha), Pop-Up (sem permissão e confirmação), Loader (carregando).

Estados sem frame, já listados na seção 11.1 da Especificação de UX/UI — Arquivos: `VALIDATION_ERROR` sem campo identificado (ver ARQ 02.15) e aviso de rascunho. A UX/UI desenha o que faltar.

> **Telas a desenhar:** a seleção de vários arquivos, o andamento e o resultado por arquivo (FR-003) não têm frame. A UX/UI desenha.

> **Divergência resolvida:** o pop-up "Descartar este envio?" (ARQ 02.4) deixou de ser usado, como diz a seção 4.2 da Especificação de UX/UI — Arquivos (DOC-056 q5). A TASK-ARQ-009, que ainda o pedia, é substituída por esta spec. Ver FR-014.

## Cenários de usuário e testes *(obrigatório)*

### História de usuário 1 - Enviar um arquivo em três etapas até a verificação (Prioridade: P1)

O colaborador com permissão de envio escolhe um ou mais arquivos, confere o nome de cada um, revisa e envia. A tela mostra o andamento do envio e, ao fim, que o arquivo está em verificação.

**Por que esta prioridade**: é o fluxo de ponta a ponta da FEAT-ARQ-001 e a base de todo o resto. As telas atuais ainda não seguem a revisão do Figma (etapas, erros, progresso e resultado).

**Teste independente**: com o Serviço de Arquivos real ou com o mock do contrato, um colaborador com permissão envia um arquivo válido e chega à tela "Enviado e em verificação".

**Cenários de aceite**:

1. **Dado** um colaborador com permissão de envio, **quando** abre o envio, **então** vê o indicador das três etapas (Arquivo, Detalhes, Revisão) com "Etapa X de 3 · cerca de 1 min", como nos frames ARQ 02.1 a 02.3.
2. **Dado** que ainda não escolheu arquivo, **quando** toca para avançar, **então** o envio não avança e mostra o erro do frame ARQ 02.14.
3. **Dado** um arquivo de tipo não aceito, **quando** o escolhe, **então** o envio não avança e mostra o erro do frame ARQ 02.5, com o nome do arquivo e o motivo.
4. **Dado** um arquivo acima do tamanho máximo, **quando** o escolhe, **então** o envio não avança e mostra o erro do frame ARQ 02.6, com o nome do arquivo e o tamanho.
5. **Dado** um nome de arquivo inválido na etapa Detalhes, **quando** tenta avançar ou enviar, **então** o campo é destacado com a mensagem dos frames ARQ 02.7 e 02.15 e a etapa não avança.
6. **Dado** a etapa Revisão com nome, tipo e tamanho corretos, **quando** toca em enviar, **então** a tela mostra o progresso do frame ARQ 02.8 (porcentagem e tamanho enviado, sem tempo restante, conforme FR-008).
7. **Dado** que o conteúdo foi recebido, **quando** o envio termina, **então** a tela mostra o frame ARQ 02.9 ("Enviado e em verificação"), com as ações "Enviar outro arquivo" e "Ver arquivos", sem ação de abrir nem de baixar o arquivo.
8. **Dado** um colaborador sem permissão para enviar, **quando** tenta enviar, **então** vê o aviso do frame ARQ 02.13 e o envio não prossegue.
9. **Dado** vários arquivos escolhidos de uma vez, **quando** o colaborador envia, **então** cada arquivo tem o próprio nome, andamento e resultado, e a falha de um não desfaz os outros (FR-003).

---

### História de usuário 2 - Saber o resultado da verificação (Prioridade: P1)

Depois do envio, o colaborador vê se o arquivo foi liberado ou recusado, e o arquivo só fica disponível depois de liberado.

**Por que esta prioridade**: sem o resultado, o colaborador não sabe se o arquivo ficou disponível. A verificação hoje só começa na próxima execução da rotina, e não ao fim do envio.

**Teste independente**: enviar um arquivo válido e um arquivo que a verificação recusa, e conferir a tela de resultado de cada um.

**Cenários de aceite**:

1. **Dado** um arquivo recém-enviado, **quando** o conteúdo termina de chegar, **então** a verificação começa nesse momento, sem esperar a próxima execução da rotina periódica.
2. **Dado** um arquivo aprovado na verificação, **quando** a tela de resultado é atualizada, **então** mostra "Arquivo liberado" (ARQ 02.10), com a ação de ver o arquivo.
3. **Dado** um arquivo reprovado na verificação, **quando** a tela de resultado é atualizada, **então** mostra "Arquivo recusado" (ARQ 02.11), com a ação "Enviar nova versão", que é um novo envio simples (FR-012).
4. **Dado** um arquivo sem resultado de verificação no prazo do ADR-023, **quando** o prazo termina, **então** o arquivo não é liberado e a tela mostra o estado recusado.
5. **Dado** um arquivo em verificação, **quando** qualquer pessoa tenta visualizá-lo ou baixá-lo, **então** o acesso é negado, e o arquivo nunca é apresentado como liberado antes de o sistema informar a liberação.

---

### História de usuário 3 - Tentar de novo depois de uma falha no envio (Prioridade: P2)

Se a conexão ou o serviço falhar durante o envio, o colaborador tenta de novo sem perder o que preencheu.

**Por que esta prioridade**: o envio funciona sem isso quando a rede é estável, mas a falha é comum no celular e perder o arquivo e os dados atrapalha o uso.

**Teste independente**: simular falha de conexão no meio do envio (no mock) e conferir a tela de falha e a nova tentativa.

**Cenários de aceite**:

1. **Dado** uma falha de conexão ou de serviço durante o envio, **quando** a falha ocorre, **então** a tela mostra o frame ARQ 02.12 e mantém o arquivo escolhido e os detalhes preenchidos.
2. **Dado** a tela de falha, **quando** o colaborador toca em tentar de novo, **então** o envio recomeça com os mesmos dados e reaproveita o registro do arquivo criado na primeira tentativa (FR-009).
3. **Dado** um envio com dados preenchidos, **quando** o colaborador toca em "Cancelar", **então** volta sem pop-up de confirmação e o rascunho fica no aparelho (FR-014).

---

### História de usuário 4 - Pré-visualizar um arquivo liberado e entender cada estado (Prioridade: P2)

O colaborador abre um arquivo e vê o conteúdo, ou entende por que não vê.

**Por que esta prioridade**: complementa o envio, porque é por ela que o colaborador confere o arquivo liberado, mas depende de o envio e a verificação funcionarem.

**Teste independente**: abrir arquivos nos estados liberado, em verificação, sem permissão, indisponível e com acesso expirado, e conferir a tela de cada um.

**Cenários de aceite**:

1. **Dado** um arquivo liberado, de tipo com pré-visualização, **quando** o colaborador com permissão o abre, **então** vê o topo com nome, tipo e data de envio, a área de pré-visualização e o bloco "Informações" (ARQ 03).
2. **Dado** um arquivo liberado de tipo sem pré-visualização, **quando** é aberto, **então** a tela mostra "Pré-visualização indisponível" com as informações do arquivo (ARQ 03.1).
3. **Dado** um arquivo em verificação, **quando** é aberto, **então** nenhum conteúdo é exibido e a tela mostra o frame ARQ 03.3.
4. **Dado** que a consulta está em andamento, **quando** a tela abre, **então** mostra o estado de carregamento (ARQ 03.2).
5. **Dado** um colaborador sem permissão de visualização, **quando** abre o arquivo, **então** vê o frame ARQ 03.4, com a ação "Voltar para arquivos", e não recebe o conteúdo.
6. **Dado** que o acesso temporário (15 minutos, ADR-015) expirou, **quando** o prazo termina, **então** o conteúdo deixa de ser exibido e a tela mostra o frame ARQ 03.5, sem a ação "Solicitar novo acesso" (FR-017).
7. **Dado** um arquivo inexistente ou removido, **quando** é aberto, **então** vê o frame ARQ 03.6.
8. **Dado** uma falha de conexão ou de serviço ao carregar, **quando** a tela abre, **então** vê o frame ARQ 03.7, com a ação "Tentar novamente".

---

### História de usuário 5 - Ver quem enviou o arquivo (Prioridade: P3)

As telas mostram "Enviado por <nome>" e o filtro "Responsável pelo envio" mostra os colaboradores. Hoje o contrato devolve só o identificador do responsável, e as opções do filtro vêm vazias com o serviço real.

**Por que esta prioridade**: é dado de apoio à lista e à busca, e não bloqueia o envio nem a pré-visualização.

**Teste independente**: com arquivos enviados por colaboradores diferentes, conferir o nome nos resultados e as opções do filtro.

**Cenários de aceite**:

1. **Dado** arquivos enviados por colaboradores no alcance de quem consulta, **quando** a lista ou o detalhe é carregado, **então** o nome do responsável pelo envio aparece, resolvido pela consulta de usuários em lote (FR-020).
2. **Dado** que há arquivos enviados no alcance de quem consulta, **quando** o filtro "Responsável pelo envio" é aberto, **então** as opções não vêm vazias.

---

### História de usuário 6 - Registrar no acervo as decisões de Arquivos (Prioridade: P3)

Depois que a Produto, a UX/UI e o Tech Lead decidirem as pendências abaixo, o acervo é atualizado para que as próximas specs partam de fontes sem divergência.

**Por que esta prioridade**: não muda o comportamento do app, mas sem esse registro as fontes continuam divergentes (UX/UI, Feature Specs e contrato).

**Teste independente**: ler as Feature Specs, as Especificações de UX/UI e o contrato e conferir que dizem a mesma coisa sobre formatos, "nova versão", aviso e nova tentativa.

**Cenários de aceite**:

1. **Dado** a decisão sobre formatos aceitos, **quando** o acervo é atualizado, **então** há uma lista única por finalidade (foto de propriedade, foto de perfil e arquivo geral) na FEAT-ARQ-001, repetida por referência nas Especificações de UX/UI de Arquivos, Estrutura Organizacional e Usuários.
2. **Dado** a decisão sobre HEIC na pré-visualização, **quando** o acervo é atualizado, **então** o comportamento está na Especificação de UX/UI — Arquivos e na FEAT-ARQ-002.
3. **Dado** cada decisão registrada, **quando** é lida no acervo, **então** traz quem decidiu e a data.

---

### Casos de borda

- O colaborador perde a conexão com o envio em andamento: ver História 3.
- Num envio de vários arquivos, parte deles falha, é recusada no tipo ou no tamanho ou é recusada na verificação: os demais seguem, e cada arquivo mostra o próprio resultado (FR-003).
- O colaborador fecha o aplicativo durante o envio ou durante a verificação: o arquivo continua em verificação e pode ser consultado depois pela pré-visualização (ver FR-011).
- O arquivo é escolhido com tipo aceito, mas o conteúdo real não corresponde ao tipo declarado: o servidor recusa na verificação, e a tela mostra "Arquivo recusado" (FEAT-ARQ-001).
- O arquivo é enviado e nunca vinculado a um registro: é removido depois de 24 horas (ADR-015). A nova tentativa reaproveita o registro da primeira, e não deixa registro sem vínculo (FR-009).
- A verificação termina com a tela de resultado aberta ou depois de o colaborador sair dela (ver FR-011).
- Dois formatos de "Sem permissão" convivem: o pop-up do envio (ARQ 02.13) e a tela da pré-visualização (ARQ 03.4), cada um no seu contexto.
- Um arquivo HEIC é convertido para JPEG na entrada (ADR-015) e tem pré-visualização como imagem; o exemplo do ARQ 03.1 muda (FR-018).
- Um documento (DOCX, XLSX, PPTX, TXT ou CSV) liberado não tem pré-visualização nem download nesta spec: a pessoa vê só as informações do arquivo (FR-018 e FR-019).

## Requisitos *(obrigatório)*

### Requisitos funcionais

**Envio**

- **FR-001**: O envio DEVE ter três etapas (Arquivo, Detalhes e Revisão), com indicador de etapas, "Etapa X de 3 · cerca de 1 min" e barra de ação fixa (Cancelar ou Voltar e Continuar ou Enviar arquivo), como nos frames ARQ 02.1 a 02.3.
- **FR-002**: A etapa Arquivo DEVE mostrar a área de seleção, os formatos aceitos e o tamanho máximo, e DEVE impedir o avanço sem arquivo escolhido (ARQ 02.14).
- **FR-003**: O envio DEVE aceitar vários arquivos de uma vez. Cada arquivo DEVE ter o próprio nome na etapa Detalhes, a própria validação de tipo e tamanho, o próprio andamento e o próprio resultado de verificação, e a falha de um arquivo NÃO DEVE desfazer os que já foram enviados. A UX/UI desenha a seleção de vários arquivos, o andamento e o resultado por arquivo, que os frames ARQ 02.1 a 02.15 ainda não mostram. O limite de arquivos por envio e o tratamento técnico da falha parcial ficam no plano.
- **FR-004**: A biblioteca de arquivos da rede DEVE aceitar imagens (JPEG, PNG, WebP e HEIC, até 10 MB, como no ADR-015) e documentos (PDF, DOCX, XLSX, PPTX, TXT e CSV, até 25 MB, a mesma lista da DEC-005), sem ZIP nem executáveis. Os frames ARQ 02.1, 02.5 e 02.6 DEVEM mostrar essa lista no lugar de "JPG ou PNG". Os documentos só podem ser liberados depois da revisão do ADR-023 (ou de um ADR novo) com antivírus obrigatório, porque o reprocessamento que protege as imagens não os cobre. Cada tipo novo exige validação própria (ADR-023).
- **FR-005**: O aplicativo DEVE conferir o tipo e o tamanho antes de enviar e DEVE mostrar, no erro, o nome do arquivo e o motivo (ARQ 02.5 e 02.6); o servidor DEVE conferir de novo. O erro de validação sem campo identificado DEVE mostrar a mensagem do frame ARQ 02.15.
- **FR-006**: A etapa Detalhes DEVE mostrar o nome do arquivo, preenchido com o nome do arquivo escolhido e editável, e DEVE recusar nome vazio ou inválido com a mensagem do frame ARQ 02.7. O nome é o único detalhe do envio e é obrigatório; categoria, vínculo e permissão de visualização NÃO são campos do envio, e o acesso ao arquivo vem da pasta (SPEC-002). O responsável pelo envio e a data são registrados pelo sistema e não são campos.
- **FR-007**: A etapa Revisão DEVE mostrar nome, tipo e tamanho do arquivo antes do envio.
- **FR-008**: Durante o envio, a tela DEVE mostrar "Enviando arquivo…", a porcentagem e o tamanho enviado, e o botão DEVE ficar bloqueado. O progresso DEVE vir do próprio serviço de envio e DEVE poder ser reproduzido, junto com a falha, no ambiente de mocks (ADR-021). A tela NÃO DEVE mostrar tempo restante; o ARQ 02.8 perde esse dado (DOC-076 q4).
- **FR-009**: Depois de uma falha, a tela DEVE mostrar o frame ARQ 02.12, manter o arquivo e os detalhes e oferecer nova tentativa, que DEVE reaproveitar o registro do arquivo criado na primeira tentativa (DOC-076 q6). A validade da URL de escrita e a emissão de uma nova URL quando a anterior tiver expirado ficam no plano.
- **FR-010**: O sistema DEVE iniciar a verificação do arquivo ao fim do envio do conteúdo, sem esperar a próxima execução da rotina periódica, e DEVE manter o arquivo sem liberação quando não houver resultado no prazo do ADR-023 (sem liberação por omissão). O mecanismo e o papel futuro da rotina periódica (mantida como contingência ou removida) ficam no plano.
- **FR-011**: A tela de resultado DEVE mostrar os estados "Enviado e em verificação" (ARQ 02.9), "Arquivo liberado" (ARQ 02.10) e "Arquivo recusado" (ARQ 02.11), com as ações de cada frame: "Enviar outro arquivo" e "Ver arquivos"; "Ver arquivo"; e a ação de novo envio. Quando a verificação libera o arquivo, o sistema DEVE avisar a pessoa que enviou pela notificação do aplicativo, o mesmo mecanismo da DOC-066 c3, inclusive depois de ela sair da tela, e a frase do ARQ 02.9 DEVE dizer isso, por exemplo "Você será avisado nas notificações quando o arquivo for liberado" (DOC-076 q2).
- **FR-012**: O resultado "Arquivo recusado" DEVE informar a recusa com um texto genérico, por exemplo "O arquivo não passou na verificação e foi removido", sem mostrar o motivo nem detalhe da verificação (Constituição, princípio IV), e o contrato NÃO muda para informar o motivo. A ação "Enviar nova versão" DEVE ser um novo envio simples, que substitui o arquivo, sem controle de versões (DOC-076 q1); o versionamento continua na FEAT-ARQ-003, com recorte `posterior`. A UX/UI acrescenta o texto ao ARQ 02.11.
- **FR-013**: O colaborador sem permissão de envio DEVE ver o aviso do ARQ 02.13 e o envio NÃO DEVE prosseguir; a recusa vale no servidor (Constituição, princípio VIII).
- **FR-014**: "Cancelar" DEVE voltar sem pop-up de confirmação e manter o rascunho no aparelho, e o pop-up do ARQ 02.4 NÃO DEVE ser usado (DOC-056 q5; seção 4.2 da Especificação de UX/UI — Arquivos).

**Pré-visualização**

- **FR-015**: A pré-visualização DEVE mostrar o topo (nome, tipo e data de envio), a área de pré-visualização e o bloco "Informações" (tipo e data de envio), e DEVE tratar os estados carregando, formato sem pré-visualização, em verificação, sem permissão (com "Voltar para arquivos"), acesso expirado, arquivo indisponível e erro de carregamento (com "Tentar novamente"), como nos frames ARQ 03 a 03.7.
- **FR-016**: Um arquivo em verificação NÃO DEVE ser aberto na pré-visualização nem emitir acesso de leitura (ADR-023), e o acesso de leitura NÃO DEVE ser guardado além de 15 minutos (ADR-015); expirado o acesso, o conteúdo DEVE deixar de aparecer.
- **FR-017**: A ação "Solicitar novo acesso" NÃO faz parte do MVP, e o ARQ 03.5 NÃO DEVE oferecê-la; a UX/UI tira a ação do frame (DOC-076 q3).
- **FR-018**: A pré-visualização DEVE mostrar imagens (JPEG, PNG e WebP, e HEIC, que a conversão do ADR-015 transforma em JPEG na entrada, também nos arquivos da rede) e PDF. DOCX, XLSX, PPTX, TXT e CSV DEVEM mostrar "Pré-visualização indisponível" com as informações do arquivo (ARQ 03.1). O exemplo do ARQ 03.1 DEVE deixar de ser um arquivo HEIC; a UX/UI troca o exemplo por um tipo sem pré-visualização.
- **FR-019**: O download do arquivo NÃO faz parte desta spec; nenhuma ação de baixar é oferecida.

**Responsável pelo envio**

- **FR-020**: O sistema DEVE entregar o nome do responsável pelo envio e as opções do filtro "Responsável pelo envio": o Serviço de Arquivos guarda só o `uploadedById`, `getFileUploaderOptions` devolve os ids de quem enviou, e os nomes vêm da consulta de usuários em lote do Serviço de Usuários, até 100 ids por consulta (DOC-076 q5; ADR-001).

**Registro das decisões**

- **FR-021**: Cada decisão desta spec, depois de tomada, DEVE ser registrada no acervo, com quem decidiu e a data: lista de formatos por finalidade e comportamento de HEIC (FEAT-ARQ-001, FEAT-ARQ-002 e Especificações de UX/UI de Arquivos, Estrutura Organizacional e Usuários), aviso, "nova versão", nova tentativa e responsável pelo envio (FEAT-ARQ-001, FEAT-ARQ-007, Especificação de UX/UI — Arquivos e contrato). O documento `aprovado` que mudar recebe nova versão em `rascunhos/`, como pede a TASK-DOC-076 e o fluxo do acervo.

### Entidades principais

- **Arquivo**: o conteúdo enviado e seus detalhes (nome, tipo, tamanho, responsável pelo envio e data de envio), com a situação em verificação, liberado ou removido (recusado).
- **Envio**: a ação de levar o arquivo ao SURA, com andamento (porcentagem, tamanho enviado), falha e resultado da verificação.
- **Acesso temporário de leitura**: a permissão curta (15 minutos) de ver o conteúdo, que expira.
- **Responsável pelo envio**: o colaborador que enviou o arquivo, cujo nome pertence ao Serviço de Usuários.

## Critérios de sucesso *(obrigatório)*

### Resultados mensuráveis

- **SC-001**: Um colaborador com permissão conclui o envio de um arquivo válido, da escolha à tela de "Enviado e em verificação", em até 2 minutos em conexão estável.
- **SC-002**: 100% dos envios recusados antes do envio (nenhum arquivo, tipo não aceito, tamanho acima do máximo e nome inválido) mostram o erro do frame correspondente, com o nome do arquivo e o motivo quando se aplicam.
- **SC-003**: Em 100% das falhas simuladas de conexão ou de serviço durante o envio, o arquivo escolhido e os detalhes preenchidos continuam na tela para nova tentativa.
- **SC-004**: Em até 15 minutos depois do envio do conteúdo, todo arquivo está liberado ou recusado, e nenhum arquivo em verificação é visto, aberto ou baixado antes da liberação.
- **SC-005**: Cada um dos 8 estados da pré-visualização (ARQ 03 a 03.7) aparece na situação correspondente e é coberto por um teste ou por uma verificação manual registrada na descrição do PR de implementação.
- **SC-006**: Com o acesso temporário expirado, 100% das tentativas de continuar a ver o conteúdo caem no estado "acesso expirado".
- **SC-007**: Cada cenário de aceite desta spec tem ao menos um teste automatizado ou, quando visual, uma verificação manual registrada (Constituição, princípio VI).
- **SC-008**: As Feature Specs, as Especificações de UX/UI e o contrato de Arquivos não divergem entre si sobre formatos aceitos, HEIC, aviso, "nova versão", nova tentativa e responsável pelo envio, e cada decisão tem quem decidiu e a data.

## Premissas

- O envio e a pré-visualização continuam no fluxo de duas etapas do ADR-015: o registro do arquivo e, depois, o conteúdo enviado direto ao armazenamento privado, sem passar pelos serviços. O "como" fica no plano.
- A permissão para enviar é `files.files.create` e para visualizar é `files.files.read`, conforme o contrato e a Especificação de UX/UI — Arquivos.
- Os textos e os estados das telas seguem a Especificação de UX/UI — Arquivos e os frames da REVIEW TELAS. Onde houver divergência entre as duas fontes (por exemplo "Continuar" nos frames e "Próximo" na especificação, ou "Tentar enviar de novo" e "Tentar novamente"), vale o frame, e a UX/UI confirma.
- O aviso "Rascunho salvo" e o rascunho do envio seguem a seção 4.5 da Especificação de UX/UI — Estrutura Organizacional e a TASK-ORG-064; a cópia do arquivo escolhido guardada no aparelho depende da avaliação do Jurídico (LGPD), pendente na Especificação de UX/UI — Arquivos. Esta spec só usa o rascunho quando ele existir.
- A busca não devolve arquivo em verificação ([DEC-011](https://suricatotask.lovable.app/decisoes), q1), e a lista e a busca ficam na TASK-ARQ-008, fora desta spec.
- Mudanças no contrato de Arquivos (nome do responsável, motivo da remoção, validade da URL de escrita, disparo da verificação) entram no PR do plano, antes da implementação (Constituição, princípio II). Esta spec não altera o contrato.
- O aplicativo é o único cliente nesta entrega; o cliente não tem regra de negócio, e a regra vale no servidor (Constituição, princípio VIII).
- Depende do Serviço de Usuários para o nome do responsável pelo envio, e da TASK-DOC-056 para os padrões de etapas e de rascunho.
- O envio de documentos (FR-004) depende da revisão do ADR-023, ou de um ADR novo, com antivírus obrigatório, decisão de mão única que precisa de merge antes do código que libera documentos. A mesma revisão destrava os documentos do Chat (DEC-005).
