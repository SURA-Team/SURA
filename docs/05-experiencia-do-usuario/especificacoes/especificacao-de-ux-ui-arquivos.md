---
tipo: ux
status: aprovado
modulo: arquivos
area: ux-ui
atualizado_em: 2026-11-16
tags:
  - tipo/ux
  - status/aprovado
  - area/ux-ui
  - modulo/arquivos
---

# Especificação de UX/UI — Arquivos

**S.U.R.A. — Arquivos**

## 1. Objetivo e escopo

Esta especificação define o comportamento, os estados, as validações e as mensagens das telas de Arquivos do MVP, para orientar a [TASK-ARQ-005 — Implementar as telas de arquivos](../../09-tasks/frontend/task-arq-005-telas-de-arquivos.md). É o entregável da [TASK-UX-013 — Especificar as telas de Arquivos do MVP](../../09-tasks/ux-ui/task-ux-013-especificar-telas-de-arquivos.md).

### Incluído

- Envio de arquivo com detalhes, em três etapas, e o acompanhamento da verificação até a liberação ou a recusa ([FEAT-ARQ-001 — Envio de arquivo com detalhes](../../03-modulos/arquivos/features/feat-arq-001-envio-de-arquivo.md));
- pré-visualização do arquivo, inclusive em verificação, sem permissão e com acesso expirado ([FEAT-ARQ-002 — Pré-visualização de arquivo](../../03-modulos/arquivos/features/feat-arq-002-pre-visualizacao-de-arquivo.md));
- lista de arquivos com busca por texto e filtros ([FEAT-ARQ-007 — Busca de arquivos](../../03-modulos/arquivos/features/feat-arq-007-busca-de-arquivos.md)).

### Fora do escopo

- Alteração, exclusão, pastas, etiquetas, histórico e permissões por pasta, cujo recorte é `posterior`;
- foto de perfil e foto de propriedade, que usam o envio em duas etapas dentro dos fluxos de Usuários e de Estrutura Organizacional e não aparecem na busca (finalidade `profilePhoto` no contrato);
- propriedades visuais, medidas, cores e tipografia, que permanecem no Figma e no Design System;
- decisão das regras de negócio em aberto nas Feature Specs, que permanecem como pendências na seção 10.

## 2. Fontes e situação delas

| Fonte | Status | Uso nesta especificação |
| --- | --- | --- |
| FEAT-ARQ-001, FEAT-ARQ-002 e FEAT-ARQ-007 | aprovado | Comportamento esperado e critérios |
| [ADR-015 — Fotos pelo Serviço de Arquivos](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md), [ADR-023 — Verificação de conteúdo e antimalware dos arquivos](../../02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md) e [ADR-019 — Respostas e erros de autorização](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) | aprovado, decisão aceita | Envio em duas etapas, tipos e tamanho, quarentena, validade de 15 minutos e `FORBIDDEN` |
| [Contrato OpenAPI de Arquivos](../../04-contratos/openapi/arquivos.openapi.yaml) | aprovado | Campos, situações, filtros e códigos de erro |
| [Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md), seções 6.3, 6.4, 16 e 17 | em revisão, ainda não validado | Telas e estados previstos |
| [Inventário de wireframes](../figma/inventario-de-wireframes.md) e [Design System do SURA](../design-system/design-system-do-sura.md) | aprovado | Frames e componentes |

Os frames foram consultados no Figma em 2026-10-13, na seção ARQUIVOS / Mobile, que tinha então 32 frames. O Inventário de wireframes lista só os 10 primeiros (ARQ 01 a ARQ 03.1), e os 22 restantes ainda não constam dele (seção 11.1). Os textos entre aspas foram transcritos dos frames. Os textos marcados "(proposto)" cobrem casos que ainda não têm frame e só valem com a aprovação deste documento.

## 3. Princípios de experiência fixados pelas fontes

1. **O arquivo só fica disponível depois de verificado.** Em verificação, ele não pode ser visualizado nem baixado (FEAT-ARQ-001, ADR-023).
2. **O arquivo em verificação é distinto do arquivo liberado e do arquivo recusado.** A situação aparece como texto, e não só como cor (Mapa do Módulo, seção 16).
3. **Nada é apresentado como liberado antes de o servidor informar `released`.** O envio concluído significa apenas "em verificação".
4. **O acesso de leitura vale 15 minutos e não é guardado além disso** (ADR-015).
5. **Quem não pode visualizar um arquivo nunca o vê no resultado da busca** (FEAT-ARQ-007).
6. **Falta de permissão é informada como acesso negado**, sem mostrar a permissão técnica (ADR-019).
7. **Fotos de perfil não aparecem nas listagens de arquivos** (Mapa do Módulo, seção 16, e contrato).

## 4. Padrões comuns às telas

### 4.1 Situações do arquivo

| Situação no contrato | Rótulo no frame | Onde aparece |
| --- | --- | --- |
| `quarantined` | "Em verificação" | Resultado do envio e pré-visualização. A busca não devolve arquivo em verificação (ver abaixo) |
| `released` | "Liberado" | Resultado do envio. Na lista e na pré-visualização, o arquivo liberado não tem selo de situação |
| `removed` | "Recusado", no resultado do envio; "Arquivo indisponível", na consulta posterior | Resultado do envio e pré-visualização |

> **Decisão:** pela UX/UI em 2026-11-16, na decisão [DEC-011](https://suricatotask.lovable.app/decisoes) do Suricato (q1), arquivos em verificação não aparecem na busca: o contrato de Arquivos só devolve arquivos liberados em `searchFiles`. O frame ARQ 01.10, que desenha o cartão em verificação, sai das telas da busca.

### 4.2 Estados de ação e de formulário

| Estado | Comportamento |
| --- | --- |
| Validação de campo | Mensagem abaixo do campo recusado, com o campo em destaque; a etapa não avança enquanto houver erro. O servidor identifica o campo em `details.field`, mas nunca devolve o valor (`VALIDATION_ERROR`, ADR-011) |
| Enviando | O botão mostra o gerúndio da ação ("Enviando…") e fica bloqueado ([ARQ 02.8](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2352-7369)) |
| Cancelar | "Cancelar" e "Voltar" da primeira etapa saem do envio sem pedir confirmação e mantêm o rascunho no aparelho, com o arquivo escolhido (4.4). O pop-up "Descartar este envio?" do [ARQ 02.4](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2352-7070) deixa de ser usado |
| Sessão inválida | `AUTH_ACCESS_TOKEN_FAILED` leva ao login, conforme a [Especificação de UX/UI — Retomada de Acesso](especificacao-de-ux-ui-retomada-de-acesso.md) |
| Sem permissão para a ação | Se o servidor recusar com `FORBIDDEN`, a tela informa que a ação não está disponível, sem mostrar a permissão técnica. O envio usa o pop-up da seção 5.1 |
| Falha de conexão ou serviço indisponível | A ação não é concluída, a tela informa a falha e permite tentar de novo. Cada ação tem texto próprio nas seções 5 a 8 |

### 4.3 Estados da lista

| Estado | Quando ocorre | Comportamento | Frame |
| --- | --- | --- | --- |
| Carregando | Ao abrir a lista, buscar, filtrar ou ordenar | "Carregando arquivos…" | [ARQ 01.5](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2352-2741) |
| Preenchido | A consulta retorna registros | Cartões, contagem acumulada "Mostrando 10 de 48 arquivos", controle "Ordenar" e o botão "Mostrar mais" (4.4) | [ARQ 01](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2101-479) |
| Vazio | Não há nenhum arquivo enviado | "Nenhum arquivo enviado ainda" / "Envie o primeiro documento para que ele fique disponível para a rede." e o botão "Enviar arquivo" no bloco | [ARQ 01.3](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2101-3553) |
| Nenhum resultado | A busca ou os filtros não retornam registros | "Nenhum arquivo encontrado" / "Não encontramos arquivos para “<termo>”. Revise a busca ou limpe os filtros." e o botão "Limpar busca", que limpa a busca e os filtros aplicados | [ARQ 01.2](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2101-3342) |
| Erro de carregamento | A consulta falha | "Não foi possível carregar os arquivos" / "Verifique sua conexão e tente novamente." e o botão "Tentar novamente", que repete a consulta | [ARQ 01.4](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2101-3763) |
| Sem permissão | O colaborador não tem `files.files.read` | A lista e a busca não são exibidas. "Você não tem acesso a esta área" / "Fale com um administrador para liberar a consulta de arquivos da rede." e o botão "Voltar ao início" | [ARQ 01.6](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2352-2811) |

> **Decisão:** pela UX/UI em 2026-11-16, na decisão [DEC-011](https://suricatotask.lovable.app/decisoes) (q2), o título do sem permissão é "Você não tem acesso a esta área", como no frame ARQ 01.6 e nas outras listas do aplicativo.

### 4.4 Padrões das telas revisadas

As regras de "Mostrar mais", da contagem no painel de filtros, da ordenação, do tempo estimado e do rascunho estão nas seções 4.4 e 4.5 da [Especificação de UX/UI — Estrutura Organizacional](especificacao-de-ux-ui-estrutura-organizacional.md) e valem para Arquivos, com as particularidades abaixo. As decisões são do Tech Lead e da UX/UI, em 2026-10-29, pela [TASK-DOC-056 — Registrar os padrões transversais das telas revisadas](../../09-tasks/documentacao/task-doc-056-padroes-transversais-das-telas-revisadas.md).

**Lista.** A lista de arquivos carrega 10 itens por vez (`pageSize=10`), com "Mostrar mais" e a contagem acumulada, como "Mostrando 10 de 48 arquivos". O botão do painel de filtros mostra "Ver <N> arquivos".

| Critério de "Ordenar" | `sortBy` | Seta para cima | Seta para baixo |
| --- | --- | --- | --- |
| "Data" | `uploadedAt` | `asc` (mais antigos primeiro) | `desc` (mais recentes primeiro) |
| "Nome" | `name` | `asc` (A a Z) | `desc` (Z a A) |

A lista abre em "Data" com a seta para baixo, dos mais recentes para os mais antigos, que é o padrão do [ARQ 01](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2101-479) e o do contrato. A ordem escolhida não é guardada: ao sair e voltar, a lista abre de novo nessa ordem.

**Tempo estimado.** O envio mostra "Etapa <X> de 3 · cerca de 1 min" nas três etapas.

**Rascunho do envio.** O envio guarda o rascunho no aparelho, conforme a seção 4.5 da Especificação de UX/UI — Estrutura Organizacional: salvo a cada campo, um rascunho de envio, válido por 7 dias, retomado pelo aviso "Continuar de onde parou?" e mantido ao tocar em "Cancelar". O rascunho guarda também uma cópia do arquivo escolhido, apagada com o rascunho ao fim dos 7 dias.

> **Decisão:** pela UX/UI e pelo Tech Lead em 2026-10-29, pela TASK-DOC-056, o arquivo escolhido também é guardado no rascunho, porque o rascunho só com os detalhes teria pouca utilidade, e a cópia no aparelho é apagada depois de 7 dias.

> **PENDENTE:** avaliação do Jurídico sobre guardar no aparelho, por até 7 dias, uma cópia do arquivo escolhido (LGPD), antes da implementação do rascunho, na TASK-ORG-064.

## 5. Envio de arquivo

**Frames:** [ARQ 02.1 · Arquivo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2101-3974), [ARQ 02.2 · Detalhes](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2101-4103), [ARQ 02.3 · Revisão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2101-4239), [ARQ 02.4 · Descartar envio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2352-7070), [ARQ 02.5 · Tipo não aceito](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2352-7097), [ARQ 02.6 · Tamanho acima do máximo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2352-7190), [ARQ 02.7 · Campos com erro de validação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2352-7283), [ARQ 02.8 · Enviando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2352-7369), [ARQ 02.9 · Enviado e em verificação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2352-7563), [ARQ 02.10 · Arquivo liberado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2352-7619), [ARQ 02.11 · Arquivo recusado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2352-7674), [ARQ 02.12 · Falha no envio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2352-7463) e [ARQ 02.13 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2352-7086).

**Permissão:** `files.files.create`. Sem ela, o servidor responde `FORBIDDEN` na criação do registro, o envio não prossegue, e o pop-up do ARQ 02.13 diz "Sem permissão para enviar" / "Seu perfil não pode enviar arquivos para a rede.", com "Entendi".

> **PENDENTE:** definir se o botão "Enviar arquivo" da lista é oculto para quem não tem `files.files.create` ou se é oferecido e recusado pelo pop-up. Os frames da lista sempre o mostram.

### 5.1 Fluxo

1. O colaborador toca em "Enviar arquivo" na lista. A tela "Enviar arquivo" mostra o indicador de três etapas ("Arquivo", "Detalhes" e "Revisão"), com as etapas concluídas marcadas. O link "Voltar" retorna à lista.
2. **Arquivo** ("Selecione o arquivo" / "Envie imagens JPEG, PNG, WebP ou HEIC de até 10 MB."). O colaborador toca em "Selecionar arquivo" ("Toque para selecionar um arquivo") e escolhe o arquivo. A tela lista os "Formatos aceitos" ("JPEG, PNG, WebP e HEIC"), o "Tamanho máximo de 10 MB por arquivo" e a dica "Use nomes claros para facilitar a busca". "Cancelar" sai do envio, e "Próximo" avança.
3. **Detalhes** ("Detalhes do arquivo" / "Informe o nome do arquivo."). O colaborador confere o nome e toca em "Próximo". O nome vem preenchido com o nome do arquivo escolhido e pode ser alterado. "Voltar" retorna à etapa anterior.
4. **Revisão.** A tela mostra o nome do arquivo, "Tipo: <tipo>", o tamanho ("tamanho do arquivo") e o bloco "Detalhes do envio" ("Confira as informações antes de enviar para a biblioteca da rede."), com Tipo e Tamanho. "Voltar" retorna à etapa anterior, e "Enviar arquivo" conclui.
5. Ao tocar em "Enviar arquivo", o aplicativo cria o registro do arquivo, envia o conteúdo ao armazenamento e passa ao resultado da verificação (seção 5.4). O binário não passa pelos serviços (ADR-015). Durante o envio, o botão mostra "Enviando…".

O envio é de um arquivo por vez, como nos frames.

> **PENDENTE:** definir se o envio de vários arquivos de uma vez faz parte da FEAT-ARQ-001.

### 5.2 Campos

| Campo (rótulo no frame) | Obrigatório | Comportamento e validação |
| --- | --- | --- |
| Arquivo | Sim | Um arquivo de tipo aceito e dentro do tamanho máximo. O aplicativo confere o tipo e o tamanho antes de enviar, e o servidor confere de novo (seção 5.3) |
| Nome do arquivo | **PENDENTE** | Texto, com no mínimo 1 caractere (`name` no contrato). O frame ARQ 02.7 recusa o nome inválido, e a obrigatoriedade está pendente nas fontes |

O tipo e o tamanho vêm do arquivo escolhido e não são editados. O responsável pelo envio e a data de envio são registrados pelo servidor e não aparecem como campos (contrato). A finalidade do arquivo (`purpose` no contrato) não é um campo do envio genérico: os frames não a oferecem.

> **PENDENTE:** definir quais detalhes são obrigatórios no envio e os tipos aceitos além de fotos. Os frames pedem só o nome; o Mapa do Módulo, em revisão, prevê também categoria, vínculo e permissão de visualização (item `INV-001` do [Inventário de anotações da TASK-DOC-027](../../09-tasks/documentacao/inventario-task-doc-027.md), FEAT-ARQ-001 e contrato).

### 5.3 Recusa do arquivo

A recusa tem dois momentos. No primeiro, o aplicativo ou o servidor recusam antes de o conteúdo ser enviado, e o colaborador corrige o arquivo na própria etapa Arquivo. No segundo, o servidor recusa na verificação, depois do envio (seção 5.4).

| Motivo | Quando ocorre | Mensagem | Frame |
| --- | --- | --- | --- |
| Tipo não aceito | Antes do envio, pelo aplicativo ou por `VALIDATION_ERROR` em `contentType` | Alerta "Tipo de arquivo não aceito" / "Envie JPEG, PNG, WebP ou HEIC." e "O arquivo "<nome do arquivo>" não é de um tipo aceito." | [ARQ 02.5](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2352-7097) |
| Tamanho acima do máximo | Antes do envio, pelo aplicativo ou por `VALIDATION_ERROR` em `sizeBytes` | Alerta "Arquivo acima do tamanho máximo" / "O máximo é 10 MB por arquivo." e "O arquivo "<nome do arquivo>" tem <tamanho>. Escolha um arquivo de até 10 MB." | [ARQ 02.6](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2352-7190) |
| Conteúdo diferente do tipo declarado, imagem fora dos limites, arquivo reprovado na varredura ou sem resultado no prazo | Na verificação, depois do envio | "A verificação não aprovou "<nome do arquivo>". Envie outro arquivo." | [ARQ 02.11](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2352-7674) |

Nas duas primeiras recusas, a tela permanece na etapa Arquivo, e o colaborador escolhe outro arquivo. O contrato não informa o motivo da remoção na verificação (pendência do contrato e do ADR-023). Por isso a mensagem da verificação é a mesma para os quatro casos, e a interface não diz que o arquivo continha código malicioso. A FEAT-ARQ-001 exige que o colaborador seja "informado do motivo" apenas para tipo e tamanho, e "informado da recusa" nos demais casos.

> **PENDENTE:** definir como o motivo da remoção chega ao aplicativo. Se o contrato passar a informá-lo, cada motivo da verificação ganha mensagem própria nesta seção.

### 5.4 Resultado da verificação

Depois de "Enviar arquivo", o arquivo entra em verificação e o aplicativo mostra o resultado em uma tela própria, com o resumo do arquivo (Nome, Tipo, Tamanho e Situação) e as ações "Enviar outro arquivo" e "Ver arquivos".

| Estado | Quando ocorre | Texto | Frame |
| --- | --- | --- | --- |
| Em verificação | O conteúdo foi recebido e o arquivo está em `quarantined` | "Arquivo enviado" / "Estamos verificando "<nome>". Você será avisado quando ele for liberado." Situação "Em verificação". Não há ação de abrir nem de baixar | [ARQ 02.9](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2352-7563) |
| Liberado | O arquivo passa a `released` | "Arquivo liberado" / ""<nome>" foi aprovado e já aparece na lista de arquivos." Situação "Liberado" | [ARQ 02.10](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2352-7619) |
| Recusado | O arquivo passa a `removed` | "Arquivo recusado" / "A verificação não aprovou "<nome>". Envie outro arquivo." Situação "Recusado" | [ARQ 02.11](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2352-7674) |
| Falha no envio | Falha de conexão ou `SERVICE_UNAVAILABLE` ao criar o registro ou enviar o conteúdo | Na etapa Revisão, o alerta "Não foi possível enviar o arquivo" / "Verifique sua conexão e tente novamente. Os dados foram mantidos.", e o botão passa a "Tentar novamente" | [ARQ 02.12](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2352-7463) |

O arquivo passa a `released` ou `removed` em até 15 minutos depois do envio do conteúdo (ADR-023). Passado esse prazo sem resultado, o arquivo é removido, e o estado Recusado é exibido. O arquivo em verificação nunca é apresentado como liberado por omissão. O aplicativo descobre a situação consultando o detalhe do arquivo (`getFile`), que responde em qualquer situação, inclusive `quarantined` e `removed`.

> **PENDENTE:** definir como o colaborador "será avisado" (texto do ARQ 02.9): a frequência da consulta da situação, a notificação quando a verificação termina depois de ele sair da tela e o que a tela de resultado faz quando a situação muda com ela aberta.

> **PENDENTE:** definir se, na falha, a repetição reaproveita o registro já criado e a URL de escrita ou cria outro (a validade da URL de escrita está pendente no contrato). Um arquivo que fica sem vínculo por mais de 24 horas é removido pela rotina de órfãos (ADR-015).

## 6. Mensagens de validação do envio

Junto ao campo recusado. As mensagens de tipo e de tamanho estão na seção 5.3.

| Situação | Campo | Mensagem | Frame |
| --- | --- | --- | --- |
| Nome do arquivo recusado | Nome do arquivo | "Revise o nome do arquivo." | [ARQ 02.7](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2352-7283) |
| Nenhum arquivo escolhido ao tocar em "Próximo" | Arquivo | "Selecione um arquivo." (proposto) | Sem frame |
| `VALIDATION_ERROR` sem campo identificado | Etapa | "Revise os dados do arquivo e tente novamente." (proposto) | Sem frame |

## 7. Pré-visualização

**Frames:** [ARQ 03 · Pré-visualização](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2101-4362), [ARQ 03.1 · Formato não suportado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2101-4498), [ARQ 03.2 · Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2352-7730), [ARQ 03.3 · Em verificação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2352-7801), [ARQ 03.4 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2352-7851), [ARQ 03.5 · Acesso expirado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2352-7921), [ARQ 03.6 · Arquivo indisponível](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2352-7991) e [ARQ 03.7 · Erro de carregamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2352-8061).

**Permissão:** `files.files.read`. O servidor verifica a permissão do colaborador sobre o arquivo na emissão do acesso (`getFilePreviewUrl`).

**Fluxo:**

1. O colaborador toca em um cartão da lista (seção 8). A tela mostra o nome do arquivo, o selo com o tipo e "Enviado em <data>".
2. O aplicativo consulta o detalhe e pede o acesso temporário de leitura. Com a resposta 200, o conteúdo é exibido na área de pré-visualização.
3. O bloco "Informações" mostra "Tipo" e "Enviado em".
4. "Voltar" retorna à tela de origem.

A tela de pré-visualização também é o detalhe do arquivo que a FEAT-ARQ-007 abre a partir do resultado da busca.

**Estados:**

| Estado | Quando ocorre | Comportamento | Frame |
| --- | --- | --- | --- |
| Carregando | Enquanto o detalhe e o acesso são consultados | "Carregando arquivo…" | ARQ 03.2 |
| Pré-visualização | Arquivo `released`, de tipo com pré-visualização, e acesso válido | Conteúdo exibido, com o bloco "Informações" | ARQ 03 |
| Formato sem pré-visualização | Arquivo `released` de tipo sem pré-visualização | "Pré-visualização indisponível" / "Este formato não pode ser exibido aqui." O bloco "Informações" continua visível | ARQ 03.1 |
| Em verificação | `FILE_IN_QUARANTINE` (HTTP 409), ou situação `quarantined` no detalhe | "Arquivo em verificação" / "A pré-visualização aparece quando o arquivo for liberado." Nenhum conteúdo é exibido. O bloco "Informações" continua visível | ARQ 03.3 |
| Sem permissão | `FORBIDDEN` (HTTP 403) | "Você não tem acesso a este arquivo" / "Fale com um administrador para liberar a visualização." e o botão "Voltar para arquivos" | ARQ 03.4 |
| Acesso expirado | O acesso de leitura chegou a `expiresAt` | "O acesso a este arquivo expirou" / "Solicite um novo acesso para ver o arquivo." e o botão "Solicitar novo acesso", que pede um novo acesso de leitura (`getFilePreviewUrl`) | ARQ 03.5 |
| Arquivo indisponível | `FILE_NOT_FOUND` (HTTP 404): arquivo inexistente ou removido | "Arquivo indisponível" / "Este arquivo foi removido ou não está mais disponível." e o botão "Voltar para arquivos" | ARQ 03.6 |
| Erro de carregamento | Falha de conexão ou serviço indisponível | "Não foi possível carregar o arquivo" / "Verifique sua conexão e tente novamente." e o botão "Tentar novamente" | ARQ 03.7 |

O aplicativo não guarda o acesso de leitura além de 15 minutos (ADR-015). O conteúdo deixa de ser exibido quando o acesso expira (FEAT-ARQ-002).

> **PENDENTE:** definir quais tipos de arquivo têm pré-visualização e o comportamento para os demais (FEAT-ARQ-002). O frame ARQ 03.1 mostra um arquivo HEIC sem pré-visualização, mas o ADR-015 converte o HEIC para JPEG na entrada, e o contrato aceita só imagens (seção 11.2).

> **PENDENTE:** definir se visualizar e baixar são permissões distintas (FEAT-ARQ-002). Os frames atuais não têm o botão "Baixar arquivo", e esta especificação não define o download. A mensagem do ARQ 03.1 deixou de sugerir o download.

> **PENDENTE:** definir quem pode visualizar cada arquivo enquanto as permissões por pasta, com recorte `posterior`, não existem (contrato e [TASK-ARQ-003 — Registrar detalhes e liberar a pré-visualização](../../09-tasks/backend/task-arq-003-registrar-detalhes-e-liberar-pre-visualizacao.md)).

## 8. Lista e busca de arquivos

**Frames:** [ARQ 01 · Lista](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2101-479), [ARQ 01.1 · Filtros abertos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2101-2889), [ARQ 01.7 · Filtros — Opções do filtro](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2352-2864), [ARQ 01.8 · Lista filtrada](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2352-3107), [ARQ 01.9 · Filtros — Período de datas inválido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2352-3301) e [ARQ 01.10 · Cartão em verificação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2352-3543), além dos estados da seção 4.3.

**Permissão:** `files.files.read`. O resultado só traz arquivos que o colaborador pode visualizar. Arquivos removidos e fotos de perfil nunca aparecem (contrato).

**Fluxo:**

1. O colaborador abre "Arquivos" ("Consulte, pesquise e envie documentos da rede.").
2. A lista mostra "Arquivos da rede", com a contagem de itens exibidos.
3. O colaborador busca em "Buscar arquivo" pelo nome do arquivo, sem diferenciar maiúsculas de minúsculas.
4. Em "Filtros", o painel "Filtrar arquivos" oferece os filtros da tabela abaixo, com "Limpar" e o botão "Ver <N> arquivos", que aplica os filtros (4.4). Os filtros se combinam.
5. Com filtros aplicados, a lista mostra um chip para cada um ("Data de envio: 01/09/2024 – 30/09/2024" e "Enviado por <nome>"), que pode ser removido pelo ✕, e o link "Limpar filtros", que devolve o resultado sem filtros.
6. Tocar em um cartão abre a pré-visualização (seção 7).

| Filtro (rótulo no frame) | Opções |
| --- | --- |
| Tipo de arquivo | Chips "Todos" (padrão), "JPEG", "PNG", "WebP" e "HEIC" (`contentType`) |
| Responsável pelo envio | "Todos os responsáveis" e os colaboradores (`uploadedById`) |
| Data de envio | Campos "De" e "Até" (dd/mm/aaaa) (`uploadedFrom` e `uploadedTo`). Data inicial posterior à final é recusada com "A data inicial não pode ser maior que a final." (ARQ 01.9) |

**Conteúdo do cartão:** ícone de documento, nome, "Enviado em <data>" (dd/mm/aaaa) e selo com o tipo do arquivo (como "JPEG"). O cartão não tem selo de situação, porque a busca só devolve arquivos liberados ([DEC-011](https://suricatotask.lovable.app/decisoes), q1). A ordem padrão é do envio mais recente para o mais antigo, com "Mostrar mais".

**Carga e ordenação.** A lista pede 10 itens por vez (`pageSize=10`) e oferece "Ordenar" com os valores de `sortBy` e `sortOrder` do contrato, conforme a seção 4.4.

> **PENDENTE:** definir os campos de busca e se a busca alcança o conteúdo do arquivo (FEAT-ARQ-007). Definir também se o resultado pode ser exportado: os frames não oferecem a exportação.

> **PENDENTE:** o contrato devolve só `uploadedById`. O nome do chip "Enviado por" e as opções do filtro "Responsável pelo envio" pertencem ao Serviço de Usuários (ADR-001), e a forma de obtê-los ainda não está definida.

> **PENDENTE:** definir se "Até" inclui o dia escolhido. O contrato trata `uploadedTo` como exclusivo.

## 9. Estados por tela

"X" indica o estado especificado nesta especificação; "—" indica que não se aplica.

| Estado | Envio | Pré-visualização | Lista e busca |
| --- | --- | --- | --- |
| Carregando | — | X | X |
| Vazio | — | — | X |
| Nenhum resultado | — | — | X |
| Erro | X (falha no envio) | X | X |
| Sem permissão | X | X | X |
| Em verificação | X | X | — |
| Recusado | X | X (arquivo indisponível) | — |
| Acesso expirado | — | X | — |

## 10. Pendências

> **PENDENTE:** definir os detalhes obrigatórios do envio e os tipos, os tamanhos e a retenção dos arquivos que não são fotos (`INV-001`). Afeta as três etapas do envio e o filtro de tipo.

> **PENDENTE:** definir como o motivo da remoção na verificação chega ao aplicativo, o aviso ao fim da verificação e a repetição do envio em falha, com a validade da URL de escrita. Definir se o envio de vários arquivos faz parte da FEAT-ARQ-001.

> **PENDENTE:** definir quais tipos têm pré-visualização, se baixar é uma permissão distinta e quem visualiza cada arquivo sem permissões por pasta (FEAT-ARQ-002).

> **PENDENTE:** definir os campos de busca, o alcance da busca no conteúdo, a exportação, a origem dos nomes do filtro "Enviado por" e se "Até" é inclusivo (FEAT-ARQ-007).

> **PENDENTE:** definir se o botão "Enviar arquivo" é oculto sem `files.files.create`, onde as telas de Arquivos ficam no aplicativo (menu e navegação) e em qual cliente são implementadas, conforme a pendência da TASK-ARQ-005.

## 11. Frames a desenhar e divergências dos frames

### 11.1 Estados sem frame

Os frames de Arquivos cobrem a lista e seus estados, os filtros, as três etapas do envio com suas recusas e resultados, e a pré-visualização com seus estados. Faltam os frames de:

| Tela | Estados sem frame |
| --- | --- |
| Envio | Nenhum arquivo escolhido ao tocar em "Próximo"; `VALIDATION_ERROR` sem campo identificado; aviso "Continuar de onde parou?" (4.4) |
| Lista | "Mostrar mais 10" e a contagem "Mostrando 10 de <total>", no lugar de 6 itens; estados de carregando e de erro do "Mostrar mais"; opções de "Ordenar"; botão de filtros com 0 e sem número (4.4) |

O Inventário de wireframes lista só os frames ARQ 01 a ARQ 03.1. Os 22 frames novos (ARQ 01.5 a ARQ 01.10, ARQ 02.4 a ARQ 02.13 e ARQ 03.2 a ARQ 03.7) estão no Figma e ainda não constam dele.

### 11.2 Divergências entre frames e fontes

| Frame | Divergência | Fonte |
| --- | --- | --- |
| ARQ 03.1 e ARQ 03.3 | O exemplo de arquivo sem pré-visualização e o de arquivo em verificação são HEIC, e o cartão "Quarto standard" do ARQ 01 tem o selo "HEIC" | ADR-015: o HEIC é convertido para JPEG na entrada, e só o arquivo convertido é armazenado. Nenhum dos quatro tipos aceitos é, em princípio, um formato sem pré-visualização |
| ARQ 02.2 | O envio pede só o nome do arquivo | O Mapa do Módulo, em revisão, prevê categoria, vínculo e permissão de visualização; a FEAT-ARQ-001 deixa os detalhes obrigatórios pendentes |
| ARQ 01.8 | O chip "Enviado por <nome>" aparece na lista filtrada, mas os cartões e a pré-visualização não mostram quem enviou o arquivo | O contrato devolve só `uploadedById`; o nome pertence ao Serviço de Usuários (ADR-001) |

## 12. Componentes do Design System

Os componentes abaixo são citados pelo nome do [Design System do SURA](../design-system/design-system-do-sura.md), conforme o papel de cada um; valores visuais permanecem no Figma e no Design System.

| Uso | Componente |
| --- | --- |
| Cabeçalho do aplicativo nas telas autenticadas | Navbar: Top |
| Campos de busca, nome do arquivo e datas | Input |
| Responsável pelo envio | Dropdown |
| Tipo de arquivo do filtro, tipo e situação do arquivo e chips de filtros aplicados | Badge & Chip |
| Ações da tela | Button |
| Cartões de arquivo e blocos de detalhes | Card |
| "Mostrar mais" da lista, no lugar da paginação (4.4) | **PENDENTE**: `Pagination` deixa de ser usado, e o componente do botão não está definido |
| Etapas do envio | Stepper |
| Sem permissão para enviar | Pop-Up |
| Avisos e erros | Alert |
| Carregando | Loader |

> **PENDENTE:** as camadas dos frames de Arquivos usam nomes locais, como "Dashboard Main Scroll" e "Status", e não indicam as instâncias do Design System. Confirmar com UX/UI o componente de cada uso, inclusive o da área de pré-visualização.

## Referências

- [TASK-UX-013 — Especificar as telas de Arquivos do MVP](../../09-tasks/ux-ui/task-ux-013-especificar-telas-de-arquivos.md);
- [TASK-ARQ-005 — Implementar as telas de arquivos](../../09-tasks/frontend/task-arq-005-telas-de-arquivos.md);
- FEAT-ARQ-001, FEAT-ARQ-002 e FEAT-ARQ-007, citadas na seção 1;
- [Contrato OpenAPI de Arquivos](../../04-contratos/openapi/arquivos.openapi.yaml);
- [TASK-DOC-056 — Registrar os padrões transversais das telas revisadas](../../09-tasks/documentacao/task-doc-056-padroes-transversais-das-telas-revisadas.md), origem da seção 4.4;
- [Referências do Figma](../figma/referencias-do-figma.md) e [Inventário de wireframes](../figma/inventario-de-wireframes.md).
