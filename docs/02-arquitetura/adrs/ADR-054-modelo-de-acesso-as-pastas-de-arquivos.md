---
tipo: adr
status: aprovado
identificador: ADR-054
decisao: aceito
modulo: arquivos
area: arquitetura
atualizado_em: 2026-12-19
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - modulo/arquivos
  - area/arquitetura
---

# ADR-054 — Modelo de acesso às pastas de Arquivos

| Campo | Valor |
| --- | --- |
| Status | Aceito |
| Data | 2026-12-09 |
| Decisores | Tech Lead |
| Decisão no Suricato | Decisões do Tech Lead de 2026-10-28 (TASK-DOC-082) e de 2026-12-09 (planejamento da SPEC-001 e da SPEC-002); escopo da SPEC-002 na `DEC-066`; regras de criação e de acesso próprio na `DEC-080`, na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes) |
| Revisão | Revisa o [ADR-030](ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md) (o `admin` deixa de receber a permissão da Diretoria e o conteúdo das pastas) e o [ADR-008](ADR-008-retencao-e-integridade-da-auditoria.md) (categoria "Acesso excepcional a arquivos"). Revisão de 2026-12-09, no planejamento da SPEC-002 (PR #190): unidade dona da subpasta, quem cria pasta e concessões iniciais do arquivo com acesso próprio (`DEC-080`), nos itens 2, 3 e 4. Revisão de 2026-12-10, no planejamento do Chat (brecha T13 da SPEC-029): o vínculo do anexo do Chat confere a finalidade e quem enviou o arquivo, no item 11. Revisão de 2026-12-13, na implementação da SPEC-002 (PR #190), decidida pelo Tech Lead: o acesso de emergência alcança as subpastas, nos itens 2 e 5. Revisão de 2026-12-19, na implementação da SPEC-002 (PR #190), decidida pelo Tech Lead com a aprovação da UX/UI e do PO: o `admin` vê o nome das pastas da raiz, no item 5 |

## Contexto

Hoje quem tem `files.files.read` sem escopo vê qualquer arquivo, exceto a foto de perfil de outra pessoa. O [Contrato OpenAPI de Arquivos](../../04-contratos/openapi/arquivos.openapi.yaml) marca essa regra como "válida até existirem as permissões por pasta". A SPEC-002 — Acesso por pastas em Arquivos (PR #190) cria as pastas e transforma em comportamento as decisões do Tech Lead de 2026-10-28, da TASK-DOC-082. Ficaram para um ADR as partes de mão única:

- as permissões novas;
- a perda do acesso implícito do `admin`, que muda o ADR-030;
- a forma de guardar e de resolver o acesso;
- os arquivos que ficam fora das pastas;
- a categoria de auditoria.

A SPEC-029 (Chat) precisa enviar anexo pelo `createFile`, mas `files.files.create` também dá a criação de pastas e o uso da biblioteca. Por isso ela precisa de outro caminho.

A decisão é de mão única pelo [ADR-032 — Quem decide e como se aprova](ADR-032-quem-decide-e-como-se-aprova.md): toca em segurança, permissões e LGPD e altera o formato dos dados guardados.

## Decisão

1. **Duas camadas.** A permissão `files.*` do perfil diz o que a pessoa faz. O acesso à pasta diz onde. Só age quem tem as duas. As permissões `files.*` seguem sem escopo, e o vocabulário do [ADR-007](ADR-007-modelo-de-autorizacao.md) não muda.
2. **Unidade dona e acesso implícito.** A pasta criada num hotel é da propriedade, e a criada na sede é do setor de quem a cria. Os responsáveis da propriedade acessam todas as pastas dela. Na sede, os responsáveis do setor acessam todas as pastas e subpastas do setor, e o responsável da propriedade-sede não acessa as pastas dos setores. "Responsável" é o de Estrutura Organizacional ([ADR-036](ADR-036-permissoes-dos-responsaveis-do-setor-na-propriedade.md) e SPEC-013). O acesso não é herdado pelas subpastas, salvo o de emergência (item 5, revisão de 2026-12-13). A subpasta é da mesma unidade dona da pasta-mãe (revisão de 2026-12-09, `DEC-080` q1).
3. **Concessão.** Os responsáveis da unidade dona concedem e retiram o acesso por perfil e por unidade (setor ou propriedade). O acesso individual é exceção, com motivo e validade obrigatórios, e a validade é conferida na própria consulta, sem rotina de expiração. Um arquivo pode ter acesso próprio, que substitui o da pasta. O nível de acesso é único. O acesso por perfil ou por unidade vale para quem pertence a ele no momento da consulta. Quando o arquivo passa a ter acesso próprio, ele começa com uma cópia das concessões vigentes da pasta, que os responsáveis ajustam (revisão de 2026-12-09, `DEC-080` q3).
4. **Permissões novas.** Duas permissões entram no catálogo de Arquivos:
   - `files.folders.readAll` (Diretoria): acesso às pastas de todas as unidades.
   - `files.chatAttachments.create`: cria o arquivo de anexo do Chat e não dá acesso à biblioteca nem às pastas. Nenhum perfil a recebe automaticamente além do `admin`. O administrador a inclui nos perfis dos cargos em Vínculos → Perfis, e a Matriz de Permissões de Arquivos recomenda incluí-la em todos os perfis.

   Criar, renomear (se entrar no escopo, `DEC-066` q2) e excluir pasta vazia usam `files.files.create`. Desde a revisão de 2026-12-09 (`DEC-080` q2), só os responsáveis da unidade dona criam pastas e subpastas: quem cria já acessa a pasta pelo item 2, sem concessão automática. Conceder e retirar acesso exige ser responsável da unidade dona, sem permissão `files.*` nova.
5. **`admin`.** O `admin` recebe implicitamente as permissões registradas, exceto as que o catálogo marca como fora do acesso implícito. `files.folders.readAll` é a primeira delas. O `admin` não acessa o conteúdo das pastas pelo perfil. Para manutenção, abre o acesso de emergência, com estas regras:
   - motivo obrigatório e abertura imediata;
   - alcance da pasta aberta e de todas as subpastas dela, em qualquer nível, inclusive as criadas enquanto o acesso vale; a pasta-mãe e as pastas irmãs continuam negadas (revisão de 2026-12-13);
   - validade de 1 hora, sem prorrogação: para continuar, abre outro acesso, com novo motivo;
   - aviso aos responsáveis da unidade dona;
   - registro na auditoria da abertura, do fim e de cada arquivo acessado.

   Para escolher onde abrir a emergência, o `admin` vê o nome e a unidade dona das pastas da raiz que não acessa, marcadas como trancadas, sem o conteúdo, a contagem nem as subpastas (revisão de 2026-12-19).
6. **Arquivos fora das pastas.**
   - Os arquivos vinculados a um recurso (foto da propriedade, foto de perfil e anexo do Chat, que ganha um `ResourceType` próprio) ficam fora das pastas e seguem a autorização do serviço dono do recurso.
   - O arquivo `general` sem pasta, seja anterior à SPEC-002 ou enviado fora de uma pasta, aparece em "Arquivos fora de pastas" (`DEC-066` q2 e q3) e mantém a regra atual: quem tem `files.files.read` o vê.
7. **Dados.** As pastas, as concessões, o acesso próprio do arquivo e os acessos de emergência ficam no banco do Serviço de Arquivos ([ADR-001](ADR-001-persistencia-por-microsservico.md)). O arquivo ganha `folderId` opcional, e nulo quer dizer fora de pastas. A migração só acrescenta colunas e tabelas: os arquivos existentes ficam com `folderId` nulo, e nada é movido.
8. **Resolução do acesso.** O Serviço de Arquivos consulta, a cada pedido, as rotas internas de Estrutura Organizacional (de que unidades a pessoa é responsável) e de Usuários (unidade e perfis), com o token de serviço do [ADR-031](ADR-031-autenticacao-entre-servicos-e-rotas-internas.md). Não há cache do acesso nem réplica desses dados. Há timeout e *circuit breaker*, e o que não puder ser confirmado é negado (*fail closed*). A negação segue o [ADR-019](ADR-019-respostas-autorizacao.md).
9. **Regras atuais de leitura.** No merge da SPEC-002, a regra "`files.files.read` vê qualquer arquivo" de `getFile`, `searchFiles` e `getFilePreviewUrl` deixa de valer para o arquivo que está numa pasta. A SPEC-001 não a antecipa.
10. **Auditoria e histórico.**
    - O acesso de emergência (abertura, fim e cada arquivo acessado) e o acesso individual (concessão, retirada e vencimento) entram na categoria nova "Acesso excepcional a arquivos" do ADR-008, com 5 anos de guarda e retenção imutável.
    - Os demais eventos da SPEC-002 seguem o [ADR-029](ADR-029-historico-funcional-separado-da-auditoria.md): item no histórico funcional mais o evento de "Alterações de cadastro". São eles: criação, renomeação e exclusão de pasta; concessão e retirada por perfil e por unidade; e troca do arquivo entre seguir a pasta e ter acesso próprio.
11. **Vínculo do anexo do Chat** (revisão de 2026-12-10). O `linkFile` com o tipo de recurso `chatMessage` só vincula o arquivo que tem a finalidade `chatAttachment` e foi enviado pela pessoa que o Serviço de Chat informa como autora da mensagem. O Chat informa essa pessoa num parâmetro do `linkFile`, obrigatório só para `chatMessage`, com nome no `plan.md` da SPEC-029. Se a finalidade ou quem enviou não conferem, a resposta é a mesma do arquivo inexistente, HTTP 404 com `FILE_NOT_FOUND`, sem revelar que o arquivo existe. Assim, ninguém anexa a uma mensagem, pelo `fileId`, um arquivo de outra pessoa ou da biblioteca e o expõe aos participantes da conversa, que leem o anexo pelo Chat.

## Consequências

- O contrato de Arquivos ganha as operações de pastas, de acesso e de emergência, o `folderId` e as duas permissões, no `plan.md` da SPEC-002. O `ResourceType` e a permissão de anexo entram já na SPEC-001, porque a SPEC-029 depende deles.
- A [Matriz de Permissões — Arquivos](../../03-modulos/arquivos/matriz-de-permissoes.md) passa a apontar para este ADR na seção 3.
- O catálogo de permissões precisa marcar a permissão fora do acesso implícito do `admin`. Isso muda o registro de catálogo do Serviço de Usuários, no plano da SPEC-002.
- No MVP o único perfil é o `admin`, que não vê o conteúdo das pastas. As pastas só têm uso quando houver outro perfil (`DEC-066` q1).
- Listar e buscar passam a depender de Estrutura Organizacional e de Usuários. Com um deles fora, só não aparece o que dependia dele. O plano mede a latência dessas consultas.
- O aviso do acesso de emergência usa a notificação do aplicativo (SPEC-040), que entra na SPEC-002. Se a Estrutura Organizacional não responder com os responsáveis, a abertura é recusada, para não haver emergência sem aviso.
- Quem tem `files.files.read` continua vendo os arquivos fora de pastas. Para restringi-los, eles precisam ser movidos para uma pasta.
- Desde a revisão de 2026-12-09, quem não é responsável da unidade dona deixa de criar pasta e pede a um responsável. A tela só mostra a criação a quem pode criar (UX/UI). Para desfazer a revisão, a criação volta a exigir só `files.files.create`, e é preciso decidir de novo que acesso tem quem cria sem ser responsável.
- O `chat` entra no `x-sura-consumidor` do `linkFile` e do `unlinkFile`, e o parâmetro do item 11 entra no contrato de Arquivos, no `plan.md` da SPEC-029. Os consumidores atuais, Estrutura Organizacional e Usuários, não mudam: o parâmetro só vale para `chatMessage`.
- Desde a revisão de 2026-12-13, uma abertura numa pasta da raiz dá ao `admin` todo o conteúdo abaixo dela por 1 hora. O que limita isso é o prazo, o motivo e o registro de cada arquivo acessado, com a pasta dele. A subpasta é da mesma unidade dona (item 2), então os responsáveis a avisar são os mesmos. Para desfazer a revisão, o alcance volta a ser só a pasta aberta, sem mudar dados.
- Desde a revisão de 2026-12-19, o `admin` conhece o nome e a unidade dona de toda pasta da raiz, inclusive das confidenciais. O conteúdo segue negado. Sem isso, o acesso de emergência não tinha por onde ser aberto no aplicativo, porque a listagem só traz o que a pessoa acessa. Para desfazer, `listFolders` deixa de devolver essas pastas, sem mudar dados.
- Para desfazer, volta-se à regra atual de leitura. As tabelas novas podem ficar sem uso, mas os acessos já concedidos e a auditoria permanecem.

## Alternativas consideradas

| Alternativa | Por que não |
| --- | --- |
| O `admin` manter o acesso ao conteúdo das pastas | Preterida pelo Tech Lead em 2026-10-28: o administrador do sistema não é dono do conteúdo das unidades, e a emergência deixa o acesso registrado e avisado |
| Cache do acesso com invalidação | A SPEC-002 pede efeito na consulta seguinte (SC-002), e a invalidação entre três serviços é mais complexa que a consulta síncrona |
| Réplica dos responsáveis e dos perfis no Serviço de Arquivos | Exigiria estratégia de atualização (constituição, princípio III) para dados que mudam a cada transferência |
| Anexo do Chat pela `files.files.create` | Daria a quem conversa a criação de pastas e o uso da biblioteca |
| O Chat criar o arquivo com o token de serviço, sem permissão de usuário | Preterida pelo Tech Lead em 2026-12-09: a permissão própria mantém no perfil o controle de quem anexa |
| Mover os arquivos existentes para uma pasta na migração | Não há unidade dona conhecida para eles, e mover mudaria quem os vê sem decisão de ninguém |
| Na revisão de 2026-12-09: a subpasta ser da unidade de quem a cria | Os responsáveis da pasta-mãe não veriam a subpasta criada por alguém de outra unidade |
| Na revisão de 2026-12-09: criação aberta a quem tem `files.files.create`, sem acesso automático | Quem cria e não é responsável perde a pasta que acabou de criar |
| Na revisão de 2026-12-09: a pasta nascer com uma concessão ao setor de quem a cria | Abriria a pasta confidencial ao setor inteiro, e a subpasta criada por alguém de TI numa pasta do Financeiro nasceria aberta à TI |
| Na revisão de 2026-12-09: o arquivo com acesso próprio começar sem concessões | Quem acessava pela pasta perderia o acesso só pela troca |
| Na revisão de 2026-12-19: o `admin` abrir a emergência só por um link recebido | Não há de onde o link vir: quem precisa da manutenção teria de copiar o identificador da pasta |
| Na revisão de 2026-12-19: o `admin` ver a árvore inteira de nomes | Expõe mais do que o necessário: a emergência na pasta da raiz já alcança as subpastas |
| Na revisão de 2026-12-13: manter um acesso de emergência por subpasta | A manutenção de uma pasta inclui o que está dentro dela. Exigiria uma abertura, com motivo e aviso, para cada subpasta |

## Referências

- [ADR-003 — Armazenamento de arquivos em buckets privados](ADR-003-armazenamento-de-arquivos-em-buckets-privados.md);
- [ADR-007 — Modelo de autorização](ADR-007-modelo-de-autorizacao.md);
- [ADR-008 — Retenção e integridade da auditoria](ADR-008-retencao-e-integridade-da-auditoria.md);
- [ADR-029 — Histórico funcional separado da trilha de auditoria](ADR-029-historico-funcional-separado-da-auditoria.md);
- [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md);
- [ADR-031 — Autenticação entre serviços e exposição das rotas internas](ADR-031-autenticacao-entre-servicos-e-rotas-internas.md);
- [ADR-036 — Permissões dos responsáveis do setor na propriedade](ADR-036-permissoes-dos-responsaveis-do-setor-na-propriedade.md);
- [TASK-DOC-082 — Definir o acesso por pastas em Arquivos](../../09-tasks/documentacao/task-doc-082-definir-o-acesso-por-pastas-em-arquivos.md);
- [Matriz de Permissões — Arquivos](../../03-modulos/arquivos/matriz-de-permissoes.md);
- [Contrato OpenAPI de Arquivos](../../04-contratos/openapi/arquivos.openapi.yaml), `getFile`, `searchFiles`, `createFile` e `ResourceType`.
