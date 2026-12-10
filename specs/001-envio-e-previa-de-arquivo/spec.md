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
- [ADR-015](../../docs/02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md), [ADR-023](../../docs/02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md), [ADR-019](../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) e [ADR-003](../../docs/02-arquitetura/adrs/ADR-003-armazenamento-de-arquivos-em-buckets-privados.md).
- Tasks substituídas por esta spec (ADR-039), em `docs/09-tasks/`: TASK-ARQ-009, TASK-ARQ-010, TASK-ARQ-011, TASK-ARQ-012, TASK-DOC-076 e TASK-DOC-063.

**Já entregue e fora desta spec**: o Serviço de Arquivos com envio, ciclo de vida, quarentena e pré-visualização (TASK-ARQ-001 a 003), as telas de arquivos no aplicativo (TASK-ARQ-005) e a leitura do arquivo local no envio (TASK-ARQ-007). **Também fora**: lista e busca (TASK-ARQ-008), rascunho do envio (TASK-ORG-064), alteração, exclusão, versões, histórico, pastas e download de arquivo.

## Esclarecimentos

### Sessão 2026-12-04

Decisões já registradas na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes), aplicadas sem nova pergunta:

- Q: "Enviar nova versão" é reenvio simples ou controle de versões? → A: reenvio simples, que substitui o arquivo, sem controle de versões (DOC-076 q1, Bee, 2026-11-10).
- Q: Como a pessoa é avisada quando o arquivo é liberado? → A: pela notificação do aplicativo, o mesmo mecanismo da DOC-066 c3; a frase do ARQ 02.9 passa a dizer, por exemplo, "Você será avisado nas notificações quando o arquivo for liberado" (DOC-076 q2, Bee, 2026-11-10). *(Substituída pela DEC-060 q1, pela DEC-065 q1 e pela DEC-079 q3.)*
- Q: "Solicitar novo acesso" entra no MVP? → A: não; a UX/UI tira a ação dos frames (DOC-076 q3, Bee, 2026-11-10).
- Q: O envio mostra tempo restante? → A: não; mostra percentual e tamanho enviado ("x de y MB"), sem tempo restante (DOC-076 q4, Bee, 2026-11-10).
- Q: De onde vem o nome de quem enviou o arquivo? → A: o Serviço de Arquivos guarda só o `uploadedById`; os nomes vêm da consulta de usuários em lote do Serviço de Usuários (até 100 ids), e `getFileUploaderOptions` devolve os ids de quem enviou, com os nomes resolvidos por essa consulta (DOC-076 q5, Bee, 2026-11-10).
- Q: A nova tentativa reaproveita ou recria o registro do arquivo? → A: reaproveita o registro criado na primeira tentativa (DOC-076 q6, Bee, 2026-11-10).
- Q: Sair do envio pede confirmação? → A: não; "Cancelar" volta e mantém o rascunho no aparelho, e ao reabrir aparece "Continuar de onde parou?" (DOC-056 q5, Eduardo Kipper e Bianca Volpato, 2026-10-29). O pop-up do ARQ 02.4 deixa de ser usado. *(Substituída pela DEC-079 q2.)*

Perguntas desta sessão:

- Q: Que formatos a biblioteca de arquivos da rede aceita no MVP? → A: imagens (JPEG, PNG, WebP e HEIC, até 10 MB, ADR-015) e documentos (PDF, DOCX, XLSX, PPTX, TXT e CSV, até 25 MB, como a DEC-005); os documentos dependem da revisão do ADR-023 com antivírus obrigatório.
- Q: Quais tipos têm pré-visualização? → A: imagens, inclusive HEIC convertido para JPEG na entrada, e PDF; DOCX, XLSX, PPTX, TXT e CSV mostram "Pré-visualização indisponível", e o exemplo do ARQ 03.1 deixa de ser HEIC.
- Q: O que a etapa Detalhes pede? → A: só o nome, obrigatório, preenchido com o nome do arquivo escolhido e editável; categoria, vínculo e permissão de visualização ficam fora, e o acesso vem da pasta (SPEC-002).
- Q: O envio aceita vários arquivos de uma vez? → A: sim, no MVP; a UX/UI desenha a seleção, o andamento e o resultado por arquivo, e o plano trata o limite e a falha parcial.
- Q: A tela "Arquivo recusado" mostra o motivo da recusa? → A: não; mostra um texto genérico, por exemplo "O arquivo não passou na verificação e foi removido", com "Enviar nova versão", sem mudar o contrato.

### Sessão 2026-12-09

Respostas da PO/UX na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes):

- Q: Para onde vão os avisos fora do Chat, como o de arquivo liberado ou recusado? → A: para a SPEC-040 — Notificações do SURA; onde a DOC-076 q2 dizia "notificação do aplicativo", passa a valer a SPEC-040 (DEC-060 q1, Bee, 2026-12-09).
- Q: Quando a SPEC-040 entra? → A: depois da SPEC-028, usando o push dela; até lá, as telas não prometem aviso (DEC-060 q2, Bee, 2026-12-09).
- Q: O que a tela de resultado diz sobre o aviso até a SPEC-040? → A: não promete aviso; a pessoa vê a situação ao abrir o arquivo em "Ver arquivos", e a frase da DOC-076 q2 volta quando a SPEC-040 entregar o aviso (DEC-065 q1, Bee, 2026-12-09). *(Corrigida, na tela de resultado, pela DEC-079 q3.)*
- Q: Os frames de arquivo recusado e indisponível precisam mudar? → A: não; o ARQ 01.21 (recusado) e o ARQ 01.30 (indisponível) cobrem os dois casos como estão, sem o motivo da recusa (DEC-065 q2, Bee, 2026-12-09).
- Q: A SPEC-001 se divide? → A: não; segue como uma spec só, e só a História 6, com o FR-021, sai dela e vira um PR de `docs/` (DEC-065 q3, Bee, 2026-12-09).
- Q: Quando entra o download de documento? → A: numa spec própria, depois da contratação do antivírus; até lá, a SPEC-001 e a SPEC-029 não oferecem "baixar" (DEC-065 q4, Bee, 2026-12-09).
- Q: Quem entrega a operação de URLs de leitura em lote da DEC-025 q2? → A: a SPEC-001 (DEC-065 q5, Bee, 2026-12-09).
- Q: O que acontece quando a pessoa escolhe mais de 10 arquivos? → A: um frame no padrão do ARQ 01.12 (Alert) mantém os 10 primeiros e informa "Você pode enviar até 10 arquivos por vez", e o limite aparece escrito junto dos formatos aceitos no ARQ 01.01; o frame fica com a UX/UI (DEC-079 q1, Bee, 2026-12-09).
- Q: "Cancelar" mantém rascunho? → A: não; a SPEC-001 entrega "Cancelar" sem pop-up e sem rascunho, e o ARQ 01.18 e o cenário do rascunho saem dela até existir o mecanismo de rascunho, com o parecer do Jurídico (DEC-079 q2, Bee, 2026-12-09).
- Q: O que a tela de resultado mostra até a SPEC-040? → A: a situação de cada arquivo enquanto está aberta (ARQ 01.19 a 01.22), e o ARQ 01.19 diz que o arquivo aparece em "Ver arquivos" quando for liberado; isso corrige a DEC-065 q1 nesse ponto (DEC-079 q3, Bee, 2026-12-09).

## Dependências entre specs

Dependências declaradas neste `spec.md` com specs que ainda não têm merge na `dev`:

- SPEC-002 — Acesso por pastas: o acesso ao arquivo vem da pasta (FR-006), o que vale para a pré-visualização e para as opções do filtro "Responsável pelo envio" (confirmar na trilha de specs).
- SPEC-040 — Notificações do SURA: o aviso de arquivo liberado ou recusado fora da tela depende dela (DEC-060 q1 e q2) e não é entregue nesta spec; nenhuma tela desta spec depende dela (confirmar na trilha de specs).

## Telas e frames do Figma

Frames da página SPEC 001 — ENVIO E PRÉVIA DE ARQUIVO, seção Mobile, do arquivo WIREFRAME ([página](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3106-4590)). Os frames trazem os textos e os estados de cada tela; esta spec não copia propriedades visuais. Onde o frame diverge da Especificação de UX/UI — Arquivos, vale o frame, e a especificação é atualizada no PR de `docs/` que recebe a antiga História 6 (DEC-065 q3).

| Tela | Frames | Estados que se aplicam | Depende de |
| --- | --- | --- | --- |
| Envio, etapas | [ARQ 01.01 · Arquivo (inicial)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3106-4593), [ARQ 01.02 · Vários arquivos escolhidos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3106-4724), [ARQ 01.03 · Detalhes (um arquivo)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3106-4864), [ARQ 01.04 · Detalhes (vários arquivos)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3106-4952), [ARQ 01.05 · Revisão (um arquivo)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3106-5080), [ARQ 01.06 · Revisão (vários arquivos)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3106-5185) | Inicial, preenchido | — |
| Envio, erros de validação | [ARQ 01.07 · Nenhum arquivo escolhido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3106-5286), [ARQ 01.08 · Tipo não aceito](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3106-5401), [ARQ 01.09 · Tamanho acima do máximo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3106-5518), [ARQ 01.10 · Nome do arquivo inválido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3106-5635), [ARQ 01.11 · Revisar dados do arquivo (erro sem campo)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3106-5726), [ARQ 01.12 · Vários arquivos, um não aceito](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3106-5833), [ARQ 01.34 · Mais de 10 arquivos escolhidos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3403-5462) (DEC-079 q1) | Erro | — |
| Envio, andamento e falha | [ARQ 01.13 · Enviando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3108-5176), [ARQ 01.14 · Enviando vários arquivos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3108-5288), [ARQ 01.15 · Falha no envio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3108-5412), [ARQ 01.16 · Falha em parte dos arquivos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3108-5523) | Carregamento, erro, offline | — |
| Envio, permissão | [ARQ 01.17 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3108-5635) | Sem permissão | — |
| Resultado da verificação | [ARQ 01.19 · Enviado e em verificação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3108-5757), [ARQ 01.20 · Arquivo liberado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3108-5822), [ARQ 01.21 · Arquivo recusado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3108-5887), [ARQ 01.22 · Resultado de vários arquivos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3108-5938) | Sucesso, em verificação, recusado | — |
| Pré-visualização | [ARQ 01.23 · Imagem](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3109-5539), [ARQ 01.24 · PDF](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3109-5600), [ARQ 01.25 · Formato sem pré-visualização](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3109-5663), [ARQ 01.26 · Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3109-5727), [ARQ 01.27 · Em verificação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3109-5771), [ARQ 01.28 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3109-5835), [ARQ 01.29 · Acesso expirado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3109-5888), [ARQ 01.30 · Arquivo indisponível](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3109-5939), [ARQ 01.31 · Erro de carregamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3109-5990) | Carregamento, preenchido, em verificação, sem permissão, acesso expirado, indisponível, erro | SPEC-002 (confirmar na trilha) |
| Responsável pelo envio | [ARQ 01.32 · Lista de arquivos — Enviado por](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3109-6041), [ARQ 01.33 · Filtros — Responsável pelo envio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3109-6194) | Preenchido | SPEC-002 (confirmar na trilha) |

Componentes do Design System, citados pelo nome (seção 12 da Especificação de UX/UI — Arquivos): Stepper (etapas), Input (nome do arquivo), Button (ações), Card (resumo e "Informações"), Badge & Chip (tipo e situação), Alert (erros e falha), Pop-Up (sem permissão e confirmação), Loader (carregando).

> **Divergência resolvida:** o pop-up "Descartar este envio?" deixou de ser usado, como diz a seção 4.2 da Especificação de UX/UI — Arquivos (DOC-056 q5), e não está na página da spec. Nesta spec, "Cancelar" volta sem pop-up e sem rascunho, e o "Continuar de onde parou?" (ARQ 14.01, da SPEC-014) fica de fora até existir o mecanismo de rascunho (DEC-079 q2). A TASK-ARQ-009, que ainda pedia o pop-up, é substituída por esta spec. Ver FR-014.

## Cenários de usuário e testes *(obrigatório)*

### História de usuário 1 - Enviar um arquivo em três etapas até a verificação (Prioridade: P1)

O colaborador com permissão de envio escolhe um ou mais arquivos, confere o nome de cada um, revisa e envia. A tela mostra o andamento do envio e, ao fim, que o arquivo está em verificação.

**Por que esta prioridade**: é o fluxo de ponta a ponta da FEAT-ARQ-001 e a base de todo o resto. As telas atuais ainda não seguem a revisão do Figma (etapas, erros, progresso e resultado).

**Teste independente**: com o Serviço de Arquivos real ou com o mock do contrato, um colaborador com permissão envia um arquivo válido e chega à tela "Enviado e em verificação".

**Cenários de aceite**:

1. **Dado** um colaborador com permissão de envio, **quando** abre o envio, **então** vê o indicador das três etapas (Arquivo, Detalhes, Revisão) com "Etapa X de 3 · cerca de 1 min", como nos frames ARQ 01.01 a 01.06.
2. **Dado** que ainda não escolheu arquivo, **quando** toca para avançar, **então** o envio não avança e mostra o erro do frame ARQ 01.07.
3. **Dado** um arquivo de tipo não aceito, **quando** o escolhe, **então** o envio não avança e mostra o erro do frame ARQ 01.08, com o nome do arquivo e o motivo.
4. **Dado** um arquivo acima do tamanho máximo, **quando** o escolhe, **então** o envio não avança e mostra o erro do frame ARQ 01.09, com o nome do arquivo e o tamanho.
5. **Dado** um nome de arquivo inválido na etapa Detalhes, **quando** tenta avançar ou enviar, **então** o campo é destacado com a mensagem dos frames ARQ 01.10 e 01.11 e a etapa não avança.
6. **Dado** a etapa Revisão com nome, tipo e tamanho corretos, **quando** toca em enviar, **então** a tela mostra o progresso do frame ARQ 01.13 (porcentagem e tamanho enviado, sem tempo restante, conforme FR-008).
7. **Dado** que o conteúdo foi recebido, **quando** o envio termina, **então** a tela mostra o frame ARQ 01.19 ("Arquivo enviado", em verificação), com o texto de que o arquivo aparece em "Ver arquivos" quando for liberado, sem prometer aviso, e com as ações "Enviar outro arquivo" e "Ver arquivos", sem ação de abrir nem de baixar o arquivo (FR-011).
8. **Dado** um colaborador sem permissão para enviar, **quando** tenta enviar, **então** vê o aviso do frame ARQ 01.17 e o envio não prossegue.
9. **Dado** vários arquivos escolhidos de uma vez, **quando** o colaborador envia, **então** cada arquivo tem o próprio nome, andamento e resultado, e a falha de um não desfaz os outros, como nos frames ARQ 01.02, 01.04, 01.06, 01.12, 01.14, 01.16 e 01.22 (FR-003).
10. **Dado** um colaborador na etapa Arquivo, **quando** escolhe mais de 10 arquivos de uma vez, **então** o envio mantém os 10 primeiros e informa "Você pode enviar até 10 arquivos por vez", como no ARQ 01.34, no padrão do ARQ 01.12 (FR-003, DEC-079 q1).
11. **Dado** um colaborador em qualquer etapa do envio, **quando** toca em "Cancelar", **então** o envio é encerrado e a tela volta sem pop-up de confirmação, sem guardar rascunho no aparelho (FR-014, DEC-079 q2).

---

### História de usuário 2 - Saber o resultado da verificação (Prioridade: P1)

Depois do envio, o colaborador vê se o arquivo foi liberado ou recusado, e o arquivo só fica disponível depois de liberado.

**Por que esta prioridade**: sem o resultado, o colaborador não sabe se o arquivo ficou disponível. A verificação hoje só começa na próxima execução da rotina, e não ao fim do envio.

**Teste independente**: enviar um arquivo válido e um arquivo que a verificação recusa, e conferir a tela de resultado de cada um.

**Cenários de aceite**:

1. **Dado** um arquivo recém-enviado, **quando** o conteúdo termina de chegar, **então** a verificação começa nesse momento, sem esperar a próxima execução da rotina periódica.
2. **Dado** um arquivo aprovado na verificação, **quando** a tela de resultado é atualizada, **então** mostra "Arquivo liberado" (ARQ 01.20), com a ação de ver o arquivo.
3. **Dado** um arquivo reprovado na verificação, **quando** a tela de resultado é atualizada, **então** mostra "Arquivo recusado" (ARQ 01.21), com a ação "Enviar nova versão", que é um novo envio simples (FR-012).
4. **Dado** um arquivo sem resultado de verificação no prazo do ADR-023, **quando** o prazo termina, **então** o arquivo não é liberado e a tela mostra o estado recusado.
5. **Dado** um arquivo em verificação, **quando** qualquer pessoa tenta visualizá-lo ou baixá-lo, **então** o acesso é negado, e o arquivo nunca é apresentado como liberado antes de o sistema informar a liberação.

---

### História de usuário 3 - Tentar de novo depois de uma falha no envio (Prioridade: P2)

Se a conexão ou o serviço falhar durante o envio, o colaborador tenta de novo sem perder o que preencheu.

**Por que esta prioridade**: o envio funciona sem isso quando a rede é estável, mas a falha é comum no celular e perder o arquivo e os dados atrapalha o uso.

**Teste independente**: simular falha de conexão no meio do envio (no mock) e conferir a tela de falha e a nova tentativa.

**Cenários de aceite**:

1. **Dado** uma falha de conexão ou de serviço durante o envio, **quando** a falha ocorre, **então** a tela mostra o frame ARQ 01.15 e mantém o arquivo escolhido e os detalhes preenchidos.
2. **Dado** a tela de falha, **quando** o colaborador toca em tentar de novo, **então** o envio recomeça com os mesmos dados e reaproveita o registro do arquivo criado na primeira tentativa (FR-009).
> O cenário 3 ("Cancelar" com rascunho no aparelho e "Continuar de onde parou?", ARQ 14.01, da SPEC-014) saiu desta spec pela DEC-079 q2 e volta quando existir o mecanismo de rascunho, com o parecer do Jurídico. "Cancelar" sem pop-up fica no FR-014 e no cenário 11 da História 1.

---

### História de usuário 4 - Pré-visualizar um arquivo liberado e entender cada estado (Prioridade: P2)

O colaborador abre um arquivo e vê o conteúdo, ou entende por que não vê.

**Por que esta prioridade**: complementa o envio, porque é por ela que o colaborador confere o arquivo liberado, mas depende de o envio e a verificação funcionarem.

**Teste independente**: abrir arquivos nos estados liberado, em verificação, sem permissão, indisponível e com acesso expirado, e conferir a tela de cada um.

**Cenários de aceite**:

1. **Dado** um arquivo liberado, de tipo com pré-visualização, **quando** o colaborador com permissão o abre, **então** vê o topo com nome, tipo e data de envio, a área de pré-visualização e o bloco "Informações" (ARQ 01.23 para imagem e ARQ 01.24 para PDF).
2. **Dado** um arquivo liberado de tipo sem pré-visualização, **quando** é aberto, **então** a tela mostra "Prévia indisponível" com as informações do arquivo (ARQ 01.25).
3. **Dado** um arquivo em verificação, **quando** é aberto, **então** nenhum conteúdo é exibido e a tela mostra o frame ARQ 01.27.
4. **Dado** que a consulta está em andamento, **quando** a tela abre, **então** mostra o estado de carregamento (ARQ 01.26).
5. **Dado** um colaborador sem permissão de visualização, **quando** abre o arquivo, **então** vê o frame ARQ 01.28, com a ação "Voltar para arquivos", e não recebe o conteúdo.
6. **Dado** que o acesso temporário (15 minutos, ADR-015) expirou, **quando** o prazo termina, **então** o conteúdo deixa de ser exibido e a tela mostra o frame ARQ 01.29, sem a ação "Solicitar novo acesso" (FR-017).
7. **Dado** um arquivo inexistente ou removido, **quando** é aberto, **então** vê o frame ARQ 01.30.
8. **Dado** uma falha de conexão ou de serviço ao carregar, **quando** a tela abre, **então** vê o frame ARQ 01.31, com a ação "Tentar novamente".

---

### História de usuário 5 - Ver quem enviou o arquivo (Prioridade: P3)

As telas mostram "Enviado por <nome>" e o filtro "Responsável pelo envio" mostra os colaboradores. Hoje o contrato devolve só o identificador do responsável, e as opções do filtro vêm vazias com o serviço real.

**Por que esta prioridade**: é dado de apoio à lista e à busca, e não bloqueia o envio nem a pré-visualização.

**Teste independente**: com arquivos enviados por colaboradores diferentes, conferir o nome nos resultados e as opções do filtro.

**Cenários de aceite**:

1. **Dado** arquivos enviados por colaboradores no alcance de quem consulta, **quando** a lista ou o detalhe é carregado, **então** o nome do responsável pelo envio aparece ("Enviado por", ARQ 01.32), resolvido pela consulta de usuários em lote (FR-020).
2. **Dado** que há arquivos enviados no alcance de quem consulta, **quando** o filtro "Responsável pelo envio" é aberto, **então** as opções não vêm vazias (ARQ 01.33).
3. **Dado** a foto de perfil de outra pessoa, liberada e com vínculo de perfil vigente, **quando** qualquer pessoa autenticada, com sessão ativa, pede as URLs de leitura em lote, **então** recebe a URL dessa foto, válida por 15 minutos, sem precisar de permissão `files.*`; a foto trocada, sem vínculo vigente, não é entregue (FR-022; revisão de 2026-12-09 do [ADR-049](../../docs/02-arquitetura/adrs/ADR-049-foto-nas-listas-de-pessoas.md), item 3).

---

### História de usuário 6 - Registrar no acervo as decisões de Arquivos *(retirada)*

> Esta história, com o FR-021 e o SC-008, saiu da spec pela DEC-065 q3 e vira um PR próprio de `docs/`, que registra no acervo (FEAT-ARQ-001, FEAT-ARQ-002, FEAT-ARQ-007, Especificações de UX/UI de Arquivos, Estrutura Organizacional e Usuários e contrato) as decisões desta spec, com quem decidiu e a data. Os identificadores US6, FR-021 e SC-008 não são reaproveitados.

---

### Casos de borda

- O colaborador perde a conexão com o envio em andamento: ver História 3.
- Num envio de vários arquivos, parte deles falha, é recusada no tipo ou no tamanho ou é recusada na verificação: os demais seguem, e cada arquivo mostra o próprio resultado (FR-003).
- O colaborador fecha o aplicativo durante o envio ou durante a verificação: o arquivo continua em verificação e só aparece em "Ver arquivos" depois de liberado (DEC-079 q3; ver FR-011).
- O arquivo é escolhido com tipo aceito, mas o conteúdo real não corresponde ao tipo declarado: o servidor recusa na verificação, e a tela mostra "Arquivo recusado" (FEAT-ARQ-001).
- O registro do arquivo da biblioteca é criado, mas o conteúdo nunca chega: o registro, que continua em quarentena sem verificação pedida, é removido 24 horas depois da criação. O arquivo da biblioteca liberado não é removido por falta de vínculo (revisão de 2026-12-09 do [ADR-015](../../docs/02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md)). A nova tentativa reaproveita o registro da primeira (FR-009).
- A verificação termina com a tela de resultado aberta ou depois de o colaborador sair dela (ver FR-011).
- Dois formatos de "Sem permissão" convivem: o do envio (ARQ 01.17) e a tela da pré-visualização (ARQ 01.28), cada um no seu contexto.
- Um arquivo HEIC é convertido para JPEG na entrada (ADR-015) e tem pré-visualização como imagem; por isso o ARQ 01.25 usa um XLSX como exemplo (FR-018).
- Um documento (DOCX, XLSX, PPTX, TXT ou CSV) liberado não tem pré-visualização nem download nesta spec: a pessoa vê só as informações do arquivo (FR-018 e FR-019).

## Requisitos *(obrigatório)*

### Requisitos funcionais

**Envio**

- **FR-001**: O envio DEVE ter três etapas (Arquivo, Detalhes e Revisão), com indicador de etapas, "Etapa X de 3 · cerca de 1 min" e barra de ação fixa (Cancelar ou Voltar e Continuar ou Enviar arquivo), como nos frames ARQ 01.01 a 01.06.
- **FR-002**: A etapa Arquivo DEVE mostrar a área de seleção, os formatos aceitos, o tamanho máximo e o limite de 10 arquivos por vez, escrito junto dos formatos aceitos (DEC-079 q1; "Você pode escolher até 10 arquivos de uma vez", no ARQ 01.01), e DEVE impedir o avanço sem arquivo escolhido (ARQ 01.07).
- **FR-003**: O envio DEVE aceitar vários arquivos de uma vez. Cada arquivo DEVE ter o próprio nome na etapa Detalhes, a própria validação de tipo e tamanho, o próprio andamento e o próprio resultado de verificação, e a falha de um arquivo NÃO DEVE desfazer os que já foram enviados. A seleção de vários arquivos, o andamento e o resultado por arquivo estão nos frames ARQ 01.02, 01.04, 01.06, 01.12, 01.14, 01.16 e 01.22. O envio DEVE aceitar até 10 arquivos por vez: quando a pessoa escolhe mais de 10, o envio DEVE manter os 10 primeiros e informar "Você pode enviar até 10 arquivos por vez", no ARQ 01.34, no padrão do ARQ 01.12 (Alert) (DEC-079 q1). O tratamento técnico da falha parcial fica no plano.
- **FR-004**: A biblioteca de arquivos da rede DEVE aceitar imagens (JPEG, PNG, WebP e HEIC, até 10 MB, como no ADR-015) e documentos (PDF, DOCX, XLSX, PPTX, TXT e CSV, até 25 MB, a mesma lista da DEC-005), sem ZIP nem executáveis. Os frames ARQ 01.01, 01.08 e 01.09 mostram essa lista. Os documentos só podem ser liberados depois da revisão do ADR-023 (ou de um ADR novo) com antivírus obrigatório, porque o reprocessamento que protege as imagens não os cobre. Cada tipo novo exige validação própria (ADR-023).
- **FR-005**: O aplicativo DEVE conferir o tipo e o tamanho antes de enviar e DEVE mostrar, no erro, o nome do arquivo e o motivo (ARQ 01.08 e 01.09); o servidor DEVE conferir de novo. O erro de validação sem campo identificado DEVE mostrar a mensagem do frame ARQ 01.11.
- **FR-006**: A etapa Detalhes DEVE mostrar o nome do arquivo, preenchido com o nome do arquivo escolhido e editável, e DEVE recusar nome vazio ou inválido com a mensagem do frame ARQ 01.10. O nome é o único detalhe do envio e é obrigatório; categoria, vínculo e permissão de visualização NÃO são campos do envio, e o acesso ao arquivo vem da pasta (SPEC-002). O responsável pelo envio e a data são registrados pelo sistema e não são campos.
- **FR-007**: A etapa Revisão DEVE mostrar nome, tipo e tamanho do arquivo antes do envio (ARQ 01.05 e 01.06).
- **FR-008**: Durante o envio, a tela DEVE mostrar "Enviando arquivo…", a porcentagem e o tamanho enviado, e o botão DEVE ficar bloqueado. O progresso DEVE vir do próprio serviço de envio e DEVE poder ser reproduzido, junto com a falha, no ambiente de mocks (ADR-021). A tela NÃO DEVE mostrar tempo restante, como no ARQ 01.13 (DOC-076 q4).
- **FR-009**: Depois de uma falha, a tela DEVE mostrar o frame ARQ 01.15 (ou o ARQ 01.16, quando só parte dos arquivos falha), manter o arquivo e os detalhes e oferecer nova tentativa, que DEVE reaproveitar o registro do arquivo criado na primeira tentativa (DOC-076 q6). A validade da URL de escrita e a emissão de uma nova URL quando a anterior tiver expirado ficam no plano.
- **FR-010**: O sistema DEVE iniciar a verificação do arquivo ao fim do envio do conteúdo, sem esperar a próxima execução da rotina periódica, e DEVE manter o arquivo sem liberação quando não houver resultado no prazo do ADR-023 (sem liberação por omissão). O mecanismo e o papel futuro da rotina periódica (mantida como contingência ou removida) ficam no plano.
- **FR-011**: A tela de resultado DEVE mostrar os estados "Enviado e em verificação" (ARQ 01.19), "Arquivo liberado" (ARQ 01.20) e "Arquivo recusado" (ARQ 01.21), e o resultado de vários arquivos (ARQ 01.22), com as ações de cada frame: "Enviar outro arquivo" e "Ver arquivos"; "Ver arquivo"; e a ação de novo envio. Enquanto está aberta, a tela de resultado DEVE mostrar a situação de cada arquivo, e o ARQ 01.19 DEVE dizer que o arquivo aparece em "Ver arquivos" quando for liberado (DEC-079 q3). A tela NÃO DEVE prometer aviso: depois de sair dela, a pessoa vê a situação ao abrir o arquivo em "Ver arquivos" (DEC-065 q1). O aviso de arquivo liberado ou recusado fora da tela é da SPEC-040 — Notificações do SURA, que entra depois da SPEC-028 e usa o push dela (DEC-060 q1 e q2); a frase da DOC-076 q2 volta quando a SPEC-040 entregar o aviso.
- **FR-012**: O resultado "Arquivo recusado" DEVE informar a recusa com o texto genérico do ARQ 01.21, "O arquivo não passou na verificação e foi removido", sem mostrar o motivo nem detalhe da verificação (Constituição, princípio IV), e o contrato NÃO muda para informar o motivo. A ação "Enviar nova versão" DEVE ser um novo envio simples, que substitui o arquivo, sem controle de versões (DOC-076 q1); o versionamento continua na FEAT-ARQ-003, com recorte `posterior`.
- **FR-013**: O colaborador sem permissão de envio DEVE ver o aviso do ARQ 01.17 e o envio NÃO DEVE prosseguir; a recusa vale no servidor (Constituição, princípio VIII).
- **FR-014**: "Cancelar" DEVE voltar sem pop-up de confirmação (DOC-056 q5; seção 4.2 da Especificação de UX/UI — Arquivos). Esta spec não guarda rascunho do envio nem mostra o "Continuar de onde parou?" (ARQ 14.01, da SPEC-014), que voltam quando existir o mecanismo de rascunho, com o parecer do Jurídico (DEC-079 q2).

**Pré-visualização**

- **FR-015**: A pré-visualização DEVE mostrar o topo (nome, tipo e data de envio), a área de pré-visualização e o bloco "Informações" (tipo e data de envio), e DEVE tratar os estados carregando, formato sem pré-visualização, em verificação, sem permissão (com "Voltar para arquivos"), acesso expirado, arquivo indisponível e erro de carregamento (com "Tentar novamente"), como nos frames ARQ 01.23 a 01.31.
- **FR-016**: Um arquivo em verificação NÃO DEVE ser aberto na pré-visualização nem emitir acesso de leitura (ADR-023), e o acesso de leitura NÃO DEVE ser guardado além de 15 minutos (ADR-015); expirado o acesso, o conteúdo DEVE deixar de aparecer.
- **FR-017**: A ação "Solicitar novo acesso" NÃO faz parte do MVP, e o ARQ 01.29 não a oferece (DOC-076 q3).
- **FR-018**: A pré-visualização DEVE mostrar imagens (JPEG, PNG e WebP, e HEIC, que a conversão do ADR-015 transforma em JPEG na entrada, também nos arquivos da rede) e PDF. DOCX, XLSX, PPTX, TXT e CSV DEVEM mostrar "Prévia indisponível" com as informações do arquivo (ARQ 01.25, com um XLSX como exemplo).
- **FR-019**: O download do arquivo NÃO faz parte desta spec; nenhuma ação de baixar é oferecida. O download de documento fica para uma spec própria, depois da contratação do antivírus (DEC-065 q4).
- **FR-022**: O sistema DEVE entregar a operação de URLs de leitura em lote da DEC-025 q2, com o acesso temporário de 15 minutos do FR-016 (DEC-065 q5). A foto de perfil de outra pessoa, liberada e com vínculo de perfil vigente, DEVE ser entregue a qualquer pessoa autenticada com sessão ativa, sem permissão `files.*`, e a foto sem vínculo vigente NÃO DEVE ser entregue (revisão de 2026-12-09 do [ADR-049](../../docs/02-arquitetura/adrs/ADR-049-foto-nas-listas-de-pessoas.md), item 3). O contrato da operação fica no plano.

**Responsável pelo envio**

- **FR-020**: O sistema DEVE entregar o nome do responsável pelo envio e as opções do filtro "Responsável pelo envio" (ARQ 01.32 e 01.33): o Serviço de Arquivos guarda só o `uploadedById`, `getFileUploaderOptions` devolve os ids de quem enviou, e os nomes vêm da consulta de usuários em lote do Serviço de Usuários, até 100 ids por consulta (DOC-076 q5; ADR-001).

**Registro das decisões**

- **FR-021**: *(Retirado pela DEC-065 q3.)* O registro no acervo das decisões desta spec sai daqui, com a História 6, e vira um PR próprio de `docs/`.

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
- **SC-004**: Em até 15 minutos depois do envio do conteúdo, todo arquivo está liberado ou recusado, e nenhum arquivo em verificação é visto ou aberto antes da liberação.
- **SC-005**: Cada um dos estados da pré-visualização (ARQ 01.23 a 01.31) aparece na situação correspondente e é coberto por um teste ou por uma verificação manual registrada na descrição do PR de implementação.
- **SC-006**: Com o acesso temporário expirado, 100% das tentativas de continuar a ver o conteúdo caem no estado "acesso expirado".
- **SC-007**: Cada cenário de aceite desta spec tem ao menos um teste automatizado ou, quando visual, uma verificação manual registrada (Constituição, princípio VI).
- **SC-008**: *(Retirado com a História 6 e o FR-021 pela DEC-065 q3; vai para o PR de `docs/`.)*

## Premissas

- O envio e a pré-visualização continuam no fluxo de duas etapas do ADR-015: o registro do arquivo e, depois, o conteúdo enviado direto ao armazenamento privado, sem passar pelos serviços. O "como" fica no plano.
- A permissão para enviar é `files.files.create` e para visualizar é `files.files.read`, conforme o contrato e a Especificação de UX/UI — Arquivos.
- Os textos e os estados das telas seguem a Especificação de UX/UI — Arquivos e os frames da página SPEC 001 do WIREFRAME. Onde houver divergência entre as duas fontes (por exemplo "Continuar" nos frames e "Próximo" na especificação, ou "Prévia indisponível" e "Pré-visualização indisponível"), vale o frame.
- Esta spec não usa rascunho do envio (DEC-079 q2). O aviso "Rascunho salvo" e o rascunho seguem a seção 4.5 da Especificação de UX/UI — Estrutura Organizacional e a TASK-ORG-064; a cópia do arquivo escolhido guardada no aparelho depende da avaliação do Jurídico (LGPD), pendente na Especificação de UX/UI — Arquivos. O rascunho e o "Continuar de onde parou?" voltam com a SPEC-014 (ARQ 14.01, da SPEC-014).
- O aviso de arquivo liberado ou recusado fora da tela depende da SPEC-040 — Notificações do SURA, que entra depois da SPEC-028 e usa o push dela (DEC-060 q1 e q2). Até lá, as telas desta spec não prometem aviso.
- A busca não devolve arquivo em verificação ([DEC-011](https://suricatotask.lovable.app/decisoes), q1), e a lista e a busca ficam na TASK-ARQ-008, fora desta spec.
- Mudanças no contrato de Arquivos (nome do responsável, motivo da remoção, validade da URL de escrita, disparo da verificação) entram no PR do plano, antes da implementação (Constituição, princípio II). Esta spec não altera o contrato.
- O aplicativo é o único cliente nesta entrega; o cliente não tem regra de negócio, e a regra vale no servidor (Constituição, princípio VIII).
- Depende do Serviço de Usuários para o nome do responsável pelo envio, e da TASK-DOC-056 para o padrão de etapas.
- O envio de documentos (FR-004) depende da revisão do ADR-023, ou de um ADR novo, com antivírus obrigatório, decisão de mão única que precisa de merge antes do código que libera documentos. A mesma revisão destrava os documentos do Chat (DEC-005).
