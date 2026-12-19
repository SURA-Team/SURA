# Especificação da funcionalidade: Acesso por pastas em Arquivos

**Branch da spec**: `feat/SPEC-002-acesso-por-pastas`

**Tarefa no Suricato**: SPEC-002 — Acesso por pastas em Arquivos

**Criada em**: 2026-11-23

**Entrada**: descrição de quem pediu: "Acesso por pastas em Arquivos. Use como base as Tasks TASK-DOC-082 (docs/09-tasks/), a referência FEAT-ARQ-004 e 005 e as decisões já registradas no acervo. Descreva só o que ainda falta fazer, sem repetir o que já está entregue."

## Referências do acervo

- [TASK-DOC-082 — Definir o acesso por pastas em Arquivos](../../docs/09-tasks/documentacao/task-doc-082-definir-o-acesso-por-pastas-em-arquivos.md), que registra as decisões do Tech Lead de 2026-10-28 e as pendências. Esta spec a substitui.
- [FEAT-ARQ-004 — Organização em pastas e etiquetas](../../docs/03-modulos/arquivos/features/feat-arq-004-organizacao-em-pastas-e-etiquetas.md) e [FEAT-ARQ-005 — Permissões de visualização de pastas e arquivos](../../docs/03-modulos/arquivos/features/feat-arq-005-permissoes-de-visualizacao.md). Esta spec cobre as pastas, as subpastas e o acesso a elas. Etiquetas e cópia de arquivos, pendências da FEAT-ARQ-004, ficam fora.
- [Matriz de Permissões — Arquivos](../../docs/03-modulos/arquivos/matriz-de-permissoes.md), seção 3 (Acesso por pastas, com `PENDENTE`) e seção 4 (arquivos de recursos ficam fora das pastas).
- [Contrato OpenAPI de Arquivos](../../docs/04-contratos/openapi/arquivos.openapi.yaml), que hoje não tem pastas nem acesso por pasta: só `files.files.read` e `files.files.create`, ambas sem escopo.
- [ADR-003](../../docs/02-arquitetura/adrs/ADR-003-armazenamento-de-arquivos-no-amazon-s3.md) (o Serviço de Arquivos guarda as permissões), [ADR-007](../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) (vocabulário de escopo, que não muda), [ADR-008](../../docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md) (auditoria), [ADR-019](../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) (resposta de acesso negado) e [ADR-030](../../docs/02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md) (o `admin` recebe todas as permissões).
- [Especificação de UX/UI — Arquivos](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-arquivos.md), que trata pastas e permissões por pasta como recorte `posterior` e deixa pendente quem visualiza cada arquivo.
- [TASK-DOC-083 — Definir os responsáveis de propriedade e de setor](../../docs/09-tasks/documentacao/task-doc-083-definir-os-responsaveis-de-propriedade-e-de-setor.md) e [ADR-036](../../docs/02-arquitetura/adrs/ADR-036-permissoes-dos-responsaveis-do-setor-na-propriedade.md), de que depende a definição de "responsável da unidade".

### Já decidido e fora do que esta spec reabre

Decisões do Tech Lead de 2026-10-28 (TASK-DOC-082), que esta spec transforma em comportamento:

- duas camadas: a permissão `files.*` do perfil diz o que a pessoa pode fazer, e o acesso à pasta diz onde; só age quem tem as duas. O vocabulário de escopo do ADR-007 não muda e as permissões `files.*` seguem sem escopo;
- só os responsáveis da unidade dona criam pastas e subpastas, e ainda precisam de `files.files.create` (revisão de 2026-12-09 do ADR-054, `DEC-080` q2, que substitui "quem tem `files.files.create` cria pastas"); subpastas existem e o acesso não é herdado, salvo o de emergência do `admin` (revisão de 2026-12-13);
- a pasta criada em uma propriedade (hotel) é da propriedade; a criada na sede é do setor de quem a cria; a subpasta é da unidade dona da pasta-mãe (`DEC-080` q1);
- no hotel, os responsáveis da propriedade acessam todas as pastas dela; na sede, os responsáveis do setor acessam todas as pastas e subpastas do setor, outro setor não acessa, e o responsável da propriedade-sede não acessa as pastas dos setores;
- os responsáveis da unidade dona concedem e retiram o acesso, por perfil e por unidade (setor ou propriedade); acesso individual só como exceção, com motivo e data de validade obrigatórios, e vence sozinho;
- nível de acesso único: quem acessa a pasta faz o que as permissões `files.*` do perfil permitem;
- uma permissão própria da Diretoria dá acesso às pastas de todos os setores e propriedades e não entra no acesso implícito do `admin`;
- o `admin` não acessa o conteúdo das pastas; para manutenção, usa o acesso de emergência (motivo informado, abertura imediata, prazo fixo do sistema, aviso aos responsáveis da unidade, tudo na auditoria), que vale para a pasta e as subpastas dela;
- arquivos vinculados a um recurso (foto da propriedade ou do usuário) ficam fora das pastas e seguem a autorização do serviço dono do recurso.

## Esclarecimentos

### Sessão 2026-12-04

- Q: Por quanto tempo vale o acesso de emergência do `admin`? → A: 1 hora; depois, o `admin` abre outro acesso, com novo motivo e novo aviso aos responsáveis.
- Q: O que acontece com os arquivos e as subpastas ao excluir uma pasta? → A: só a pasta vazia pode ser excluída; com arquivos ou subpastas, a exclusão é recusada com aviso do que falta tirar.
- Q: Um arquivo pode ter acesso diferente do da pasta em que está? → A: sim. Primeiro a resposta foi "só por pasta"; ao ver que a UX/UI já desenhou o ARQ 10.3 ("Arquivo com permissão própria"), a resposta mudou para pasta e arquivo. O arquivo segue a pasta por padrão ("Seguir a pasta", ARQ 10.2); desligado, passa a ter acesso próprio, que substitui o da pasta (ARQ 10.3).
- Q: Quais são os frames das telas desta spec? → A: os da página PÓS-MVP do WIREFRAME: pastas (ARQ 04 a 05.6) e permissões (ARQ 10 a 10.9). Acesso individual, acesso de emergência e o aviso de emergência ainda não têm frame. *(Superada: os frames desta spec estão agora na página SPEC 002 — ACESSO POR PASTAS, inclusive os de acesso individual, ARQ 02.29 a 02.34, os de acesso de emergência, ARQ 02.35 a 02.42, e os do aviso aos responsáveis, ARQ 02.43 e 02.44; ver "Telas e frames do Figma".)*

### Sessão 2026-12-09

- Q: Como fica a ordem da spec diante do perfil único do MVP? → A: a implementação da SPEC-002 espera existir um perfil além do administrador; o planejamento segue normalmente. (DEC-066 q1, Bee, 2026-12-09)
- Q: Entram os quadros que os frames desenham sem requisito? → A: entram "Arquivos fora de pastas" (ARQ 02.01) e renomear pasta (ARQ 02.09 e 02.12, com o item no histórico). Sai a contagem de pessoas com o efeito antes de salvar (ARQ 02.17, 02.23, 02.24 e 02.28), e a UX/UI tira isso dos frames. (DEC-066 q2, Bee, 2026-12-09)
- Q: Quem cria pastas e subpastas? → A: só os responsáveis da unidade dona, que ainda precisam de `files.files.create`; quem cria já acessa a pasta pelo acesso implícito dos responsáveis, sem concessão automática, e o botão de criar pasta só aparece para quem pode criar. (DEC-080 q2, Eduardo Kipper, 2026-12-09)
- Q: De que unidade é a subpasta? → A: da unidade dona da pasta-mãe. (DEC-080 q1, Eduardo Kipper, 2026-12-09)
- Q: Com que acesso começa o arquivo que passa a ter acesso próprio? → A: com uma cópia das concessões vigentes da pasta, que os responsáveis então ajustam. (DEC-080 q3, Eduardo Kipper, 2026-12-09)
- Q: Onde aparece a subpasta que a pessoa acessa sem acessar a pasta-mãe? → A: no início de Arquivos, junto das pastas da raiz, sem o caminho nem o nome da pasta-mãe, e com o nome da unidade dona. (DEC-081 q1, Bee, 2026-12-09)
- Q: O nome da pasta pode se repetir? → A: não no mesmo nível, sem diferenciar maiúsculas de minúsculas: na raiz, entre as pastas da mesma unidade dona; na subpasta, entre as irmãs, com a mensagem do ARQ 02.11. (DEC-081 q2, Bee, 2026-12-09)
- Q: Em que pasta fica o arquivo enviado? → A: o envio iniciado dentro de uma pasta grava nela; o iniciado na raiz vai para "Arquivos fora de pastas", com o nome da pasta de destino na etapa Detalhes. A UX/UI desenha esse ponto de partida. (DEC-066 q3, Bee, 2026-12-09)

### Sessão 2026-12-13

- Q: O acesso de emergência do `admin` vale para as subpastas? → A: sim, para todas as subpastas da pasta aberta, em qualquer nível, no mesmo prazo de 1 hora. (Eduardo Kipper, Tech Lead, 2026-12-13; ADR-054, item 5)

### Sessão 2026-12-19

- Q: Como o `admin` chega à pasta em que vai abrir o acesso de emergência, se a listagem só traz o que a pessoa acessa? → A: no início de Arquivos, ele vê o nome e a unidade dona das pastas da raiz, com cadeado, sem conteúdo nem contagem; o toque leva ao ARQ 02.35. Não há frame próprio dessa lista: a UX/UI informou que não consegue desenhar a tempo e aprovou a sugestão. (UX/UI e PO; Tech Lead, 2026-12-19; ADR-054, item 5)

## Dependências entre specs

Dependências declaradas neste `spec.md` com specs que ainda não têm merge na `dev`:

- SPEC-013 — Responsáveis de propriedade e de setor (TASK-DOC-083, citada nas Premissas como "Responsáveis de propriedade e de setor"): a definição de responsável da propriedade e do setor, que cria pastas, tem o acesso implícito, concede e retira o acesso e recebe o aviso do acesso de emergência (confirmar na trilha de specs).

## Telas e frames do Figma

Frames da página SPEC 002 — ACESSO POR PASTAS, seção Mobile, do arquivo WIREFRAME ([página](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3110-4590)). Os frames trazem os textos e os estados de cada tela; esta spec não copia propriedades visuais.

| Tela | Frames | Estados que se aplicam | Depende de |
| --- | --- | --- | --- |
| Pastas e subpastas | [ARQ 02.01 · Início com pastas](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3110-4593), [ARQ 02.02 · Conteúdo (pastas e arquivos)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3110-4748), [ARQ 02.03 · Vazia](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3110-4875), [ARQ 02.04 · Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3110-4942), [ARQ 02.05 · Nenhum resultado na busca](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3110-5016), [ARQ 02.06 · Erro de carregamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3110-5087), [ARQ 02.07 · Sem acesso à pasta](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3110-5140), [ARQ 02.08 · Visão da Diretoria](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3110-5193), [ARQ 02.49 · Subpasta sem acesso à pasta-mãe](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3403-7386) (`DEC-081` q1) | Inicial, carregamento, preenchido, vazio, nenhum resultado, erro, sem permissão (sem acesso à pasta), visão da Diretoria | SPEC-013 (confirmar na trilha) |
| Criar, renomear e excluir pasta | [ARQ 02.09 · Ações da pasta](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3110-5303), [ARQ 02.10 · Nova pasta](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3110-5622), [ARQ 02.11 · Nome já existe](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3110-5646), [ARQ 02.12 · Renomear pasta](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3110-5674), [ARQ 02.13 · Excluir pasta — Confirmação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3110-5698), [ARQ 02.14 · Excluir pasta — Recusada](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3110-5717), [ARQ 02.15 · Sem permissão — Organizar pastas](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3110-5729), [ARQ 02.16 · Pasta criada](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3110-5464) | Preenchido, erro de validação, confirmação, exclusão recusada (pasta com conteúdo), sem permissão, sucesso | SPEC-013 (confirmar na trilha) |
| Acesso à pasta | [ARQ 02.17 · Preenchido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3111-5249), [ARQ 02.18 · Só a unidade dona](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3111-5371), [ARQ 02.19 · Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3111-5451), [ARQ 02.20 · Erro de carregamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3111-5531), [ARQ 02.21 · Somente leitura](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3111-5610), [ARQ 02.22 · Conceder por perfil ou unidade](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3111-5079), [ARQ 02.23 · Retirar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3111-5715), [ARQ 02.24 · Salvando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3111-5720), [ARQ 02.25 · Falha ao salvar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3111-5849), [ARQ 02.26 · Acesso salvo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3111-5971) | Carregamento, preenchido, vazio (só a unidade dona), erro, sem permissão para gerir, confirmação (retirada), salvando, falha ao salvar, sucesso | SPEC-013 (confirmar na trilha) |
| Acesso do arquivo | [ARQ 02.27 · Seguindo a pasta](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3111-6053), [ARQ 02.28 · Acesso próprio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3111-6155) | Seguindo a pasta, acesso próprio | SPEC-013 (confirmar na trilha) |
| Acesso individual (exceção) | [ARQ 02.29 · Formulário](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3112-5611), [ARQ 02.30 · Motivo e validade obrigatórios](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3112-5696), [ARQ 02.31 · Salvando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3112-5784), [ARQ 02.32 · Falha ao salvar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3112-5874), [ARQ 02.33 · Concedido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3112-5955), [ARQ 02.34 · Vencido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3112-6028) | Inicial, erro de validação, salvando, falha ao salvar, sucesso (concedido), vencido | SPEC-013 (confirmar na trilha) |
| Acesso de emergência do `admin` | [ARQ 02.35 · Pasta negada ao admin](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3112-6108), [ARQ 02.36 · Motivo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3112-6169), [ARQ 02.37 · Motivo obrigatório](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3112-6244), [ARQ 02.38 · Abrindo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3112-6323), [ARQ 02.39 · Falha ao abrir](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3112-6403), [ARQ 02.40 · Acesso aberto](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3112-6478), [ARQ 02.41 · Acesso encerrado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3112-6567), [ARQ 02.42 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3112-6633) | Sem permissão (conteúdo negado ao `admin`), inicial, erro de validação, carregamento (abrindo), erro (falha ao abrir), acesso aberto com o tempo restante, acesso encerrado | — |
| Aviso aos responsáveis | [ARQ 02.43 · Notificação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3112-6638), [ARQ 02.44 · Detalhe do acesso de emergência](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3112-6698) | Preenchido | SPEC-013 (confirmar na trilha) |

O aviso 'Rascunho salvo' (SPEC-014) foi ocultado dos frames de entrega desta spec (ARQ 02.45 a 02.48, do envio com a pasta de destino), conforme as Regras para telas do SURA (E2). Não implementar.

Mover e copiar arquivos, etiquetas, alterar e excluir arquivo ficam fora desta spec.

> **A desenhar (UX/UI, `DEC-066`):** (1) a UX/UI tira dos frames ARQ 02.17, 02.23, 02.24 e 02.28 a contagem de pessoas que acessam a pasta e o efeito da mudança antes de salvar ("Hoje 41 pessoas acessam", "Com a mudança: 27 pessoas"), que não entram nesta spec (q2); (2) a UX/UI desenha o ponto de partida do envio, dentro de uma pasta ou na raiz de Arquivos, e o nome da pasta de destino na etapa Detalhes (q3, FR-021). A subpasta que a pessoa acessa sem acessar a pasta-mãe já tem frame, o ARQ 02.49 (`DEC-081` q1, FR-022). Até lá, a tela segue o comportamento descrito nesta spec.

> **Sem frame (2026-12-19):** o início de Arquivos do `admin` com as pastas trancadas (FR-024) usa a linha de pasta do ARQ 02.01, com o cadeado no lugar da seta.

> **Divergência resolvida:** os frames antigos de permissões mostravam o perfil Administrador como "Sempre vê todos os arquivos", concediam acesso só por perfil e não refletiam a regra de só excluir pasta vazia. Os frames novos seguem as decisões de 2026-10-28: o conteúdo é negado ao `admin` (ARQ 02.35, FR-011), a concessão é por perfil, por unidade e, como exceção, por pessoa (ARQ 02.17 e 02.22, FR-006 e FR-007), e a exclusão de pasta com conteúdo é recusada (ARQ 02.14, FR-017).

> **Frame sem requisito — resolvido (`DEC-066` q2):** renomear pasta (ARQ 02.09 e 02.12), com a mudança no histórico, entra na FR-019; a lista "Arquivos fora de pastas" no início de Arquivos (ARQ 02.01) entra na FR-020; a contagem de pessoas que acessam a pasta e o efeito da mudança antes de salvar (ARQ 02.17, 02.23, 02.24 e 02.28) saem, e a UX/UI os tira dos frames.

## Cenários de usuário e testes *(obrigatório)*

### História de usuário 1 - Criar pastas e subpastas da unidade e enxergar só o que é permitido (Prioridade: P1)

Os responsáveis da unidade dona, com `files.files.create`, criam pastas e subpastas em Arquivos. A pasta da raiz pertence à unidade de quem a cria (a propriedade, no hotel, ou o setor, na sede), e a subpasta, à unidade dona da pasta-mãe. Quem não pode criar não vê o botão de criar pasta. Um colaborador só vê, abre e busca arquivos das pastas a que tem acesso, e só faz o que as permissões `files.*` do seu perfil permitem.

**Por que esta prioridade**: sem pasta com acesso controlado, nenhuma das demais histórias existe, e hoje quem tem `files.files.read` vê qualquer arquivo.

**Teste independente**: com dois colaboradores de unidades diferentes, um cria uma pasta e envia um arquivo; o outro não a vê na lista nem na busca e não abre o arquivo.

**Cenários de aceite**:

1. **Dado** um responsável da propriedade de um hotel, com `files.files.create`, **quando** ele cria uma pasta, **então** a pasta fica como da propriedade e é acessível aos responsáveis dessa propriedade, inclusive a quem a criou, sem concessão automática (ARQ 02.10 e 02.16).
2. **Dado** um responsável do setor Financeiro da sede, com `files.files.create`, **quando** ele cria uma pasta e, dentro dela, uma subpasta, **então** ambas são do setor Financeiro e os responsáveis do setor acessam as duas (ARQ 02.02 e 02.10).
3. **Dado** uma subpasta de uma pasta a que o colaborador tem acesso, **quando** ele não recebeu acesso à subpasta, **então** não a vê nem abre os arquivos dela (o acesso não é herdado, como avisa o ARQ 02.10).
4. **Dado** um colaborador com `files.files.read` e sem acesso a uma pasta, **quando** ele lista, busca ou tenta abrir um arquivo dela, **então** o arquivo não aparece na lista nem na busca, e a abertura direta é negada com a resposta de acesso negado do ADR-019 e a tela do ARQ 02.07.
5. **Dado** um colaborador com acesso à pasta e sem a permissão `files.files.create`, **quando** ele tenta enviar um arquivo para a pasta, **então** a ação não é executada (só age quem tem as duas camadas).
6. **Dado** um arquivo vinculado a um recurso (por exemplo, a foto da propriedade), **quando** as pastas são listadas ou o arquivo é consultado, **então** ele não aparece em nenhuma pasta e segue a autorização do serviço dono do recurso.
7. **Dado** um colaborador com `files.files.create` e acesso a uma pasta, **quando** ele inicia o envio de um arquivo dentro dessa pasta, **então** o arquivo é gravado nela, e a etapa Detalhes do envio mostra o nome da pasta de destino; **quando** ele inicia o envio na raiz de Arquivos, **então** o arquivo vai para "Arquivos fora de pastas" (FR-021).
8. **Dado** um colaborador com `files.files.read`, **quando** ele abre o início de Arquivos, **então** vê, além das pastas a que tem acesso, a lista "Arquivos fora de pastas", com os arquivos que não estão em pasta (ARQ 02.01, FR-020).
9. **Dado** uma pasta a que o colaborador tem acesso, com a permissão `files.*` da ação (FR-003), **quando** ele a renomeia, **então** o novo nome aparece na lista, e a mudança fica no histórico da pasta (ARQ 02.09 e 02.12, FR-019).
10. **Dado** um colaborador com `files.files.create` que não é responsável da unidade dona, **quando** ele abre o início de Arquivos ou uma pasta, **então** não vê o botão de criar pasta, e o pedido de criação feito direto ao servidor é negado com a resposta de acesso negado do ADR-019 (FR-001).
11. **Dado** um colaborador com acesso a uma subpasta e sem acesso à pasta-mãe, **quando** ele abre o início de Arquivos, **então** vê a subpasta junto das pastas da raiz, com o nome da unidade dona, sem o caminho nem o nome da pasta-mãe, como no ARQ 02.49 (FR-022, `DEC-081` q1).
12. **Dado** um responsável que cria ou renomeia uma pasta, **quando** o nome já existe no mesmo nível, sem diferenciar maiúsculas de minúsculas (na raiz, entre as pastas da mesma unidade dona; na subpasta, entre as irmãs), **então** a pasta não é criada nem renomeada, e a tela mostra a mensagem do ARQ 02.11 (FR-023, `DEC-081` q2).

---

### História de usuário 2 - Responsáveis da unidade concedem e retiram o acesso à pasta (Prioridade: P1)

Os responsáveis da unidade dona (propriedade ou setor) abrem o acesso da pasta e concedem ou retiram o acesso a um perfil ou a uma unidade (setor ou propriedade).

**Por que esta prioridade**: é o único jeito de uma pasta ser compartilhada além da unidade dona.

**Teste independente**: um responsável da propriedade concede a uma unidade o acesso a uma pasta e o colaborador dessa unidade passa a vê-la; ao retirar, ela some.

**Cenários de aceite**:

1. **Dado** um responsável da unidade dona, **quando** ele concede o acesso da pasta a um perfil ou a uma unidade, **então** os colaboradores desse perfil ou dessa unidade passam a ver e abrir a pasta, conforme as permissões `files.*` do perfil de cada um, e a concessão fica na auditoria e no histórico, com responsável e data (ARQ 02.22, 02.24 e 02.26; falha ao salvar no ARQ 02.25).
2. **Dado** uma concessão existente, **quando** o responsável a retira, **então** quem tinha acesso só por ela deixa de ver a pasta, e a retirada fica na auditoria; antes de retirar, a tela pede confirmação (ARQ 02.23), sem a contagem de pessoas afetadas, que saiu da spec (`DEC-066` q2).
3. **Dado** um colaborador que não é responsável da unidade dona, **quando** ele tenta conceder ou retirar acesso, **então** a ação é negada, e ele só vê quem acessa, sem as ações de dar ou tirar acesso (ARQ 02.21).
4. **Dado** um responsável de outro setor (por exemplo, o RH), **quando** ele tenta acessar ou gerir uma pasta do Financeiro, **então** é negado (ARQ 02.07).
5. **Dado** o responsável da propriedade-sede, **quando** ele tenta acessar uma pasta de setor, **então** é negado (ARQ 02.07).
6. **Dado** uma unidade que recebeu acesso à pasta, **quando** a pasta tem subpastas, **então** a unidade não acessa as subpastas sem concessão própria, como avisa o ARQ 02.22.
7. **Dado** um arquivo que segue a pasta, cuja pasta tem concessões vigentes a um perfil e a uma unidade, **quando** um responsável da unidade dona o passa a ter acesso próprio, **então** o arquivo começa com uma cópia dessas concessões, ninguém perde o acesso só pela troca, a troca fica na auditoria, e uma mudança posterior no acesso da pasta não vale para ele (ARQ 02.27 e 02.28, FR-014, `DEC-080` q3).

---

### História de usuário 3 - Acesso individual excepcional, com motivo e validade (Prioridade: P2)

Um responsável da unidade dona concede acesso a uma pessoa específica, só como exceção, com motivo e data de validade obrigatórios. O acesso vence sozinho.

**Por que esta prioridade**: cobre exceções reais, mas a regra é conceder por perfil e por unidade.

**Teste independente**: conceder a uma pessoa um acesso válido até uma data e conferir que ele deixa de valer depois dela, sem intervenção.

**Cenários de aceite**:

1. **Dado** um responsável da unidade dona, **quando** ele concede acesso a um usuário informando motivo e data de validade, **então** o usuário acessa a pasta até essa data, e a concessão fica na auditoria com o motivo (ARQ 02.29, 02.31 e 02.33; falha ao salvar no ARQ 02.32).
2. **Dado** uma concessão individual sem motivo ou sem data de validade, **quando** o responsável tenta salvar, **então** a concessão não é criada e o responsável vê quais campos faltam (ARQ 02.30).
3. **Dado** uma concessão individual cuja validade passou, **quando** o usuário tenta acessar a pasta, **então** o acesso é negado e a pasta deixa de aparecer para ele, sem ação de ninguém, e a concessão aparece como vencida na tela de acesso (ARQ 02.34).
4. **Dado** uma concessão individual ativa, **quando** o responsável a retira antes do vencimento, **então** o acesso termina na hora.

---

### História de usuário 4 - Diretoria acessa as pastas de todas as unidades (Prioridade: P2)

Quem tem a permissão própria da Diretoria acessa as pastas de todos os setores e propriedades. Essa permissão não faz parte do acesso implícito do `admin`.

**Por que esta prioridade**: atende a gestão, mas depende do restante do modelo já funcionando.

**Teste independente**: um usuário com a permissão da Diretoria vê pastas de setores e propriedades diferentes; um `admin` sem essa permissão não as vê.

**Cenários de aceite**:

1. **Dado** um usuário com a permissão da Diretoria e as permissões `files.*` necessárias, **quando** ele lista as pastas, **então** vê as pastas de todos os setores e propriedades e faz o que as permissões `files.*` dele permitem (ARQ 02.08).
2. **Dado** o perfil `admin`, **quando** ele recebe todas as permissões registradas, **então** a permissão da Diretoria e o acesso ao conteúdo das pastas não vêm incluídos automaticamente.

---

### História de usuário 5 - Acesso de emergência do admin para manutenção (Prioridade: P2)

O `admin` não acessa o conteúdo das pastas. Para manutenção, abre um acesso de emergência: informa o motivo, o acesso abre na hora, vale por um prazo fixo do sistema, os responsáveis da unidade são avisados e tudo fica na auditoria.

**Por que esta prioridade**: sem ele, o `admin` não consegue fazer manutenção depois de perder o acesso implícito ao conteúdo.

**Teste independente**: o `admin` tenta abrir uma pasta e é negado; abre o acesso de emergência com motivo e passa a abrir a pasta até o prazo; os responsáveis são avisados e a auditoria registra.

**Cenários de aceite**:

1. **Dado** um `admin` sem acesso à pasta, **quando** ele tenta abrir o conteúdo, **então** é negado e vê a opção de abrir o acesso de emergência (ARQ 02.35).
2. **Dado** um `admin`, **quando** ele abre o acesso de emergência informando o motivo, **então** o acesso abre na hora, os responsáveis da unidade dona são avisados, e a abertura fica na auditoria com motivo, quem abriu e quando (ARQ 02.36, 02.38 e 02.40; falha ao abrir no ARQ 02.39; aviso nos ARQ 02.43 e 02.44).
3. **Dado** um acesso de emergência sem motivo, **quando** o `admin` tenta abri-lo, **então** ele não abre (ARQ 02.37).
4. **Dado** um acesso de emergência aberto, **quando** o prazo termina, **então** o acesso se encerra sozinho e o conteúdo volta a ser negado ao `admin`. O prazo é de 1 hora (FR-015, ARQ 02.41).
5. **Dado** um acesso de emergência, **quando** o `admin` acessa arquivos nele, **então** esses acessos ficam na auditoria, como avisa o ARQ 02.40.
6. **Dado** um acesso de emergência aberto numa pasta, **quando** o `admin` abre uma subpasta dela, em qualquer nível, **então** vê o conteúdo sem abrir outro acesso, até o mesmo prazo; a pasta-mãe e as outras pastas continuam negadas (ADR-054, item 5; ARQ 02.40).
7. **Dado** um `admin` sem acesso, **quando** abre o início de Arquivos, **então** vê o nome e a unidade dona das pastas da raiz, com cadeado, sem conteúdo, contagem nem subpastas; ao tocar numa delas, é negado e vê a opção de abrir o acesso de emergência (FR-024; ARQ 02.35).

---

### História de usuário 6 - Excluir uma pasta (Prioridade: P3)

Quem tem permissão e acesso à pasta a exclui, desde que ela esteja vazia: sem arquivos e sem subpastas.

**Por que esta prioridade**: não bloqueia o acesso por pastas, mas sem regra a exclusão fica indefinida.

**Teste independente**: tentar excluir uma pasta com um arquivo e outra vazia, e conferir que só a vazia é excluída.

**Cenários de aceite**:

1. **Dado** uma pasta com arquivos ou subpastas, **quando** alguém tenta excluí-la, **então** a exclusão é recusada, nada é removido e a pessoa vê o aviso de que a pasta precisa estar vazia (ARQ 02.14).
2. **Dado** uma pasta vazia, **quando** quem tem permissão e acesso a exclui, **então** ela deixa de aparecer, e a exclusão fica na auditoria com responsável e data, depois da confirmação do ARQ 02.13.

---

### Casos de borda

- Colaborador que sai da unidade ou perde o perfil: o acesso concedido por perfil ou por unidade deixa de valer para ele; o acesso individual segue a própria validade.
- Responsável que deixa de ser responsável da unidade: perde a gestão do acesso e o acesso implícito às pastas da unidade; o acesso que concedeu continua valendo até ser retirado por outro responsável.
- Pasta cuja unidade dona não tem responsável: só a Diretoria acessa, e o acesso de emergência do `admin` continua disponível, sem destinatário do aviso na unidade. A regra de unidade sem responsável depende de "Responsáveis de propriedade e de setor".
- Acesso concedido a um perfil que o usuário tem, mas sem a permissão `files.*` da ação: a ação não é executada.
- Arquivo em verificação (`quarantined`) dentro de uma pasta: segue a regra atual de que não se abre nem se baixa, além do controle de acesso à pasta.
- Mesma pessoa com acesso por mais de um caminho (perfil, unidade, individual): perde o acesso só quando todos os caminhos terminam.
- Arquivo com acesso próprio cuja pasta muda de acesso: a mudança da pasta não vale para ele (FR-014). Se o arquivo voltar a seguir a pasta, o acesso próprio deixa de valer e ele passa a ter o acesso da pasta.

## Requisitos *(obrigatório)*

### Requisitos funcionais

- **FR-001**: O sistema DEVE permitir que só os responsáveis da unidade dona criem pastas e subpastas, e eles ainda precisam de `files.files.create`; o pedido de quem não pode criar DEVE ser negado no servidor (ADR-019). Quem cria já acessa a pasta pelo acesso implícito dos responsáveis (FR-005), sem concessão automática. O botão de criar pasta só DEVE aparecer para quem pode criar (`DEC-080` q2; [ADR-054 — Modelo de acesso às pastas de Arquivos](../../docs/02-arquitetura/adrs/ADR-054-modelo-de-acesso-as-pastas-de-arquivos.md), item 4).
- **FR-002**: O sistema DEVE atribuir cada pasta a uma unidade dona: a propriedade, se criada em um hotel, ou o setor de quem a cria, se criada na sede. A subpasta DEVE ser da unidade dona da pasta-mãe (`DEC-080` q1; ADR-054, item 2).
- **FR-003**: O sistema DEVE exigir, para qualquer ação sobre o conteúdo de uma pasta, a permissão `files.*` da ação e o acesso à pasta; faltando uma das duas, a ação não é executada.
- **FR-004**: O sistema DEVE manter as permissões `files.*` sem escopo e não alterar o vocabulário de escopo do ADR-007.
- **FR-005**: O sistema DEVE dar aos responsáveis da propriedade o acesso a todas as pastas dela, e aos responsáveis do setor (na sede) o acesso a todas as pastas e subpastas do setor; outro setor e o responsável da propriedade-sede não acessam as pastas dos setores.
- **FR-006**: O sistema DEVE permitir que os responsáveis da unidade dona concedam e retirem o acesso às pastas dela, por perfil e por unidade (setor ou propriedade).
- **FR-007**: O sistema DEVE permitir acesso individual somente como exceção, concedido por um responsável da unidade dona, com motivo e data de validade obrigatórios, e DEVE encerrá-lo sozinho no vencimento.
- **FR-008**: O sistema DEVE aplicar um único nível de acesso: quem acessa a pasta faz o que as permissões `files.*` do perfil permitem.
- **FR-009**: O sistema NÃO DEVE herdar o acesso de uma pasta para as subpastas. A exceção é o acesso de emergência do `admin` (FR-011).
- **FR-010**: O sistema DEVE oferecer uma permissão própria da Diretoria, que dá acesso às pastas de todos os setores e propriedades e não faz parte do acesso implícito do `admin`.
- **FR-011**: O sistema NÃO DEVE permitir que o `admin` acesse o conteúdo das pastas pelo perfil. O `admin` usa o acesso de emergência: motivo obrigatório, abertura imediata, prazo fixo do sistema (FR-015), aviso aos responsáveis da unidade dona (FR-018) e registro na auditoria. Ele DEVE valer para a pasta em que foi aberto e para todas as subpastas dela, em qualquer nível, e NÃO DEVE valer para a pasta-mãe nem para outras pastas (ADR-054, item 5, revisão de 2026-12-13).
- **FR-012**: O sistema DEVE manter os arquivos vinculados a um recurso (como a foto da propriedade ou do usuário) fora das pastas, sob a autorização do serviço dono do recurso.
- **FR-013**: O sistema DEVE fazer listagens, buscas e pré-visualização respeitarem o acesso à pasta: o arquivo de uma pasta sem acesso não aparece e não abre, e a negação segue o ADR-019.
- **FR-014**: Todo arquivo DEVE seguir o acesso da pasta em que está, por padrão. Os responsáveis da unidade dona DEVEM poder deixar um arquivo com acesso próprio, que substitui o da pasta (não soma), concedido nas mesmas formas do acesso à pasta (FR-006 e FR-007), e fazê-lo voltar a seguir a pasta. Ao passar a ter acesso próprio, o arquivo DEVE começar com uma cópia das concessões vigentes da pasta, que os responsáveis então ajustam (`DEC-080` q3; ADR-054, item 3). Enquanto tiver acesso próprio, as mudanças no acesso da pasta NÃO DEVEM valer para ele. A troca entre seguir a pasta e ter acesso próprio DEVE ficar na auditoria (FR-016). Os responsáveis da unidade, a Diretoria (FR-010) e o acesso de emergência (FR-011) valem também para o arquivo com acesso próprio. O objetivo da FEAT-ARQ-005 ("cada pasta e cada arquivo") fica mantido. Telas: ARQ 02.27 e 02.28.
- **FR-015**: O sistema DEVE encerrar o acesso de emergência 1 hora depois da abertura. Para continuar, o `admin` DEVE abrir um novo acesso de emergência, com novo motivo, novo aviso aos responsáveis (FR-018) e novo registro na auditoria; o acesso aberto NÃO DEVE ser prorrogado.
- **FR-016**: O sistema DEVE registrar na auditoria, com responsável, data e motivo quando houver: criação, renomeação e exclusão de pasta, concessão e retirada de acesso, concessão individual e seu vencimento, troca do arquivo entre seguir a pasta e ter acesso próprio, abertura e fim do acesso de emergência e cada arquivo acessado nele. A categoria de cada evento está decidida no item 10 do [ADR-054 — Modelo de acesso às pastas de Arquivos](../../docs/02-arquitetura/adrs/ADR-054-modelo-de-acesso-as-pastas-de-arquivos.md): o acesso de emergência e o acesso individual entram na categoria "Acesso excepcional a arquivos" do ADR-008, e os demais seguem o ADR-029 (histórico funcional e "Alterações de cadastro").
- **FR-017**: O sistema DEVE permitir excluir só a pasta vazia, sem arquivos e sem subpastas. Com conteúdo, a exclusão DEVE ser recusada no servidor, sem remover nada, e a tela DEVE avisar que a pasta precisa estar vazia (ARQ 02.14). Arquivos em verificação contam como conteúdo.
- **FR-018**: O sistema DEVE avisar os responsáveis da unidade dona quando um acesso de emergência for aberto sobre pasta dela (ARQ 02.43 e 02.44).
- **FR-019**: O sistema DEVE permitir renomear pasta, com o acesso à pasta e a permissão `files.*` da ação (FR-003), e DEVE registrar a mudança de nome no histórico da pasta (ARQ 02.09 e 02.12; `DEC-066` q2).
- **FR-020**: O início de Arquivos DEVE mostrar a lista "Arquivos fora de pastas", com os arquivos que não estão em pasta (ARQ 02.01; `DEC-066` q2). O acesso a esses arquivos segue o item 6 do [ADR-054 — Modelo de acesso às pastas de Arquivos](../../docs/02-arquitetura/adrs/ADR-054-modelo-de-acesso-as-pastas-de-arquivos.md).
- **FR-021**: O envio iniciado dentro de uma pasta DEVE gravar o arquivo nela; o iniciado na raiz de Arquivos DEVE gravar o arquivo em "Arquivos fora de pastas". A etapa Detalhes do envio DEVE mostrar o nome da pasta de destino. O frame do ponto de partida é com a UX/UI (`DEC-066` q3).
- **FR-022**: A subpasta a que a pessoa tem acesso sem ter acesso à pasta-mãe DEVE aparecer no início de Arquivos, junto das pastas da raiz, sem o caminho nem o nome da pasta-mãe e com o nome da unidade dona (`DEC-081` q1; ARQ 02.49).
- **FR-024**: O sistema DEVE mostrar ao `admin`, no início de Arquivos, o nome e a unidade dona de cada pasta da raiz que ele não acessa, marcada com cadeado, para que escolha onde abrir o acesso de emergência. É a exceção à FR-013 e NÃO DEVE abrir o conteúdo, mostrar contagem, listar subpastas nem valer para outro perfil.
- **FR-023**: O nome da pasta NÃO DEVE se repetir no mesmo nível, sem diferenciar maiúsculas de minúsculas: na raiz, entre as pastas da mesma unidade dona; na subpasta, entre as irmãs. A criação ou a renomeação com nome repetido DEVE ser recusada com a mensagem do ARQ 02.11 (`DEC-081` q2).

### Entidades principais

- **Pasta**: agrupa arquivos e pode conter subpastas; tem uma unidade dona (propriedade ou setor).
- **Unidade dona**: a propriedade ou o setor a que a pasta pertence; seus responsáveis gerem o acesso.
- **Acesso à pasta**: concessão a um perfil, a uma unidade ou, como exceção, a um usuário; este último com motivo e validade.
- **Acesso próprio do arquivo**: concessão que substitui, para um arquivo, o acesso da pasta em que ele está; nas mesmas formas do acesso à pasta.
- **Acesso de emergência**: abertura temporária do conteúdo de uma pasta e das subpastas dela ao `admin`, com motivo, prazo e aviso aos responsáveis.
- **Permissão da Diretoria**: dá acesso às pastas de todas as unidades.

## Critérios de sucesso *(obrigatório)*

### Resultados mensuráveis

- **SC-001**: Em 100% dos testes de acesso, um colaborador sem acesso à pasta não vê seus arquivos na lista nem na busca e é negado ao tentar abri-los.
- **SC-002**: Em 100% dos casos, uma concessão ou retirada de acesso por responsável da unidade tem efeito na consulta seguinte do colaborador afetado.
- **SC-003**: Em 100% dos casos, um acesso individual deixa de valer depois da data de validade, sem ação manual.
- **SC-004**: Em 100% das aberturas de acesso de emergência, existem o motivo, o aviso aos responsáveis e o registro na auditoria.
- **SC-005**: Em 100% dos testes, o `admin` sem acesso de emergência ativo e sem a permissão da Diretoria é negado ao abrir o conteúdo de qualquer pasta.
- **SC-006**: Um responsável de unidade concede o acesso de uma pasta a uma unidade em até 1 minuto, com a tela de acesso à pasta aberta.

## Premissas

- A definição de quem é "responsável da propriedade" e "responsável do setor" vem de "Responsáveis de propriedade e de setor" (TASK-DOC-083, que também vira spec). Esta spec depende dela e só consome essa definição.
- O Serviço de Arquivos guarda e decide o acesso às pastas (ADR-003).
- O código da permissão da Diretoria (`files.folders.readAll`) e a categoria de auditoria dos novos eventos estão decididos nos itens 4 e 10 do ADR-054. A necessidade de permissões próprias para futuras ações sobre arquivos (como excluir) e as mudanças no contrato de `docs/04-contratos/` são decisões técnicas e ficam no `plan.md`, do Tech Lead.
- A foto de perfil e os arquivos vinculados a recursos continuam fora das pastas (Matriz de Permissões — Arquivos, seção 4).
- Etiquetas, cópia de arquivos e a relação das pastas com as categorias fixas do Mapa do Módulo ficam fora desta spec.
- A análise de LGPD da TASK-DOC-082 (necessidade, minimização, segurança e responsabilização) não substitui a validação do Encarregado de dados.
- No MVP o único perfil é o `admin` (recorte de 2026-10-22); os perfis, as unidades e os responsáveis reais dependem das specs de Estrutura Organizacional. A implementação desta spec espera existir um perfil além do `admin`; o planejamento segue normalmente (`DEC-066` q1).
- O acesso concedido por perfil ou por unidade vale para quem pertence a ele no momento da consulta.
- A decisão de 2026-10-03 da FEAT-ARQ-005 ("permissões são concedidas apenas pelo perfil; cargo não concede permissão") é alterada pelas decisões de 2026-10-28 para o acesso à pasta, que também pode ser concedido a uma unidade e, como exceção, a um usuário; a permissão `files.*` continua só pelo perfil. O `admin` deixa de ter o conteúdo das pastas no acesso implícito do ADR-030.
