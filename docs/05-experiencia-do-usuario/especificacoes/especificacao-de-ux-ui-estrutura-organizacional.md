---
tipo: ux
status: aprovado
modulo: estrutura-organizacional
area: ux-ui
atualizado_em: 2026-12-14
tags:
  - tipo/ux
  - status/aprovado
  - modulo/estrutura-organizacional
  - area/ux-ui
---

# Especificação de UX/UI — Estrutura Organizacional

**S.U.R.A. — Estrutura Organizacional**

## 1. Objetivo e escopo

Esta especificação define o comportamento, os estados, as validações e as mensagens das telas de propriedades, setores e cargos do MVP, para orientar a [TASK-ORG-012 — Implementar as telas de propriedades](../../09-tasks/frontend/task-org-012-telas-de-propriedades.md) e a [TASK-ORG-013 — Implementar as telas de setores e cargos](../../09-tasks/frontend/task-org-013-telas-de-setores-e-cargos.md). É o entregável da [TASK-UX-011 — Especificar as telas de Estrutura Organizacional do MVP](../../09-tasks/ux-ui/task-ux-011-especificar-telas-de-estrutura-organizacional.md).

### Incluído

- Propriedades: lista com busca e filtros, cadastro, detalhe, edição e inativação, incluindo a foto e os setores vinculados ([FEAT-ORG-001](../../03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md) e [FEAT-ORG-002](../../03-modulos/estrutura-organizacional/features/feat-org-002-vinculo-de-setores-a-propriedade.md));
- setores: lista com busca, filtros e relatório, cadastro, detalhe, edição e inativação ([FEAT-ORG-003](../../03-modulos/estrutura-organizacional/features/feat-org-003-cadastro-e-manutencao-de-setores.md) e [FEAT-ORG-004](../../03-modulos/estrutura-organizacional/features/feat-org-004-vinculo-de-cargos-ao-setor.md));
- catálogo de cargos: lista com busca, cadastro, detalhe, edição e inativação ([FEAT-ORG-005](../../03-modulos/estrutura-organizacional/features/feat-org-005-catalogo-de-cargos.md));
- busca e filtros de cada lista ([FEAT-ORG-007](../../03-modulos/estrutura-organizacional/features/feat-org-007-busca-na-estrutura-organizacional.md));
- reativação de propriedade, setor e cargo inativos (5.8, 6.7 e 7.6) e preenchimento do endereço da propriedade pelo CEP (5.2.1), acrescentados pela [TASK-UX-018 — Especificar a reativação e o preenchimento do endereço pelo CEP em Estrutura Organizacional](../../09-tasks/ux-ui/task-ux-018-especificar-reativacao-e-preenchimento-por-cep-em-estrutura.md);
- histórico de propriedade, setor e cargo, com o "Histórico recente" no detalhe, e o conteúdo de "Ver alterações" no conflito de edição (4.3 e 4.6), acrescentados pela [TASK-DOC-064 — Definir o histórico e o "Ver alterações" da Estrutura Organizacional](../../09-tasks/documentacao/task-doc-064-historico-e-ver-alteracoes.md), conforme a [FEAT-ORG-006 — Histórico de propriedades, setores e cargos](../../03-modulos/estrutura-organizacional/features/feat-org-006-historico-da-estrutura-organizacional.md);
- estados de carregando, vazio, nenhum resultado, erro, sem permissão, confirmação, alteração salva e conflito de edição concorrente.

### Fora do escopo

- Ocupantes do cargo e inativação de usuários pela propriedade, cujo recorte é `posterior`, conforme a TASK-UX-011. O histórico, que a TASK-UX-011 também punha como `posterior`, entra no MVP por decisão de Eduardo Kipper de 2026-11-06, registrada na decisão DOC-064 do Suricato, com consulta só do Administrador (4.6);
- as telas do menu Vínculos — setores do tipo de propriedade, cargos do setor, perfis e cargo superior do cargo e permissões do perfil —, descritas na [FEAT-ORG-008 — Vínculos](../../03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md) e especificadas na [TASK-UX-016 — Especificar as telas de Vínculos](../../09-tasks/ux-ui/task-ux-016-especificar-as-telas-de-vinculos.md). Por decisão de Eduardo Kipper de 2026-10-09, registrada na [TASK-DOC-043](../../09-tasks/documentacao/task-doc-043-documentar-o-menu-de-vinculos.md), os cadastros de setor e de cargo não mantêm vínculos;
- propriedades visuais, medidas, cores e tipografia, que permanecem no Figma e no Design System;
- decisão das regras de negócio em aberto nas Feature Specs, que permanecem como pendências na seção 11.

> **Decisão de recorte:** por Eduardo Kipper em 2026-10-22, a transferência de usuários ([FEAT-USER-005 — Transferência de usuário](../../03-modulos/usuarios/features/feat-user-005-transferencia-de-usuario.md)) passa do recorte `posterior` para `entrega de 23/10`, para destravar os testes sem mocks. Por isso, ela saiu do "Fora do escopo" acima. A transferência é do módulo de Usuários: o backend é a [TASK-USER-017 — Transferir usuário de propriedade ou de setor](../../09-tasks/backend/task-user-017-transferir-usuario.md), e a tela é especificada na Especificação de UX/UI de Usuários pela [TASK-UX-019 — Especificar a transferência de usuário](../../09-tasks/ux-ui/task-ux-019-especificar-a-transferencia-de-usuario.md), que a coloca no detalhe do usuário.

> **PENDENTE:** definir se a tela da propriedade também oferece a transferência dos usuários vinculados, como prevê o inventário de funcionalidades ("Aparece na tela da propriedade"), ou se a ação fica só no detalhe do usuário.

## 2. Fontes e situação delas

| Fonte | Status | Uso nesta especificação |
| --- | --- | --- |
| Feature Specs FEAT-ORG-001 a 005 e 007 | aprovado | Comportamento esperado e critérios |
| [ADR-015 — Fotos pelo Serviço de Arquivos](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md), [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md), [ADR-018 — Exportação CSV direta e localizada](../../02-arquitetura/adrs/ADR-018-exportacao-csv-direta-localizada.md), [ADR-019 — Respostas e erros de autorização](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) e [ADR-020 — Catálogo de cargos em rota própria](../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md) | aprovado | Foto, vínculo de setores, controle otimista, relatório, códigos de erro e catálogo de cargos |
| [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml) | vigente, completado pela [TASK-DOC-038](../../09-tasks/documentacao/task-doc-038-completar-contrato-de-estrutura-para-as-features.md) , pela [TASK-DOC-042](../../09-tasks/documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md) e, na reativação de setor e de propriedade, pela [TASK-DOC-047](../../09-tasks/documentacao/task-doc-047-registrar-reativacao-de-setor-e-propriedade-no-contrato.md) | Campos, valores, operações, permissões e códigos de erro |
| [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md) | em revisão, ainda não validado | Regras citadas por identificador |
| [Matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md) | aprovado | Permissão de cada ação |
| [Fluxos principais do usuário de Estrutura Organizacional](../userflows/fluxos-principais-do-usuario-estrutura-organizacional.md) e [Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md), seções 16 e 17 | em revisão, ainda não validado | Navegação e estados previstos |
| [Inventário de wireframes](../figma/inventario-de-wireframes.md) e [Design System do SURA](../design-system/design-system-do-sura.md) | aprovado | Frames e componentes |
| [Conteúdo e Mensagens — Estrutura Organizacional](../conteudo-e-mensagens/mensagens-de-estrutura-organizacional.md) | aprovado | Textos das mensagens que os frames não trazem |
| [ADR-027 — Consulta de endereço por CEP com ViaCEP](../../02-arquitetura/adrs/ADR-027-consulta-de-endereco-por-cep-com-viacep.md) e [Contrato OpenAPI — Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), `lookupAddressByPostalCode` | aprovado, decisão aceita; contrato vigente | Consulta do endereço pelo CEP (5.2.1). O ADR trata do autocadastro; o uso na propriedade foi decidido em 2026-10-23 e aguarda a confirmação do decisor do ADR |
| [Especificação de UX/UI — Usuários](especificacao-de-ux-ui-usuarios.md), etapa Endereço do autocadastro | aprovado | Referência de comportamento e de textos da consulta do CEP |

Os frames foram consultados no Figma em 2026-10-08. Os textos entre aspas nesta especificação foram transcritos dos frames. As mensagens que os frames não trazem estão no [Conteúdo e Mensagens — Estrutura Organizacional](../conteudo-e-mensagens/mensagens-de-estrutura-organizacional.md), citado abaixo como "Mensagens".

## 3. Decisões de experiência

1. **Listas mostram todas as situações por padrão.** O filtro de situação começa em "Todas", que inclui os inativos, e restringe a lista a uma situação quando o colaborador escolhe outra opção (4.1, `RN-ORG-167` a `RN-ORG-170`).
2. **Cadastros longos são divididos em etapas com revisão.** Propriedade em quatro etapas (Dados, Endereço, Contato, Foto); setor em duas (Dados, Revisão), sem a etapa Cargos dos frames; cargo em duas (Dados, Revisão).
3. **A edição é feita por seção.** As telas de edição têm o seletor "Seção da edição" e salvam a seção aberta. Todas mostram a nota "As alterações serão registradas no histórico".
4. **Os setores de uma propriedade são somente leitura.** Eles vêm do tipo de propriedade e são alterados em uma operação própria, que atinge todas as propriedades do tipo (ADR-017).
5. **Edição sobre versão desatualizada nunca sobrescreve.** Ao receber HTTP 412, o aplicativo recarrega o registro e mostra o que mudou antes de nova tentativa (ADR-017 e [TASK-ORG-006](../../09-tasks/frontend/task-org-006-ajustes-do-aplicativo-de-estrutura.md)).
6. **Ações sensíveis pedem confirmação.** Inativar e alterar setores do tipo exigem confirmação explícita ([Matriz de permissões](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md) e seção 16 do Mapa do Módulo).
7. **Não há exclusão.** Nenhuma tela oferece excluir propriedade, setor ou cargo (`RN-ORG-11` e `RN-ORG-72`). A API exclui o cargo que nunca entrou em uso (`RN-ORG-96`), mas, por decisão de Eduardo Kipper de 2026-10-13, a tela do cargo oferece somente a inativação no MVP.
8. **Falha de serviço vizinho não derruba a tela.** Sem o Serviço de Arquivos, a propriedade aparece sem foto; sem o Serviço de Usuários, as contagens e os colaboradores não aparecem e o restante da tela funciona (FEAT-ORG-001 e FEAT-ORG-005).
9. **Códigos internos não aparecem.** O código da propriedade (`PRO-0001`), do setor (`SET-0001`) e do cargo (`CAR-0001`) é gerado pelo sistema e não aparece em nenhuma tela (`RN-ORG-02`, `RN-ORG-66` e `RN-ORG-88`).

## 4. Padrões comuns às telas

### 4.1 Estados das listas

| Estado | Quando ocorre | Comportamento | Frames |
| --- | --- | --- | --- |
| Carregando | Ao abrir a lista, buscar, filtrar ou ordenar | Cards em esqueleto no lugar dos registros e o texto "Carregando propriedades…", "Carregando setores…" ou "Carregando cargos…"; busca e filtros permanecem visíveis | [PROP 01.5](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2235-1136), [SET 01.5](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2235-1653), [CARG 01.5](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2235-2541) |
| Preenchido | A consulta retorna registros | Cards, contagem acumulada "Mostrando <carregados> de <total> <entidade>", controle "Ordenar" e o botão "Mostrar mais" (4.4) | PROP 01, SET 01, CARG 01 |
| Vazio | Não há nenhum registro cadastrado | Bloco com título, texto e o botão de adicionar dentro dele; o botão de adicionar continua fixo no rodapé | PROP 01.3, SET 01.3, [CARG 07.08](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3124-5545) |
| Nenhum resultado | A busca ou os filtros não retornam registros | Bloco com título, texto que repete o termo buscado e o botão "Limpar busca", que limpa a busca e os filtros; a contagem continua visível, com zero ("0 propriedades", "0 setores", "0 cargos"); "Mostrar mais" não aparece | PROP 01.2, SET 01.2, [CARG 07.09](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3124-5610) |
| Erro de carregamento | A consulta falha, ou falta conexão antes de qualquer registro ser carregado | Bloco com título, "Verifique sua conexão e tente novamente." e o botão "Tentar novamente", que repete a consulta | PROP 01.4, SET 01.4, [CARG 07.10](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3124-5679) |
| Sem conexão | Falta conexão com registros já na tela | Faixa de sem conexão com o texto e o comportamento do frame da tela; os registros, a busca e os filtros ficam na tela. A faixa só tem "Tentar novamente" quando o frame o mostra; sem o botão, o aplicativo tira a faixa sozinho quando a conexão volta. O que o frame bloqueia, como o botão de adicionar, volta a ser liberado com a conexão | [CARG 07.13](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3124-5919) |
| Sem permissão | O colaborador não tem a permissão de leitura da entidade | A lista e a busca não são exibidas (FEAT-ORG-007). A tela mantém o título e o subtítulo e mostra "Você não tem acesso a esta área", "Fale com um administrador para liberar a visualização de <entidade>." e o botão "Voltar ao início" | [PROP 01.6](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2235-1309), [SET 01.6](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2235-1874), [CARG 01.6](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2235-2841) |

> **Decisão:** por Bianca Volpato em 2026-12-10, na [DEC-096](https://suricatotask.lovable.app/decisoes), a partir da conferência das telas de Cargos da SPEC-007: nas listas de propriedades, setores e cargos, o botão de adicionar fica fixo no rodapé também no estado vazio (q1), e a contagem continua visível, com zero, no estado de nenhum resultado (q2). Cada faixa de sem conexão segue o texto e o comportamento do seu frame, sem "Tentar novamente" quando o frame não o mostra (q3). A q3 substitui o texto único "Sem conexão. Verifique a internet e tente novamente." da DEC-029 q5 e da DEC-031 q3. O erro de carregamento mantém o texto das Mensagens.

Regras comuns de busca e paginação (FEAT-ORG-007):

- os inativos aparecem na opção padrão do filtro de situação, "Todas", e somem quando o filtro pede outra situação;
- uma página pedida além da última devolve a última página;
- o resultado informa o total de itens e de páginas;
- o colaborador pode limpar a busca e os filtros.

> **Decisão:** por Bianca Volpato em 2026-10-08, o botão "Limpar busca" limpa também os filtros aplicados, em coerência com o texto "Revise a busca ou limpe os filtros" dos frames de nenhum resultado.

> Os frames [PROP 01.7](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2235-1465), [SET 01.7](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2235-2305) e [CARG 01.7](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2235-3430) desenham o campo "Situação" do painel de filtros, com as opções "Todas", "Ativas" e "Inativas". Essas opções valem para as três listas, conforme as decisões abaixo.

**Filtro de situação.** O campo "Situação" oferece as opções abaixo, com "Todas" como padrão:

| Lista | Opções |
| --- | --- |
| Propriedades | "Todas" (padrão), "Ativas" e "Inativas" |
| Setores | "Todas" (padrão), "Ativas" e "Inativas" |
| Cargos | "Todas" (padrão), "Ativas" e "Inativas" |

| Opção | Parâmetro enviado | Resultado |
| --- | --- | --- |
| Todas (padrão) | `status=all` | Todos os itens, inclusive os inativos |
| Ativas | `status=active` | Só os itens ativos |
| Inativas | `status=inactive` | Só os itens inativos |

"Limpar" e "Limpar busca" voltam a situação para "Todas". O filtro envia uma situação por vez, e "Todas" envia o valor `all` do contrato; omitir `status` continua devolvendo só os itens não inativos e não é usado pelo filtro.

**Selo de situação.** O card mostra o selo de ativa ou de inativa, que não depende só de cor (5.1). Não há selo "Em implantação".

> **Decisão:** por Bianca Volpato e Eduardo Kipper em 2026-10-28, pela [TASK-DOC-057 — Definir o filtro de situação e o status múltiplo nas listagens](../../09-tasks/documentacao/task-doc-057-filtro-de-situacao-e-status-multiplo-nas-listagens.md): o filtro de situação das listas de propriedades, setores e cargos volta a oferecer "Todas", como nos frames [PROP 01.1](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-8502), [SET 01.7](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-12383) e [CARG 01.7](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-14816) da página REVIEW TELAS, e "Todas" é o padrão e inclui os inativos. A decisão substitui a de 2026-10-23, abaixo.

> **Decisão:** pelo Tech Lead, na mesma TASK-DOC-057 (DOC-057 do Suricato), em 2026-10-28 (q3), o filtro aceita uma situação por vez, sem status múltiplo, porque só existem as situações ativa e inativa; em 2026-11-06 (q2), "Em implantação" não aparece no filtro nem nos selos. Pela [DEC-012](https://suricatotask.lovable.app/decisoes), do Tech Lead, de 2026-11-16, "Todas" envia `status=all`, valor novo do contrato. Pela mesma DEC-012 (q1, atualizada em 2026-11-17), o `status=all` é implementado no `org-api` pela [TASK-ORG-050](../../09-tasks/backend/task-org-050-status-multiplo-nas-listagens.md), revista no lugar, e no aplicativo pelas TASK-ORG-029, TASK-ORG-036 e TASK-ORG-041. Essas decisões substituem o status múltiplo e a opção "Em implantação" da decisão de 2026-10-28 acima.

> **Decisão substituída:** por Bianca Volpato em 2026-10-23, em resposta à pendência da [TASK-ORG-027 — Ajustes do aplicativo de Estrutura vistos no teste sem mocks](../../09-tasks/frontend/task-org-027-ajustes-do-aplicativo-vistos-no-teste-sem-mocks.md) e ao item 4 da issue [SURA-Team/docs-sura#191](https://github.com/SURA-Team/docs-sura/issues/191): o filtro de situação deixa de oferecer "Todas" e passa a ter "Ativas" como padrão, porque o contrato aceita uma situação por vez e devolve os não inativos quando `status` é omitido. A decisão vale para propriedades, setores e cargos e mantém o contrato e o aplicativo sem chamadas combinadas.

> A lista filtrada aparece em [PROP 01.8](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2260-1859), [SET 01.8](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2260-2195) e [CARG 01.8](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2260-2644), com chips dos filtros aplicados (por exemplo, "Tipo: Hotel" e "Região: Sul"), o link "Limpar filtros" e a contagem "Mostrando 1–3 de 3 propriedades". As opções dos filtros aparecem em [PROP 01.9](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2260-2016), [SET 01.9](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2260-2414) e [CARG 01.9](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2260-2928). No PROP 01.9, o filtro escolhido ainda não foi aplicado: a lista só é filtrada ao tocar em "Aplicar filtros".

> O filtro de situação é o parâmetro `status` das listagens do contrato (`RN-ORG-168`).

> **Decisão:** por Eduardo Kipper e Bianca Volpato em 2026-10-29, pela [TASK-DOC-056 — Registrar os padrões transversais das telas revisadas](../../09-tasks/documentacao/task-doc-056-padroes-transversais-das-telas-revisadas.md): com "Todas" como padrão, as listas de propriedades, setores e cargos abrem em ordem alfabética ("Nome" com a seta para cima, `sortBy=name` e `sortOrder=asc`), sem prioridade por situação. Os inativos se distinguem pelo selo de situação, que não depende só de cor (seção 9). A decisão responde à pendência deixada pela TASK-DOC-057 sobre a prioridade por situação na ordenação (4.4).

### 4.2 Estados dos formulários e das ações

| Estado | Comportamento | Frames |
| --- | --- | --- |
| Validação de campo | Mensagem associada ao campo recusado; o envio fica bloqueado enquanto houver erro. O erro do servidor identifica o campo, mas nunca devolve o valor (`VALIDATION_ERROR`). Os frames mostram o aviso "Corrija os campos destacados para continuar." acima do formulário e, nos campos recusados, "Campo obrigatório." ou "Selecione uma opção válida." | [PROP 02.5 · Erros de validação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2238-1435), [SET 02.5](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2238-1705), [CARG 02.5](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2238-1958) |
| Enviando | O botão de envio mostra "Enviando…" com indicador e fica bloqueado enquanto a operação está em andamento; os demais botões ficam esmaecidos; texto na seção 3.2 das Mensagens | [PROP 02.6 · Enviando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2238-1529), [SET 02.6](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2238-1783), [CARG 02.6](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2238-2049) |
| Alteração salva | O registro é atualizado e a tela de edição mostra o aviso "Alterações salvas" com "O histórico da propriedade foi atualizado.", "do setor" ou "do cargo"; texto na seção 3.3 das Mensagens | [PROP 04.5](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2238-1619), [SET 04.5](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2238-1865), [CARG 04.1](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2238-2112) |
| Confirmação | Pop-up com título, texto, ação de confirmar e "Cancelar"; textos nas seções 4.3, 4.4, 4.6, 5.2, 5.4, 6.2 e 6.4 das Mensagens | [SET 04 · Pop-up Atenção](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2013-19149) e os pop-ups de inativação (5.5, 6.5 e 7.5) e de remoção da foto (5.4). Os pop-ups de reativação (5.8, 6.7 e 7.6) ainda não têm frame (seção 11) |
| Conflito de edição concorrente | Ver 4.3. Não se aplica ao cargo | [PROP 04.6](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2238-1689), [SET 04.6](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2238-1942) |
| Sem permissão para a ação | A ação não é oferecida a quem não tem a permissão; se o servidor recusar com `FORBIDDEN`, a tela informa que a ação não está disponível, sem mostrar a permissão técnica; textos na seção 3.1 das Mensagens, que cobre também a lista sem permissão de leitura | [PROP 07](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2253-5248), [SET 07](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2253-5418), [CARG 07](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2253-5569). O pop-up diz "Sem permissão para esta ação" / "Seu perfil não permite <inativar, cadastrar ou editar> <propriedades, setores ou cargos>. Fale com o administrador do SURA.", com "Entendi". Há um frame para cada ação: cadastrar em [PROP 07.1](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2262-2268), [SET 07.1](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2262-2290) e [CARG 07.1](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2262-2312); editar em [PROP 07.2](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2262-2279), [SET 07.2](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2262-2301) e [CARG 07.2](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2262-2323) |
| Cancelar no cadastro | Nos cadastros em etapas, "Cancelar" sai do cadastro sem enviar e sem pedir confirmação, e mantém o rascunho no aparelho (4.5) | — |
| Cancelar na edição | "Cancelar" sai da edição sem salvar. Com dados alterados, pede confirmação: "Descartar alterações?" / "Você fez alterações que ainda não foram salvas. Se sair agora, elas serão perdidas.", com "Descartar" e "Continuar editando"; texto na seção 3.6 das Mensagens | [PROP 04.8](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2253-5232), [SET 04.7](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2253-5402), [CARG 04.3](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2253-5553) |

> **Decisão:** por Eduardo Kipper e Bianca Volpato em 2026-10-29, pela [TASK-DOC-056](../../09-tasks/documentacao/task-doc-056-padroes-transversais-das-telas-revisadas.md): nos cadastros em etapas, "Cancelar" só sai do cadastro e mantém o rascunho (4.5). A decisão substitui a parte de "Cancelar" da decisão de 2026-10-08, abaixo. Na edição, "Cancelar" continua saindo sem salvar, com a confirmação "Descartar alterações?".

> **Decisão substituída em parte:** por Bianca Volpato em 2026-10-08, nos cadastros em etapas o link "Voltar" retorna à etapa anterior, e o botão "Cancelar" sai do fluxo sem salvar. O comportamento de "Voltar" continua valendo.

> Para os estados que os frames desenham, valem os textos dos frames. O [Conteúdo e Mensagens — Estrutura Organizacional](../conteudo-e-mensagens/mensagens-de-estrutura-organizacional.md) foi alinhado a eles em 2026-10-08 e mantém só os textos que os frames não trazem.

### 4.3 Conflito de edição concorrente

Aplica-se à edição e à inativação da propriedade e do setor, à alteração dos setores de um tipo de propriedade e à alteração da lista de cargos de um setor, que exigem `If-Match` no contrato (ADR-017). Não se aplica ao cargo.

1. O aplicativo guarda o `ETag` da leitura e o envia em `If-Match` ao salvar.
2. Se o servidor responder HTTP 412 com `PRECONDITION_FAILED`, a alteração não é salva.
3. O aplicativo recarrega o registro e mostra ao colaborador o que mudou, antes de permitir nova tentativa.
4. O aplicativo não repete o envio automaticamente nem sobrescreve a alteração da outra pessoa.

Os frames [PROP 04.6](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2238-1689) e [SET 04.6](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2238-1942) trazem o pop-up "Edição em conflito" / "Outra pessoa atualizou <esta propriedade ou este setor> enquanto você editava. Suas alterações não foram salvas e nada foi sobrescrito.", com as ações "Ver alterações" e "Recarregar versão atual". O texto está na seção 3.5 das Mensagens. O frame [CARG 04.2](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2238-2188) deixa de ser usado, porque o cargo não tem controle otimista.

**Ver alterações:** por decisão de Eduardo Kipper de 2026-11-06, registrada na decisão DOC-064 do Suricato, "Ver alterações" mostra os campos que a outra pessoa alterou, cada um com o valor de quando o colaborador abriu a edição e o da versão atual. Não mostra quem alterou nem quando: a [SPEC-012 — Histórico de propriedades, setores e cargos](../../../specs/012-historico-da-estrutura/spec.md) (FR-015), de 2026-12-09, segue o [HIST 12.22](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3136-6283) e substitui nesse ponto a DOC-064 (q3). Quem precisa desse dado consulta o histórico (4.6), com a permissão. Em seguida, o colaborador escolhe entre:

- descartar as próprias mudanças e ficar com a versão atual; ou
- revisar as próprias mudanças sobre a versão atual, com os campos em conflito destacados, e salvar de novo com o `ETag` da versão atual.

> **Decisão:** por Bianca Volpato em 2026-11-11, na revisão do SURA-Team/docs-sura#242, "Ver alterações" nos demais casos desta seção:
>
> - na inativação da propriedade e do setor, em que não há mudanças próprias para revisar, mostra o que a outra pessoa alterou e oferece "Cancelar", que fica com a versão atual sem inativar, ou confirmar de novo a inativação sobre a versão atual, com o `ETag` dela;
> - na alteração dos setores do tipo de propriedade e da lista de cargos do setor, mostra os itens que a outra pessoa incluiu e retirou e oferece descartar a própria seleção ou revisá-la sobre a lista atual, com os itens em conflito destacados.

> **Direção:** por sugestão de Bianca Volpato na revisão de 2026-11-15 do SURA-Team/docs-sura#242, os campos alterados pela outra pessoa, com o valor anterior e o novo, saem da comparação entre a versão que o colaborador abriu e a versão atual, recarregada depois do HTTP 412. Assim, "Ver alterações" não depende das operações de histórico (4.6) para mostrar os campos.

> Os textos de "Ver alterações" e das duas escolhas estão nos frames [HIST 12.22 · Preenchido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3136-6283), [HIST 12.23 · Erro ao carregar a versão atual](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3136-6355), [HIST 12.24 · Descartar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3136-6429) e [HIST 12.25 · Revisar sobre a versão atual](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3136-6434).

> **Decisão:** por Bianca Volpato em 2026-10-08, a edição e a inativação de setores teriam o mesmo controle otimista da propriedade, e o contrato as declara com `If-Match` (`updateSector` e `inactivateSector`). Por decisão de Eduardo Kipper de 2026-10-09, registrada na [TASK-DOC-042](../../09-tasks/documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md), a edição e a inativação de cargo não têm controle otimista.

### 4.4 Carga, contagem e ordenação das listas

Valem para as listas de propriedades, setores e cargos e para as listas internas das telas, como a de propriedades no detalhe do setor (6.3). Os mesmos padrões valem para as listas de Usuários e de Arquivos, nas especificações de cada módulo.

**"Mostrar mais".** A lista não tem paginação por páginas. Ela carrega 10 itens por vez:

1. A primeira consulta pede `page=1` e `pageSize=10`.
2. No fim da lista, o botão "Mostrar mais 10" pede a página seguinte, com o mesmo `pageSize` e a mesma busca, os mesmos filtros e a mesma ordem, e acrescenta os itens abaixo dos que já estão na tela.
3. Quando faltam menos de 10 itens, o botão mostra a quantidade que falta, por exemplo "Mostrar mais 3".
4. A contagem é acumulada e usa o `totalItems` da resposta: "Mostrando 10 de 70 propriedades" e, depois de um toque em "Mostrar mais", "Mostrando 20 de 70 propriedades".
5. Quando todos os itens foram carregados, o botão some.

> **Decisão:** por Eduardo Kipper e Bianca Volpato em 2026-10-29, pela [TASK-DOC-056](../../09-tasks/documentacao/task-doc-056-padroes-transversais-das-telas-revisadas.md): "Mostrar mais" substitui a paginação por páginas em todas as listas, inclusive nas de colaboradores e de vínculos, que nos frames mostram "Mostrando 1–8 de N". Cada carga traz 10 itens, valor único para todas as listas, no lugar dos 6, 7 e 8 dos frames e do padrão de 20 do contrato. O botão mostra 10 ou a quantidade que falta, a contagem é acumulada, e o botão some quando não há mais itens.

> **PENDENTE:** o estado do botão enquanto a próxima carga é consultada e a falha ao carregar mais itens não têm frame nem decisão. Pedido a Bianca Volpato em 2026-10-29 (UX).

**Contagem no painel de filtros.** O botão que aplica os filtros mostra quantos itens a lista terá com os filtros escolhidos, antes de aplicá-los: "Ver 58 propriedades", "Ver 18 setores" e "Ver 24 cargos". O número muda a cada filtro escolhido, e a lista só muda ao tocar no botão. O número é o `totalItems` da resposta da própria listagem (`listProperties`, `listSectors` ou `listJobTitles`), consultada com os filtros escolhidos, sem mudança no contrato.

- Sem nenhum item com os filtros escolhidos, o botão mostra 0, como em "Ver 0 propriedades".
- Se a contagem falhar, o botão aparece sem número, como em "Ver propriedades" (proposto).

> **Decisão:** por Eduardo Kipper e Bianca Volpato em 2026-10-29, pela [TASK-DOC-056](../../09-tasks/documentacao/task-doc-056-padroes-transversais-das-telas-revisadas.md): o botão do painel de filtros mostra a contagem dos itens que atendem aos filtros escolhidos, antes de aplicá-los; com zero itens, mostra 0, e na falha da contagem não mostra número. Por Eduardo Kipper, na mesma data, o número vem do `totalItems` da listagem, sem operação de contagem nova.

> **PENDENTE:** definir o que o botão mostra enquanto a contagem é consultada (UX).

**Ordenação.** Cada lista tem o controle "Ordenar" ao lado da contagem, com dois critérios, "Nome" e "Data", e uma seta que define a direção: seta para cima, crescente; seta para baixo, decrescente. O critério e a seta correspondem aos valores de `sortBy` e `sortOrder` do contrato:

| Critério | `sortBy` | Seta para cima | Seta para baixo |
| --- | --- | --- | --- |
| "Nome" | `name` | `asc` (A a Z) | `desc` (Z a A) |
| "Data" | `createdAt` | `asc` (mais antigos primeiro) | `desc` (mais recentes primeiro) |

As listas de propriedades (`listProperties`), setores (`listSectors`) e cargos (`listJobTitles`) abrem em "Nome" com a seta para cima, ou seja, de A a Z. A ordem escolhida vale enquanto o colaborador está na lista: ao sair e voltar, a lista abre de novo na ordem padrão. A ordem escolhida não é guardada no aparelho.

> **Decisão:** por Eduardo Kipper e Bianca Volpato em 2026-10-29, pela [TASK-DOC-056](../../09-tasks/documentacao/task-doc-056-padroes-transversais-das-telas-revisadas.md): todas as listas oferecem o controle "Ordenar", inclusive as de cargos, de usuários e de vínculos, que não o têm nos frames. As opções são as que o contrato aceita em `sortBy` e `sortOrder`. A ordem padrão de propriedades, setores e cargos é de A a Z, e a ordem escolhida não é guardada. Por Eduardo Kipper, na mesma data, os critérios do controle são "Nome" e "Data", e a seta define se a ordem é crescente ou decrescente; as listas internas das telas também devem ter "Ordenar".

> **PENDENTE:** a direção da seta ao trocar de critério, por exemplo de "Nome" para "Data", não está definida (UX).

> **PENDENTE:** as listas internas das telas, como a de propriedades no detalhe do setor (6.3) e a de colaboradores da propriedade (`listPropertyLinkedUsers`), não têm `sortBy` nem `sortOrder` no contrato. A ordenação nelas foi decidida acima, e oferecer "Ordenar" exige mudança no [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml) (Tech Lead).

> **PENDENTE:** as listas do menu Vínculos (VINC 04.1, 05.1, 15 e 16) seguem as mesmas decisões, mas a [Especificação de UX/UI — Vínculos](especificacao-de-ux-ui-vinculos.md) ainda não as registra.

### 4.5 Cadastros em etapas: tempo estimado e rascunho

Valem para os cadastros de propriedade, setor e cargo, e não para as edições. Os mesmos padrões valem para o envio de arquivo e para o convite de colaborador, nas especificações de Arquivos e de Usuários.

**Tempo estimado.** Acima do indicador de etapas, o texto "Etapa <X> de <Y> · cerca de <N> min" informa a etapa atual e uma estimativa fixa do tempo para preencher o cadastro inteiro. O tempo não é calculado e é o mesmo em todas as etapas:

| Cadastro | Texto |
| --- | --- |
| Propriedade | "Etapa <X> de 4 · cerca de 2 min" |
| Setor | "Etapa <X> de 2 · cerca de 2 min" |
| Cargo | "Etapa <X> de 2 · cerca de 1 min" |

O tempo de cada cadastro é o da primeira etapa nos frames da REVIEW TELAS ([PROP 02.1](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-7689), [SET 02.1](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-11476) e [CARG 02.1](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-13826)). Os textos "cerca de 1 min" e "menos de 1 min" das demais etapas do SET 02 deixam de ser usados.

> **Decisão:** por Eduardo Kipper e Bianca Volpato em 2026-10-29, pela [TASK-DOC-056](../../09-tasks/documentacao/task-doc-056-padroes-transversais-das-telas-revisadas.md): a estimativa de tempo fica, é fixa e não é calculada. Ela se refere ao preenchimento do formulário inteiro, e não à etapa, e o número não muda entre as etapas. Por Eduardo Kipper, na mesma data, os tempos de cada cadastro são os da tabela acima.

**Rascunho.** O cadastro guarda o que foi preenchido, para que o colaborador não o perca ao ficar sem conexão ou ao sair do cadastro por engano.

1. O rascunho é guardado no aparelho, e não no servidor. Os contratos não mudam.
2. O aplicativo salva o rascunho a cada campo: quando o colaborador sai de um campo preenchido, o conteúdo dele é guardado no aparelho, e o selo "Rascunho salvo" aparece. Por exemplo, ao preencher o CNPJ e passar para o campo seguinte, o CNPJ já fica guardado. Com o formulário vazio, o selo não aparece.
3. Há um rascunho por tipo de cadastro: um de propriedade, um de setor e um de cargo.
4. No cadastro de propriedade, a foto escolhida também é guardada, como cópia no aparelho.
5. "Cancelar" sai do cadastro e mantém o rascunho (4.2).
6. O rascunho vale por 7 dias. Depois disso, ele é apagado do aparelho, com a cópia da foto.
7. Ao abrir de novo um cadastro que tem rascunho, o formulário abre vazio e mostra o aviso "Continuar de onde parou?". O formulário só é preenchido com o rascunho se o colaborador aceitar o aviso. Se ele começar a preencher o formulário vazio, o rascunho anterior é descartado. Não há botão para limpar o formulário.

> **Decisão:** por Eduardo Kipper e Bianca Volpato em 2026-10-29, pela [TASK-DOC-056](../../09-tasks/documentacao/task-doc-056-padroes-transversais-das-telas-revisadas.md): o rascunho fica e é guardado no aparelho, por 7 dias, com um rascunho por tipo de cadastro. O aviso "Continuar de onde parou?" retoma o rascunho, "Cancelar" o mantém, e o arquivo ou a foto já escolhidos também são guardados. Por Eduardo Kipper, na mesma data, o rascunho é salvo a cada campo, quando o colaborador sai de um campo preenchido, momento em que o selo "Rascunho salvo" aparece; ao sair e voltar ao cadastro, aparece o aviso "Continuar de onde parou?". A avaliação de proteção de dados cabe ao Jurídico. Como o rascunho fica no aparelho, não há ADR nem mudança de contrato.

> **PENDENTE:** avaliação do Jurídico sobre guardar no aparelho, por até 7 dias, os dados pessoais preenchidos nos cadastros, como o contato da propriedade e, no convite, o e-mail e a data de admissão de outra pessoa, e os arquivos e fotos escolhidos (LGPD). A avaliação deve acontecer antes da implementação do rascunho, na TASK-ORG-064.

> **PENDENTE:** ajustar os frames que mostram o selo "Rascunho salvo" com o formulário vazio e durante o envio; definir a partir de quando contam os 7 dias; se o rascunho é apagado ao concluir o cadastro e no logout; e os textos e as ações do aviso "Continuar de onde parou?", que não tem frame (UX).

### 4.6 Histórico

Aplica-se à propriedade, ao setor e ao cargo, conforme a [FEAT-ORG-006 — Histórico de propriedades, setores e cargos](../../03-modulos/estrutura-organizacional/features/feat-org-006-historico-da-estrutura-organizacional.md). Consulta o histórico quem tem `structures.history.read`; no MVP, só o Administrador (decisão de Eduardo Kipper de 2026-11-06, registrada na decisão DOC-064 do Suricato).

**Histórico recente:** o detalhe do registro mostra as 5 alterações mais recentes, da mais recente para a mais antiga, e dá acesso ao histórico completo.

**Histórico completo:** lista as alterações do registro, da mais recente para a mais antiga, cada uma com data e hora, quem fez, ação, campos alterados com o valor anterior e o novo, e motivo, quando houver. Os filtros são período e tipo de ação: Cadastro, Edição, Inativação, Reativação, Troca de responsáveis e Vínculos.

| Situação | Comportamento |
| --- | --- |
| Carregando, vazio, nenhum resultado e erro de carregamento | Seguem 4.1 |
| Sem `structures.history.read` | O detalhe não mostra o bloco "Histórico recente", e nenhum aviso aparece no lugar dele. O aviso de falta de permissão, conforme a seção 8, fica só para o histórico completo. Sugestão de Bianca Volpato na revisão do SURA-Team/docs-sura#242, aceita por Henrique Gravi em 2026-11-10 |

> O histórico completo vem de `listPropertyHistory`, `listSectorHistory` e `listJobTitleHistory`, conforme o contrato de Estrutura Organizacional. O "Histórico recente" da propriedade vem de `history` em `getProperty`. `Sector` e `JobTitle` não têm esse campo, então o "Histórico recente" do setor e o do cargo vêm da primeira página de `listSectorHistory` e de `listJobTitleHistory`, com `pageSize=5`. Sem `structures.history.read`, o aplicativo não chama essas operações.

> **Decisão:** por Bianca Volpato em 2026-11-11, na revisão do SURA-Team/docs-sura#242, os campos alterados aparecem com o rótulo e os valores de situação e de tipo do cadastro e da edição (5.2, 5.4, 6.2, 6.4 e 7.4), e os campos que são referências, como o responsável e os setores, aparecem com o nome da referência no momento da alteração. Cada item traz em `changes` o nome técnico do campo (`field`, por exemplo `name`) e os valores no tipo do campo: as situações e os tipos vêm como código (por exemplo, `active`), e as referências, como identificadores.

> **Decisão:** por Eduardo Kipper em 2026-12-02, o item guarda o nome de quem fez a alteração e o das referências, como eram no momento dela, e a leitura não consulta o Serviço de Usuários. A decisão está no [ADR-058 — Histórico da Estrutura Organizacional só de inserção, com os nomes gravados no item](../../02-arquitetura/adrs/ADR-058-historico-da-estrutura-so-de-insercao.md).

> **Frames:** os do histórico estão na página [SPEC 012 — HISTÓRICO DA ESTRUTURA](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3136-4590): "Histórico recente" na propriedade, no setor e no cargo (HIST 12.01 a 12.07), histórico completo, filtros e estados (HIST 12.08 a 12.21) e histórico do setor na propriedade, com a exportação (HIST 12.26 e PROP 09.30 a 09.41). A lista, com o link de cada um, está na [SPEC-012 — Histórico de propriedades, setores e cargos](../../../specs/012-historico-da-estrutura/spec.md).

## 5. Propriedades

### 5.1 Lista de propriedades

**Frames:** [PROP 01 · Lista](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2013-16347), [PROP 01.1 · Lista — Filtros abertos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2013-16480), [PROP 01.2 · Lista — Sem resultados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2108-868), [PROP 01.3 · Lista — Vazio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2108-1024), [PROP 01.4 · Lista — Erro de carregamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2108-1179), [PROP 01.5 · Lista — Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2235-1136), [PROP 01.6 · Lista — Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2235-1309), [PROP 01.7 · Lista — Filtro de situação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2235-1465), [PROP 01.8 · Lista — Filtrada](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2260-1859) e [PROP 01.9 · Filtros — Opções do filtro](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2260-2016).

**Fluxo:**

1. O colaborador abre "Propriedades" ("Gerencie todas as propriedades cadastradas.").
2. A lista mostra cards com nome, CNPJ, situação e quantidade de colaboradores, em ordem alfabética ("Nome" com a seta para cima), que o colaborador pode trocar em "Ordenar" (4.4).
3. O colaborador busca em "Buscar propriedade" por nome ou CNPJ, sem diferenciar maiúsculas, acentos e máscara do CNPJ.
4. Em "Filtros", o painel "Filtrar propriedades" oferece "Tipo de propriedade" ("Todos os tipos"), "Região" ("Todas as regiões") e "Situação" ("Todas", o padrão, "Ativas" e "Inativas", conforme 4.1), com "Limpar" e o botão "Ver <N> propriedades", que aplica os filtros (4.4).
5. O colaborador abre o detalhe da propriedade ou, com permissão de edição, a edição pelo ícone de lápis.
6. "Adicionar propriedade" abre o cadastro e só aparece para quem tem a permissão de cadastro.

**Conteúdo do card:**

| Elemento | Origem | Observação |
| --- | --- | --- |
| Nome e "CNPJ: <CNPJ com máscara>" | `name` e `document` | O contrato guarda o CNPJ só com dígitos; a máscara é da interface |
| Responsável principal | O item de `managers` com `primary` verdadeiro | Entre o nome e o CNPJ, só o principal ([PROP 13.10 · Lista — Principal no card](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-5672); 5.2.3). Omitido na propriedade inativa, que não tem responsáveis (`RN-ORG-40`), e quando o nome do principal não vem do Serviço de Usuários |
| Situação | `status` | Texto e indicação visual que não dependem só de cor (4.1) |
| Colaboradores | `collaboratorsCount` | "<n> colaboradores" ou "Nenhum colaborador"; omitido se o Serviço de Usuários estiver indisponível, com o texto da seção 4.2 das Mensagens |

**Permissão:** `structures.properties.read` para a lista; `structures.properties.create` para "Adicionar propriedade".

> **Decisão:** por Bianca Volpato em 2026-10-08, em todas as listas de propriedades, setores e cargos, tocar no card abre o detalhe. Na propriedade, o ícone de lápis continua como ação de edição.

> **PENDENTE:** o vocabulário de `region` está pendente no contrato, e as opções de Região não estão desenhadas. O filtro de Tipo oferece "Todos os tipos", "Hotel" e "Sede".

### 5.2 Cadastro de propriedade

**Frames:** [PROP 02.1 · Cadastrar — Dados básicos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2013-15670), [PROP 02.2 · Cadastrar — Endereço](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2013-15811), [PROP 02.3 · Cadastrar — Contato](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2013-15951) e [PROP 02.4 · Cadastrar — Foto](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2013-16259). Os estados do cadastro estão em [PROP 02.5 · Erros de validação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2238-1435), [PROP 02.6 · Enviando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2238-1529), [Foto — Pré-visualização](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2239-1585) e [Foto — Erro de envio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2239-1686). Os nomes "PROP 02.5" e "PROP 02.6" se repetem em dois frames cada; os links distinguem. Também há [PROP 02.7 · CNPJ duplicado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2253-5110) e [PROP 02.8 · Concluído](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2253-5213).

**Fluxo:** "Cadastrar nova propriedade", em quatro etapas, com indicador "Dados", "Endereço", "Contato" e "Foto". As etapas concluídas aparecem marcadas. "Próximo" avança; na última etapa, "Concluir" envia o cadastro.

| Etapa | Campos (rótulo no frame) | Validações e regras |
| --- | --- | --- |
| 1. Dados básicos | Nome da propriedade; Tipo de propriedade; CNPJ | Todos obrigatórios (`RN-ORG-198`). Tipo: Hotel ou Sede (`hotel`, `headquarters`), **definido no cadastro e imutável depois** (ADR-017). CNPJ único entre as propriedades; duplicidade recusada com `PROPERTY_ALREADY_EXISTS`. O CNPJ sugere o nome, conforme 5.2.2. A propriedade entra como Ativa, sem campo de situação (`RN-ORG-199`) |
| 2. Endereço | CEP; Estado; Cidade; Logradouro; Número; Complemento; Bairro | CEP, Estado, Cidade e Logradouro obrigatórios (`RN-ORG-198`); Complemento opcional; Número e Bairro: ver pendência em 5.2.1. Estado com sigla de 2 letras (`stateCode`); a região é derivada do estado pelo servidor. O CEP preenche Estado, Cidade, Logradouro e Bairro, e o aplicativo compõe `addressLine`, conforme 5.2.1 |
| 3. Contato e observações | Responsáveis; Telefone de contato; E-mail; Observações | Responsáveis obrigatórios desde o cadastro, de 1 a 5, com um principal (`RN-ORG-31` a `RN-ORG-35` e `RN-ORG-198`), conforme 5.2.3; telefone, e-mail e observações opcionais. E-mail em formato válido |
| 4. Foto (opcional) | Área "Adicione uma foto" / "Toque para selecionar ou tirar uma foto"; "Selecionar foto"; Descrição da foto ("Até 500 caracteres; o texto será usado como descrição acessível.") | A foto é enviada ao Serviço de Arquivos **antes** de salvar, e o cadastro leva o `photoFileId` (ADR-015). Formatos e tamanho: ver pendência |

**Resultados:**

| Situação | Comportamento |
| --- | --- |
| Sucesso | A propriedade é criada e aparece na lista e no detalhe. O pop-up "Propriedade cadastrada" / "<nome> foi cadastrada e já aparece na lista de propriedades." oferece "Ver propriedade"; texto na seção 3.3 das Mensagens |
| CNPJ já cadastrado | O cadastro é recusado e o colaborador volta ao campo CNPJ, que fica em destaque com "Este CNPJ já está cadastrado em outra propriedade." e o aviso "Corrija o campo destacado para continuar." |
| Campo inválido | `VALIDATION_ERROR` com o campo recusado; mensagem no campo; texto na seção 3.4 das Mensagens |
| Falha no envio da foto | O cadastro não é enviado com uma foto que não chegou ao Serviço de Arquivos. O frame mostra "Não foi possível enviar" / "O arquivo tem mais de 10 MB." e o botão "Escolher outra foto" |

> Os campos obrigatórios, a situação na criação e o código interno foram decididos por Eduardo Kipper em 2026-10-09 e 2026-10-13 (`RN-ORG-02`, `RN-ORG-198` e `RN-ORG-199`), conforme a [TASK-DOC-042](../../09-tasks/documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md). O código interno é gerado pelo sistema e não aparece no cadastro.

> **Decisão:** pela decisão DOC-059 do Tech Lead, de 2026-10-29 (q1 a q3), confirmada em reunião em 2026-11-13, e DEC-013, de 2026-11-16 ([ADR-037 — Propriedade só Ativa e Inativa](../../02-arquitetura/adrs/ADR-037-propriedade-so-ativa-e-inativa.md)), a propriedade é cadastrada sempre Ativa, e o cadastro não tem o campo "Status". Vale o aviso de [PROP 02.1 · Cadastrar — Dados básicos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-7689), sem o "Você pode mudar depois", porque a situação só muda por inativar e reativar; o frame [PROP 02.10 · Cadastrar — Status — Opções](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-10951) deixa de ser usado. A decisão substitui a de 2026-10-29, registrada pela TASK-DOC-059, que mantinha a escolha entre "Ativa" e "Em implantação".

> **PENDENTE:** os frames não marcam os campos obrigatórios e os opcionais (seção 11).

> A orientação dos frames cita "JPG ou PNG de até 10 MB", os formatos mais comuns. O ADR-015 continua definindo os formatos aceitos (JPEG, PNG, WebP e HEIC).

> O responsável único (`managerId`) deu lugar à lista de responsáveis, com um principal (`managers`), pela decisão do Tech Lead de 2026-10-28, registrada na [TASK-DOC-083 — Definir os responsáveis de propriedade e de setor](../../09-tasks/documentacao/task-doc-083-definir-os-responsaveis-de-propriedade-e-de-setor.md), pela [SPEC-013 — Responsáveis de propriedade e de setor](../../../specs/013-responsaveis-de-propriedade-e-setor/spec.md) e pelo [ADR-040 — Responsáveis da propriedade: lista, migração e efeitos da transferência](../../02-arquitetura/adrs/ADR-040-responsaveis-da-propriedade-lista-e-transferencia.md). O campo e os frames estão em 5.2.3.

> O frame de pré-visualização da foto mostra o nome e o tamanho do arquivo, "Trocar foto" e "Remover foto".

#### 5.2.2 Sugestão de nome pelo CNPJ

Por decisão de Eduardo Kipper de 2026-11-06 (decisão DOC-061 do Suricato), na [TASK-DOC-061 — Definir o nome sugerido pelo CNPJ](../../09-tasks/documentacao/task-doc-061-nome-sugerido-pelo-cnpj.md), o cadastro mantém o "Informe o CNPJ e preenchemos o nome" do frame PROP 02.1. Por decisão dele de 2026-11-11, na revisão do docs-sura#244, a consulta sugere só o nome: o endereço vem do CEP (5.2.1), porque os campos que o CEP preenche ficam bloqueados. A consulta é feita pelo Serviço de Estrutura Organizacional na BrasilAPI, conforme o [ADR-033 — Consulta de empresa por CNPJ com a BrasilAPI](../../02-arquitetura/adrs/ADR-033-consulta-de-empresa-por-cnpj-com-brasilapi.md).

- Quando o CNPJ tem 14 dígitos, o aplicativo consulta `lookupCompanyByDocument` sem bloquear o formulário: o colaborador pode continuar preenchendo enquanto a consulta acontece.
- Com a empresa encontrada, o aplicativo preenche o Nome da propriedade com o nome sugerido (o nome fantasia ou, sem ele, a razão social) somente se o campo estiver vazio. O que o colaborador já digitou nunca é substituído, mesmo que a resposta chegue depois. O nome continua editável.
- A consulta por CNPJ não preenche nenhum campo da etapa Endereço.
- Com `COMPANY_NOT_FOUND`, inclusive quando a BrasilAPI não responde, nada é preenchido, e o colaborador preenche o nome manualmente, sem mensagem de erro bloqueante.
- CNPJ em formato inválido segue a validação do campo (seção 3.4 das Mensagens), sem consulta.
- A consulta só acontece no cadastro, e não na edição, e exige `structures.properties.create` (decisão de Eduardo Kipper de 2026-11-11).

> **PENDENTE:** os textos da consulta por CNPJ (consultando e não encontrado) não constam do [Conteúdo e Mensagens — Estrutura Organizacional](../conteudo-e-mensagens/mensagens-de-estrutura-organizacional.md) nem de frame.

#### 5.2.1 Preenchimento do endereço pelo CEP

> **Decisão:** por Bianca Volpato em 2026-10-23, o cadastro e a edição de propriedade consultam o endereço pelo CEP, no modelo da etapa Endereço do autocadastro, descrita na [Especificação de UX/UI — Usuários](especificacao-de-ux-ui-usuarios.md). A decisão responde à pendência da [TASK-UX-018](../../09-tasks/ux-ui/task-ux-018-especificar-reativacao-e-preenchimento-por-cep-em-estrutura.md) e à issue [SURA-Team/docs-sura#191](https://github.com/SURA-Team/docs-sura/issues/191).

> **Decisão:** pela decisão [DOC-058](https://suricatotask.lovable.app/decisoes) do Suricato, do Tech Lead, de 2026-11-06, confirmada em reunião em 2026-11-13 e registrada na [TASK-DOC-058 — Definir o endereço da propriedade e a busca por CEP](../../09-tasks/documentacao/task-doc-058-endereco-da-propriedade-e-busca-por-cep.md): o endereço da propriedade é dividido em partes, preenchidas pelo CEP ou manualmente (q1), e é o Serviço de Estrutura Organizacional quem consulta o ViaCEP (q2), conforme a revisão de 2026-11-17 do [ADR-027](../../02-arquitetura/adrs/ADR-027-consulta-de-endereco-por-cep-com-viacep.md). Os frames PROP 02.2 e PROP 04.2 da revisão de telas de 2026-10-28, que voltaram ao campo único "Endereço completo", divergem desta decisão e devem ser redesenhados com os campos separados; a [TASK-ORG-025](../../09-tasks/frontend/task-org-025-preencher-endereco-da-propriedade-pelo-cep.md), que já usa os campos separados, continua valendo.

**Frames:** ainda não desenhados para a propriedade (seção 11). Os frames equivalentes do autocadastro são [USR 03.12 · Cadastrar — Endereço — Consulta do CEP em andamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2329-2470), [USR 03.2 · Cadastrar — Endereço — CEP encontrado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2153-1262), [USR 03.3 · Cadastrar — Endereço — CEP não encontrado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2298-2555) e [USR 03.4 · Cadastrar — Endereço — CEP inválido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2298-2696).

**Fluxo:**

1. Na etapa Endereço do cadastro (PROP 02.2) e na seção Endereço da edição (PROP 04.2), o colaborador informa o CEP, com a máscara "00000-000" da interface.
2. Com o CEP em formato válido (8 dígitos), o aplicativo consulta o endereço pelo Serviço de Estrutura Organizacional (`lookupPropertyAddressByPostalCode`), nunca direto no ViaCEP (ADR-027 e DOC-058, q2). CEP em formato inválido é indicado sem consulta.
3. O resultado preenche os campos conforme a tabela de correspondência abaixo.
4. O colaborador confere o endereço, completa o que faltar e segue para a próxima etapa ou salva a seção.

**Correspondência dos campos:**

| Retorno da consulta | Campo da tela | Campo do contrato de Estrutura |
| --- | --- | --- |
| `postalCode` | CEP | `zipCode`, só com dígitos |
| `stateCode` em `lookupPropertyAddressByPostalCode`; `state` em `lookupAddressByPostalCode`, enquanto o aplicativo usar a consulta de Usuários (sigla da UF) | Estado | `stateCode` |
| `city` | Cidade | `city` |
| `street` | Logradouro | parte de `addressLine` |
| — | Número | parte de `addressLine` |
| — | Complemento (opcional) | parte de `addressLine` |
| `district` | Bairro | parte de `addressLine` |

**Composição do endereço:** a tela tem os campos separados Logradouro, Número, Complemento e Bairro, no lugar de "Endereço completo", e o aplicativo monta `addressLine` no formato `<logradouro>, <número>, <complemento> — <bairro>`, omitindo cada parte vazia com o separador dela, como no exemplo do contrato: "Avenida Central, 120 — Centro". O formato está na descrição de `addressLine` no contrato, e `Property` não muda, por decisão do executor da TASK-DOC-058 de 2026-11-17.

> **Decisão:** por Bianca Volpato em 2026-10-23, a etapa Endereço da propriedade troca "Endereço completo" pelos campos separados Logradouro, Número, Complemento (opcional) e Bairro, como no autocadastro, e o aplicativo compõe `addressLine` no formato acima. A decisão responde à pendência da TASK-UX-018 e à issue [SURA-Team/docs-sura#191](https://github.com/SURA-Team/docs-sura/issues/191).

**Estados:**

| Estado | Comportamento |
| --- | --- |
| Consultando o CEP | O campo CEP mostra "Buscando o endereço…"; Estado, Cidade, Logradouro, Número, Complemento e Bairro ficam esmaecidos, e "Próximo" ou "Salvar alterações" fica desabilitado até o resultado |
| CEP encontrado | O campo CEP mostra "Endereço encontrado". Estado, Cidade, Logradouro e Bairro aparecem preenchidos, com aparência de campo bloqueado; para corrigi-los, o colaborador corrige o CEP. Número e Complemento, que a consulta não devolve (ADR-027), ficam editáveis |
| CEP não encontrado, ou ViaCEP indisponível ou sem resposta | A consulta devolve `ADDRESS_NOT_FOUND` (HTTP 404) nos dois casos. O campo CEP fica em destaque de aviso, com o texto da seção 4.1 das Mensagens; Estado, Cidade, Logradouro, Número, Complemento e Bairro ficam vazios e editáveis, e o colaborador os preenche manualmente, sem bloqueio |
| CEP em formato inválido | O campo CEP fica em destaque de erro, com "Informe um CEP válido." (seção 3.4 das Mensagens); não há consulta, e "Próximo" ou "Salvar alterações" fica desabilitado |

**Regras:**

- A consulta é uma ajuda ao preenchimento, e não uma validação obrigatória: o endereço gravado é o que o colaborador confirmar no formulário (ADR-027).
- Na edição, abrir a seção Endereço não dispara a consulta nem substitui os valores atuais; a consulta só acontece quando o colaborador altera o CEP.
- A região continua derivada do estado pelo servidor, e não pela consulta.
- `lookupPropertyAddressByPostalCode` exige `structures.properties.create` ou `structures.properties.update`, por decisão do executor da TASK-DOC-058 de 2026-11-17. A consulta no backend é implementada na [TASK-ORG-051](../../09-tasks/backend/task-org-051-endereco-estruturado-e-busca-de-cep-da-propriedade.md). Até lá, o aplicativo usa `lookupAddressByPostalCode`, do Serviço de Usuários, que exige apenas autenticação.

> **Decisão:** do executor da TASK-DOC-058, de 2026-11-17, registrada na `RN-ORG-198`: Número e Bairro são opcionais na propriedade, como o número no autocadastro. Logradouro continua obrigatório.

> **PENDENTE:** o contrato devolve o endereço gravado como um só texto (`addressLine`). Definir como a seção Endereço da edição preenche os campos separados de uma propriedade já cadastrada, inclusive as gravadas antes desta decisão, cujo texto pode não seguir o formato acima. Separar o texto por "," e "—" é frágil (logradouro com vírgula, "s/n", complemento). Decide a UX/UI, na aba Decisões do Suricato, com a recomendação do executor da TASK-DOC-058.

> **PENDENTE:** a mensagem de CEP inválido da propriedade ("Informe um CEP válido.", seção 3.4 das Mensagens) difere da do autocadastro ("CEP inválido. Confira os números digitados.", Especificação de UX/UI — Usuários). Definir se os textos devem ser iguais.

#### 5.2.3 Responsáveis da propriedade

O comportamento dos responsáveis, com os cenários de aceite e as divergências já resolvidas entre os frames e as regras, está na [SPEC-013 — Responsáveis de propriedade e de setor](../../../specs/013-responsaveis-de-propriedade-e-setor/spec.md), seção "Telas e frames do Figma". Os frames ficam na página [SPEC 013 — Responsáveis de propriedade e setor](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-4590) do Figma e substituem, nas telas de propriedade, os de responsável único da página REVIEW TELAS.

**Frames do cadastro:** [PROP 13.01 · Contato (inicial)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-4593), [PROP 13.02 · Escolher responsáveis](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-4728), [PROP 13.03 · Contato (preenchido)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-4844), [PROP 13.04 · Sem responsável](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-4991), [PROP 13.05 · Principal obrigatório](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-5109) e [PROP 13.06 · Pessoas indisponíveis](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-5251).

**Lista de responsáveis.** É a mesma no cadastro, na edição (5.4) e na reativação (5.8):

- cada pessoa aparece com o `Avatar`, o nome e, abaixo do nome, o cargo e a propriedade do vínculo oficial vigente dela, separados por " · " (`jobTitleName` e `linkPropertyName`). A propriedade do vínculo pode ser outra que não a do cadastro. Sem vínculo, ou com o Serviço de Usuários indisponível, aparece só o nome;
- o principal tem o selo "Principal" (`Badge & Chip`); os demais, a ação "Tornar principal" (`Text Button`). O "x" retira a pessoa, e o contador de responsáveis fica acima da lista;
- "Adicionar responsável" abre a folha inferior com busca por nome e seleção múltipla. As pessoas vêm de `listPropertyManagers`, que oferece só os candidatos: usuários ativos com `structures.properties.manage` (`listPropertyManagerCandidates`, do Serviço de Usuários). Uma mesma pessoa não entra duas vezes;
- a lista tem de 1 a 5 pessoas e exatamente um principal (`RN-ORG-31` a `RN-ORG-34`). O limite de 5 é o do setor (`RN-ORG-42`), estendido à propriedade pelo FR-011 da SPEC-013. Com uma pessoa, ela é a principal (`RN-ORG-35`); quem é acrescentado depois entra como adicional (`RN-ORG-36`). Com 5 pessoas, "Adicionar responsável" fica desabilitado.

**Estados no cadastro (etapa Contato):**

| Estado | Frame | Comportamento |
| --- | --- | --- |
| Inicial | PROP 13.01 | A lista está vazia, com "Adicionar responsável" |
| Escolha dos responsáveis | PROP 13.02 | A folha inferior, com a busca por nome e a seleção de uma ou mais pessoas |
| Preenchido | PROP 13.03 | A lista com as pessoas escolhidas e o principal em destaque |
| Sem responsável | PROP 13.04 | O cadastro não segue sem responsável; o campo fica em destaque (`RN-ORG-31`) |
| Sem principal | PROP 13.05 | Com duas ou mais pessoas e nenhum principal, ou com mais de um, o cadastro é recusado com `VALIDATION_ERROR` no campo dos responsáveis, e nada é gravado (SPEC-013, história 1, cenário 3) |
| Pessoas indisponíveis | PROP 13.06 | Com o Serviço de Usuários indisponível, a busca não traz pessoas, e o cadastro enviado nessas condições é recusado com `SERVICE_UNAVAILABLE`, sem gravar nada (história 1, cenário 5) |

Quem não é candidato, ou aparece repetido, é recusado com `VALIDATION_ERROR`, sem expor o valor (história 1, cenário 4). Enviando, sucesso e sem permissão seguem o cadastro (5.2).

**Contrato:** `managers` em `PropertyInput`, `PropertyUpdateInput` e `PropertyActivateInput`, com itens `{id, primary}` (`PropertyManagerInput`). Na leitura, `Property.managers` traz `id`, `primary` e, quando o Serviço de Usuários responde, `name`, `jobTitleName` e `linkPropertyName` (`PropertyManager`). `managerId` deixou de ser aceito (ADR-040).

> A escolha do novo principal na inativação e na transferência de usuário (PROP 13.24 a PROP 13.29) é das telas de Usuários. O comportamento está na história de usuário 5 da SPEC-013.

> **PENDENTE:** a UX/UI ainda desenha o aviso de limite de 5 no cadastro e na reativação (só a edição tem o PROP 13.30) e, na folha de busca, a busca em andamento e a busca sem resultado, com os textos provisórios do aplicativo. A lista completa está no aviso "Telas a desenhar" da SPEC-013.

### 5.3 Detalhe da propriedade

**Frame:** [PROP 03 · Detalhes](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2013-15477). Os responsáveis seguem [PROP 13.07 · Detalhe — Responsáveis com principal](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-5425), [PROP 13.08 · Detalhe — Responsáveis carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-5511) e [PROP 13.09 · Detalhe — Nome indisponível](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-5585) (5.2.3).

**Conteúdo** ("Detalhes da propriedade" / "Consulte as informações cadastrais e organizacionais desta propriedade."), conforme `RN-ORG-163`:

| Bloco | Conteúdo | Comportamento |
| --- | --- | --- |
| Resumo | Foto, nome, situação, "Tipo • Cidade, Estado", CNPJ | Sem foto, o resumo aparece sem a foto e sem erro. Com o Serviço de Arquivos indisponível, o resumo aparece sem a foto, com o texto da seção 4.2 das Mensagens. A foto vem de `photoUrl`, que é temporária e não deve ser guardada além da validade (TASK-ORG-006) |
| Informações cadastrais | CNPJ, Tipo de propriedade, Endereço completo, Cidade e estado, Responsáveis, Telefone de contato, E-mail | "Responsáveis" mostra todos, com o principal em destaque, na lista de 5.2.3 (PROP 13.07). Enquanto os nomes carregam, segue o PROP 13.08. Sem o nome de um responsável, quando o Serviço de Usuários não responde, a linha aparece sem o nome, com um aviso, sem impedir a tela (PROP 13.09). A propriedade inativa não tem responsáveis (`RN-ORG-40`) |
| Setores vinculados | "<n> setores associados a esta propriedade" e os nomes dos setores | Somente leitura: são os setores do tipo da propriedade (ADR-017). Ver 5.6 |
| Resumo organizacional | Colaboradores, Cargos, Setores, Situação | Colaboradores omitido se o Serviço de Usuários estiver indisponível |
| Histórico recente | As 5 alterações mais recentes (4.6) | Só para quem tem `structures.history.read` |

**Ações:** "Editar" (`structures.properties.update`) e "Inativar" (ver 5.5). Nenhuma ação de excluir.

**Estados:** carregando e erro de carregamento seguem 4.1; propriedade inexistente (`PROPERTY_NOT_FOUND`) mostra o texto da seção 3.2 das Mensagens e volta à lista.

> **PENDENTE:** o frame não mostra "Observações", que existe no cadastro e na edição. O responsável único do PROP 03 foi substituído pelos frames PROP 13.07 a PROP 13.09 (5.2.3).

> **Decisão:** por Bianca Volpato em 2026-10-08, ao tocar no chip "+<n> setores", a tela mostra os demais setores vinculados, da mesma forma que os setores já exibidos. **PENDENTE:** definir se tocar em um setor abre o detalhe do setor na propriedade (5.7).

### 5.4 Edição de propriedade

**Frames:** [PROP 04.1 · Editar — Dados gerais](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2013-15606), [PROP 04.2 · Editar — Endereço](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2013-15749), [PROP 04.3 · Editar — Contato](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2013-15889) e [PROP 04.4 · Editar — Foto](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2013-16182). Os estados estão em [PROP 04.5 · Alterações salvas](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2238-1619), [PROP 04.6 · Conflito de edição](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2238-1689), [PROP 04.7 · Foto — Confirmar remoção](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2239-1777) e [PROP 04.8 · Descartar alterações](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2253-5232).

**Fluxo:**

1. "Editar propriedade" abre com o resumo da propriedade e o seletor "Seção da edição" (Dados gerais, Endereço, Contato e Foto).
2. Os campos vêm preenchidos com os valores atuais e seguem as validações do cadastro (5.2).
3. "Salvar alterações" envia com `If-Match`; "Cancelar" descarta.
4. Na seção Foto, "Substituir foto" envia a nova foto antes de salvar, e "Remover foto" retira a foto atual.

**Regras específicas:**

- **O tipo de propriedade não é editável.** O ADR-017 torna o tipo imutável, e o servidor recusa `type` na edição com HTTP 400. O campo aparece só para leitura; corrigir um tipo errado exige inativar e cadastrar outra propriedade.
- A edição não altera colaboradores nem setores.
- **A situação não é editável.** Ela aparece só para leitura na seção Dados gerais e muda só por inativar (5.5) e reativar (`RN-ORG-08`).
- A inativação também tem ação própria (5.5).
- O conflito de edição segue 4.3.

**Responsáveis na edição** (seção Contato; SPEC-013, história de usuário 2): [PROP 13.11 · Responsáveis](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-5786), [PROP 13.12 · Principal removido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-5903), [PROP 13.13 · Único responsável](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-6021), [PROP 13.14 · Trocar o principal](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-6141), [PROP 13.15 · Salvando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-6146), [PROP 13.16 · Alterações salvas](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-6265), [PROP 13.17 · Conflito de edição](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-6371) e [PROP 13.30 · Limite de 5 responsáveis](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3258-42033). A lista é a de 5.2.3, já preenchida com os responsáveis atuais.

| Situação | Comportamento |
| --- | --- |
| Responsável acrescentado | Quem entra é adicional, e o principal não muda (`RN-ORG-36`; PROP 13.11) |
| Troca do principal | Tocar em "Tornar principal" pede confirmação (PROP 13.14). A confirmação não salva nada: a troca é gravada no salvamento da edição, com as demais mudanças, e o principal anterior pode continuar como adicional (`RN-ORG-37`) |
| Principal retirado | Se sobram outros responsáveis, a edição não é salva até a escolha do novo principal; o servidor não promove ninguém (`RN-ORG-38`; PROP 13.12) |
| Último responsável retirado | A propriedade ativa não fica sem responsável: a edição é recusada, e a tela orienta acrescentar outra pessoa antes (`RN-ORG-31` e `RN-ORG-39`; PROP 13.13) |
| Limite de 5 | Com 5 responsáveis, "Adicionar responsável" fica desabilitado; a lista com mais de 5 é recusada com `VALIDATION_ERROR` (FR-011; PROP 13.30) |
| Propriedade inativa | A edição não mostra nem aceita responsáveis: eles são definidos na reativação (5.8, `RN-ORG-40`) |

> **Frame sem requisito:** a barra de ações fixa, o "Salvando…" (PROP 13.15), o rodapé e o conflito do PROP 13.17 diferem da edição de propriedade já entregue e valeriam para todas as seções, não só para os responsáveis. Até a PO e a UX/UI decidirem se viram spec própria, a edição segue o fluxo acima, com o conflito de 4.3 (SPEC-013, seção "Telas e frames do Figma").

| Situação | Comportamento |
| --- | --- |
| Sucesso | A tela de edição mostra o aviso "Alterações salvas" / "O histórico da propriedade foi atualizado."; texto na seção 3.3 das Mensagens |
| CNPJ de outra propriedade | `PROPERTY_ALREADY_EXISTS`; mensagem de duplicidade no campo; texto na seção 4.1 das Mensagens |
| Versão desatualizada | Ver 4.3 |

> **Decisão:** por Bianca Volpato em 2026-10-08, na edição o "Tipo de propriedade" é somente leitura ("O tipo não pode ser alterado depois do cadastro."), conforme o ADR-017. O "Status" selecionável dessa decisão foi substituído pela decisão abaixo.

> **Decisão:** pela decisão DOC-059 do Tech Lead, de 2026-10-29 (q1 a q3), confirmada em reunião em 2026-11-13, e DEC-013, de 2026-11-16 ([ADR-037 — Propriedade só Ativa e Inativa](../../02-arquitetura/adrs/ADR-037-propriedade-so-ativa-e-inativa.md)), a situação não é editável e só muda por inativar e reativar. Vale o frame [PROP 04.5 · Editar — Alterações salvas](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-9295), com o "Status" bloqueado e o texto "A situação muda apenas por Inativar ou Reativar."; o valor "Ativo" de [PROP 04.1 · Editar — Dados gerais](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-7623) passa a "Ativa" (seção 11). A decisão substitui a de 2026-10-29, registrada pela TASK-DOC-059, que deixava o "Status" editável entre "Ativa" e "Em implantação".

> A suspensão temporária foi retirada por decisão de Eduardo Kipper de 2026-10-09 (`RN-ORG-03` e `RN-ORG-08`). A reativação da propriedade (`RN-ORG-10`) não é feita pela edição, que não entra nem sai de `inactive` (`RN-ORG-199`): ela é a operação `activateProperty` do [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), registrada pela [TASK-DOC-047 — Registrar no contrato a reativação de setor e de propriedade](../../09-tasks/documentacao/task-doc-047-registrar-reativacao-de-setor-e-propriedade-no-contrato.md). O comportamento da tela é especificado na [TASK-UX-018](../../09-tasks/ux-ui/task-ux-018-especificar-reativacao-e-preenchimento-por-cep-em-estrutura.md).

> A remoção da foto pede confirmação: "Remover foto?" / "A foto deixará de aparecer nos detalhes da propriedade. Você poderá enviar outra depois.", com "Remover foto" e "Cancelar". O texto está na seção 4.3 das Mensagens.

> Sem foto atual, a seção Foto mostra "Esta propriedade ainda não tem foto." e "Nenhuma foto adicionada", com o botão "Adicionar foto", conforme a seção 4.2 das Mensagens; "Salvar alterações" aparece esmaecido ([PROP 04.9](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2262-2025)).

### 5.5 Inativação de propriedade

**Frames:** botão "Inativar" em [PROP 03 · Detalhes](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2013-15477), [PROP 03.1 · Inativar — Confirmação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2239-1793) e [PROP 03.2 · Inativar — Bloqueio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2239-1809).

**Fluxo:**

1. O colaborador escolhe "Inativar" no detalhe.
2. O aplicativo pede confirmação, informando que a propriedade deixará de aparecer para seleção em novos vínculos e continuará consultável (`RN-ORG-24` a `RN-ORG-26`). O texto está na seção 4.4 das Mensagens.
3. Confirmada, a inativação é enviada com `If-Match`.

| Resultado | Comportamento |
| --- | --- |
| Inativada | A situação passa a inativa no detalhe; a propriedade continua na lista padrão ("Todas"), com a situação inativa, e aparece com o filtro "Inativas" |
| Usuários com vínculo ativo ou convites pendentes | `PROPERTY_HAS_LINKED_USERS`; a inativação é bloqueada, e a mensagem informa a soma de `details.linkedUsersCount` e `details.pendingInvitationsCount`, os usuários a transferir ou inativar e os convites a cancelar antes (`RN-ORG-13` e `RN-ORG-16`); texto na seção 4.4 das Mensagens |
| Já inativa | `PROPERTY_ALREADY_INACTIVE`; a tela recarrega a situação atual |
| Versão desatualizada | Ver 4.3 |

> Textos dos frames. Confirmação: "Inativar propriedade?" / "Esta propriedade deixa de aparecer nas listas e não recebe novos vínculos. O histórico é mantido.", com "Inativar" e "Cancelar". Bloqueio: "Não é possível inativar" / "Esta propriedade ainda tem 12 usuários ativos ou convites pendentes. Inative ou transfira esses vínculos antes de inativá-la.", com "Ver vínculos" e "Entendi".

> **PENDENTE:** falta definir o destino de "Ver vínculos" (o contrato tem `listPropertyLinkedUsers`) e conciliar "deixa de aparecer nas listas" com `RN-ORG-167`, que mantém a propriedade inativa acessível pelo filtro de situação.

> A inativação usa a permissão `structures.properties.update`. Os perfis que a recebem são definidos na homologação, quando os perfis forem criados, por decisão de Eduardo Kipper registrada na [TASK-DOC-042](../../09-tasks/documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md).

> Convites pendentes bloqueiam a inativação (`RN-ORG-16`), com o mesmo `PROPERTY_HAS_LINKED_USERS`, que informa `details.pendingInvitationsCount`. **PENDENTE:** o serviço ainda não conta os convites, porque o contrato de Usuários não tem essa operação; até lá, a soma da mensagem conta só os usuários ([TASK-ORG-008](../../09-tasks/backend/task-org-008-implementar-cadastro-e-manutencao-de-propriedades.md)).

### 5.6 Setores da propriedade e do tipo de propriedade

**Frames:** lista de setores em [PROP 03 · Detalhes](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2013-15477), [PROP 06.1 · Tipo — Aviso de alcance](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2253-5264), [PROP 06.2 · Tipo — Setor em uso](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2253-5280), [PROP 06.3 · Tipo — Nenhum setor selecionado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2262-2108) e [PROP 06.4 · Tipo — Erro ao salvar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2262-2188).

**Tela de alteração:** "Setores do tipo de propriedade" / "Escolha quais setores fazem parte deste tipo.", com o tipo ("Hotel") e "<n> setores disponíveis"; o bloco "Setores" ("Marque os setores que estarão disponíveis para as propriedades deste tipo.") com caixas de seleção, o contador "<n> de <total> selecionados" e o link "Limpar seleção"; "Cancelar" e "Salvar alterações"; e a nota "As alterações serão registradas no histórico do tipo de propriedade."

**Comportamento** (FEAT-ORG-002 e ADR-017):

- Na propriedade, os setores são somente leitura e não há opção de incluir ou retirar setor de uma única propriedade.
- A alteração é feita por tipo de propriedade (Hotel ou Sede): o colaborador marca e desmarca setores ativos e confirma. A lista enviada é sempre a completa.
- Antes de confirmar, o aplicativo avisa que a mudança vale para **todas** as propriedades do tipo, com o texto da seção 4.5 das Mensagens.
- Permissão própria: `structures.propertyTypeSectors.update`.

| Resultado | Comportamento |
| --- | --- |
| Sucesso | Todas as propriedades do tipo passam a ter exatamente os setores marcados |
| Setor inexistente | HTTP 400; nada é alterado; texto na seção 4.5 das Mensagens |
| Setor não permitido ao colaborador | HTTP 403; nada é alterado; texto na seção 4.5 das Mensagens |
| Setor repetido | Considerado uma vez, sem erro |
| Nenhum setor marcado | A alteração não é enviada; a tela mostra "Selecione ao menos um setor para o tipo." e "0 de <total> selecionados" |
| Retirada bloqueada | `SECTOR_HAS_LINKED_USERS`; nada é alterado, e a tela lista as propriedades e as contagens que impediram a retirada, a partir de `details`. O pop-up "Não é possível remover" / "<setor> tem usuários ativos ou convites pendentes em propriedades do tipo <tipo>. Resolva esses vínculos antes de remover o setor do tipo.", com "Entendi" |
| Versão desatualizada | Ver 4.3, com recarga da lista do tipo |
| Erro ao salvar | Nada é alterado; o aviso "Não foi possível salvar os setores do tipo. Tente novamente em instantes." aparece na tela, que mantém a seleção |

> O aviso de alcance é o pop-up "Alterar o tipo Hotel?" / "Os setores marcados valem para todas as propriedades do tipo Hotel. Setores desmarcados deixam de ser oferecidos nelas.", com as ações "Aplicar a todas" e "Cancelar".

> **Decisão:** por Bianca Volpato em 2026-10-08, a alteração dos setores do tipo de propriedade exige ao menos um setor marcado ("Selecione ao menos um setor para o tipo."), e o pop-up de aviso de alcance tem as ações "Aplicar a todas" e "Cancelar".

> **PENDENTE:** os frames não cobrem os erros de setor inexistente e sem permissão, e falta definir onde a tela fica na navegação.

> O contrato tem `GET` e `PUT /property-types/{type}/sectors` (`getPropertyTypeSectors` e `replacePropertyTypeSectors`), conforme o ADR-017. A alteração dos setores do tipo é feita em Vínculos → Propriedades ([FEAT-ORG-008](../../03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md)), e não na propriedade. O comportamento acima vale para essa tela, que é especificada na [TASK-UX-016](../../09-tasks/ux-ui/task-ux-016-especificar-as-telas-de-vinculos.md) e implementada na [TASK-ORG-018](../../09-tasks/frontend/task-org-018-telas-de-vinculos.md).

### 5.7 Setor na propriedade

**Frames** da página SPEC 009 do Figma ([DEC-078](https://suricatotask.lovable.app/decisoes) q8), que substituem os PROP 05, 05.1 e 05.2 da página REVIEW TELAS, que deixou de ser usada:

- **Setores no detalhe da propriedade e detalhe do setor:** [PROP 09.01 · Propriedade — Setores em chips](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-4593), [PROP 09.02 · "+4 setores" aberto](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-4666), [PROP 09.03 · Setor — Detalhes](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-4732), [PROP 09.04 · Sem responsável específico](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-4884), [PROP 09.05 · Ver todos os colaboradores](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-5028), [PROP 09.06 · Só leitura](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-5174).
- **Estados do detalhe do setor:** [09.07 Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-5314), [09.08 Sem colaboradores](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-5377), [09.09 Erro ao carregar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-5477), [09.10 Não encontrado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-5529), [09.11 Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-5581), [09.12 Serviço indisponível](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-5633), [09.13 Sem conexão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-5752), [09.49 Propriedade inativa](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3341-8905), [09.50 Sem permissão para ver colaboradores](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3341-9201).
- **Ver todos os colaboradores:** [09.42 Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3257-41353), [09.43 Vazio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3257-41483), [09.44 Erro ao carregar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3257-41590), [09.45 Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3257-41702), [09.46 Serviço indisponível](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3257-41814), [09.47 Sem conexão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3257-41926).
- **Edição dos responsáveis do setor:** [09.14 Inicial](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-5904), [09.15 Buscar colaborador](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-6011), [09.16 Com alterações](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-6116), [09.17 Limite de 5](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-6231), [09.18 Principal obrigatório](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-6373), [09.19 Lista vazia](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-6477), [09.20 Pessoa fora do setor](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-6603), [09.21 Descartar alterações](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-6732), [09.22 Salvando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-6737), [09.23 Alterações salvas](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-6854), [09.24 Lista alterada (conflito)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-7026), [09.25 Propriedade inativa](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-7038), [09.26 Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-7050), [09.27 Serviço indisponível](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-7062), [09.28 Erro ao salvar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-7182), [09.29 Sem conexão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-7302), [09.48 Busca sem resultados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3257-42037). Os textos de conflito, propriedade inativa e serviço indisponível estão na seção 4.6 das Mensagens.

Os frames do histórico do setor na propriedade são o [HIST 12.26](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3346-5038) e os PROP 09.30 a 09.41, na página da SPEC 012 (4.6).

**Decisão:** as ações do setor na propriedade seguem a decisão [DOC-068](https://suricatotask.lovable.app/decisoes) do Suricato, do Tech Lead. Entram no MVP o detalhe (q1), a troca de responsáveis (q6) e o histórico, com exportação em CSV (q17 e q18). "Inativar" não existe, porque a inativação do setor vale para todas as propriedades (q11 e q13, ADR-017), e "Exportar dados do Financeiro" foi removido do Figma (q15).

**Conteúdo** (`RN-ORG-164`): "Detalhes do setor" da propriedade selecionada, com a situação, os responsáveis específicos, os colaboradores e os cargos. Os dados vêm dos colaboradores vinculados ao setor naquela propriedade (q2 e q4). Cada colaborador aparece com a foto, o nome e, abaixo do nome, o cargo (q3). Sem responsável específico, vale o responsável da propriedade (`RN-ORG-46` e `RN-ORG-48`).

**Situação:** o selo mostra só "Com colaboradores" (q5). No detalhe da propriedade, os setores sem colaboradores ficam ocultos e só aparecem no convite e nas operações que dependem deles; o setor volta a aparecer quando alguém é transferido ou convidado para ele (q13).

**Edição dos responsáveis** (PROP 09.14 a 09.29 e 09.48): "Editar responsáveis", com a lista "Responsáveis do setor" ("Até 5 pessoas do setor <setor> nesta propriedade. Uma delas é a principal.", com "do setor <setor>" no lugar do nome com artigo do frame, pela DEC-078 q1) e a contagem "<n> de 5 responsáveis". Cada pessoa mostra o selo "Principal" ou a ação "Tornar principal", e o "x" de retirar; "Adicionar responsável" abre a busca entre os colaboradores. O setor tem de 0 a 5 responsáveis (q7), escolhidos só entre os colaboradores do setor naquela propriedade (q8). "Salvar alterações" registra a troca no histórico do setor na propriedade, e "Cancelar" descarta.

**Histórico:** lista as alterações do setor e as trocas de responsáveis nesta propriedade, com os filtros de período e de ação do histórico da seção 4.6, sem a entrada e a saída de colaboradores, que são do histórico de Usuários (ADR-016), e exporta o resultado em CSV (q17 e q18).

**Contrato:** o detalhe usa `getPropertySector` (`GET /properties/{id}/sectors/{sectorId}`, com `structures.properties.read`), que traz a situação (`link.status`), os responsáveis com o principal, a indicação de que vale o responsável da propriedade quando não há responsável específico, a contagem de colaboradores ativos e os cargos. A lista de colaboradores e a escolha do responsável usam `listPropertyLinkedUsers` com o filtro `sectorId`. A edição do responsável usa `replacePropertySectorManagers` (`PUT /properties/{id}/sectors/{sectorId}/managers`), com `structures.propertySectorManagers.update` (ADR-036), `If-Match` e o corpo `{managers: [{userId, primary}]}`; `getPropertySectorManagers` relê a lista. O histórico usa `listPropertySectorHistory` e a exportação, `exportPropertySectorHistory`, com `structures.history.read`. O contrato aceita qualquer fluxo de tela que envie a lista completa.

> **Proposta:** do executor da TASK-DOC-068, de 2026-11-15, para a UX/UI: a edição do responsável (PROP 05.1) mostra a lista de responsáveis com o principal destacado e a ação "Tornar principal" em cada linha; o primeiro adicionado vira principal; ao remover o principal e sobrar outros, a tela obriga a escolher o novo antes de salvar (`RN-ORG-38` e `RN-ORG-47`); a pessoa é escolhida por busca por nome entre os colaboradores do setor na propriedade. Opções não escolhidas: marcar o principal por botão de opção em cada linha; escolher a pessoa em lista suspensa completa. Como desfazer: é decisão de tela, sem efeito no contrato.

> **Proposta:** do executor da TASK-DOC-068, de 2026-11-15, para a UX/UI: o detalhe mostra 5 colaboradores e a ação "Ver todos" abre a lista paginada, com 20 por página, por `listPropertyLinkedUsers` com o filtro `sectorId`. Os cargos do setor aparecem no detalhe, vindos de `jobTitles` de `getPropertySector`. Opções não escolhidas: mostrar só a contagem, sem lista; lista completa em tela própria. Como desfazer: decisão de tela, sem efeito no contrato.

### 5.8 Reativação de propriedade

**Frames:** a ação fica no detalhe da propriedade inativa ([PROP 03 · Detalhes](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2013-15477)), no lugar de "Inativar". O pop-up está em [PROP 13.18 · Inicial](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-6390), [PROP 13.19 · Responsáveis escolhidos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-6422), [PROP 13.20 · Sem responsável](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-6480), [PROP 13.21 · Enviando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-6517), [PROP 13.22 · Propriedade reativada](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-6561) e [PROP 13.23 · Pessoas indisponíveis](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-6666), da página SPEC 013 do Figma (SPEC-013, história de usuário 3).

**Contrato:** `activateProperty` (`POST /properties/{id}/activate`), com a permissão `structures.properties.update`, `If-Match` e, no corpo, os responsáveis da propriedade reativada em `managers`, obrigatório, com as regras do cadastro (`PropertyActivateInput`; 5.2.3). A propriedade volta sempre a `active`. Decisões de Eduardo Kipper de 2026-10-22 e 2026-10-23, registradas pela [TASK-DOC-047 — Registrar no contrato a reativação de setor e de propriedade](../../09-tasks/documentacao/task-doc-047-registrar-reativacao-de-setor-e-propriedade-no-contrato.md), e da SPEC-013 ([ADR-040](../../02-arquitetura/adrs/ADR-040-responsaveis-da-propriedade-lista-e-transferencia.md)), que trocou `managerId` pela lista.

**Fluxo** (`RN-ORG-10` e `RN-ORG-31`):

1. O colaborador encontra a propriedade inativa pelo filtro de situação da lista (4.1) e abre o detalhe.
2. No detalhe da propriedade inativa, a ação "Reativar" aparece no lugar de "Inativar", somente para quem tem `structures.properties.update`.
3. O aplicativo abre o pop-up "Reativar <nome da propriedade>?", que pede os responsáveis da propriedade reativada (PROP 13.18).
4. O colaborador escolhe uma ou mais pessoas, uma delas a principal, na lista de 5.2.3 (PROP 13.19). As pessoas vêm de `listPropertyManagers`, como no cadastro. "Reativar" fica habilitado: sem ninguém escolhido, o pop-up mostra o erro do PROP 13.20, sem enviar.
5. Confirmada, a reativação é enviada com os responsáveis escolhidos em `managers` e o `ETag` da leitura em `If-Match`. Durante o envio, o pop-up continua à vista, com "Reativando…" (PROP 13.21).

> **Decisão:** por Bianca Volpato em 2026-10-23, a escolha do responsável fica no próprio pop-up de confirmação, com um campo "Responsável" no lugar de uma etapa própria, porque o contrato pede só esse dado. Com a SPEC-013, o pop-up passa a ter a lista de responsáveis dos frames PROP 13.18 a PROP 13.23.

**Vínculos não restaurados:** a reativação não restaura os vínculos nem as responsabilidades encerrados durante a inativação (`RN-ORG-21` e `RN-ORG-27`); os responsáveis anteriores não voltam sozinhos (`RN-ORG-40`). Usuários e demais vínculos são associados de novo, de forma explícita (`RN-ORG-28`), e os convites cancelados não são reenviados (`RN-ORG-29`). O histórico anterior à inativação continua consultável (`RN-ORG-30`). Os responsáveis escolhidos na confirmação são os únicos vínculos criados pela reativação.

| Resultado | Comportamento |
| --- | --- |
| Reativada | O pop-up fecha, e o detalhe mostra a situação "Ativa" (`RN-ORG-10`), os responsáveis em "Informações cadastrais" e a ação "Inativar" de volta, com o aviso flutuante da seção 3.3 das Mensagens (PROP 13.22). A propriedade aparece como ativa na lista |
| Propriedade não inativa | `PROPERTY_NOT_INACTIVE` (HTTP 409): a propriedade está ativa. Nada é alterado; a tela recarrega a situação atual, com o texto da seção 4.6 das Mensagens |
| Sem responsável, sem principal, mais de 5 ou pessoa que não pode ser responsável | `VALIDATION_ERROR` (HTTP 400) com `details.field` em `managers` ou num item dele. Nada é alterado; o pop-up continua aberto, com a lista em destaque (PROP 13.20) e o texto da seção 4.6 das Mensagens |
| Pessoas indisponíveis | Com o Serviço de Usuários indisponível, a busca não traz pessoas (PROP 13.23) |
| Propriedade inexistente | `PROPERTY_NOT_FOUND`; texto da seção 3.2 das Mensagens e volta à lista |
| Sem permissão | `FORBIDDEN`; segue 4.2 |
| Versão desatualizada | `PRECONDITION_FAILED` (HTTP 412); segue 4.3 |
| Serviço indisponível | `SERVICE_UNAVAILABLE` (HTTP 503), inclusive quando o Serviço de Usuários não confere os responsáveis. Nada é gravado; o pop-up continua aberto, com o texto "Não foi possível salvar. Tente novamente." da seção 3.2 das Mensagens |

> **PENDENTE:** a `RN-ORG-28` (em revisão), repetida na descrição de `activateProperty`, pede que os setores sejam associados de novo após a reativação, mas, pelo [ADR-017](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md), os setores da propriedade vêm do tipo dela e não são associados a uma propriedade isolada (5.6). Conciliar a regra e o contrato com o ADR. Até lá, a mensagem de confirmação não cita setores.

## 6. Setores

### 6.1 Lista de setores

**Frames:** [SET 01 · Lista](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2013-18569), [SET 01.2 · Lista — Sem resultados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2108-1378), [SET 01.3 · Lista — Vazio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2108-1582) e [SET 01.4 · Lista — Erro de carregamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2108-1785), [SET 01.1 · Lista — Filtros abertos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2235-2078), [SET 01.5 · Lista — Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2235-1653), [SET 01.6 · Lista — Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2235-1874), [SET 01.7 · Lista — Filtro de situação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2235-2305), [SET 01.8 · Lista — Filtrada](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2260-2195) e [SET 01.9 · Filtros — Opções do filtro](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2260-2414).

**Fluxo:**

1. O colaborador abre "Setores" ("Veja em quantos hotéis ou sedes cada setor está presente.").
2. O gráfico "Presença nos hotéis e sedes" compara os setores por "Propriedades" ou "Colaboradores" (`getSectorPresenceRanking`, métricas `properties` e `collaborators`).
3. Em "Todos os setores", cada card mostra nome, situação, "Presente em", "Hotéis/sedes", "Colaboradores" e "Ver detalhes", em ordem alfabética ("Nome" com a seta para cima), que o colaborador pode trocar em "Ordenar" (4.4).
4. "Buscar setor" e "Filtros" refinam a lista. O painel "Filtrar setores" oferece "Tipo de propriedade" (Hotel ou Sede, pelo filtro `presence`), "Tipo de setor" ("Todos os tipos") e "Situação" ("Todas", o padrão, "Ativas" e "Inativas", conforme 4.1), com "Limpar" e o botão "Ver <N> setores", que aplica os filtros (4.4).
5. "Exportar relatório" gera o CSV com os mesmos filtros, sem paginação (6.6).
6. "Adicionar setor" abre o cadastro (`structures.sectors.create`).

**Presença:** é uma lista derivada dos tipos de propriedade aos quais o setor está vinculado e pode estar vazia (ADR-017). "Presente em" mostra "Hotéis", "Sedes" ou "Hotéis e sedes"; um setor sem vínculo mostra presença vazia, com o texto da seção 5.1 das Mensagens.

> **Decisão:** por Eduardo Kipper em 2026-11-09, registrada na decisão DOC-067 do Suricato, na [TASK-DOC-067 — Definir o filtro por propriedade, os cargos no cadastro e o relatório de setores](../../09-tasks/documentacao/task-doc-067-setores-filtro-por-propriedade-cargos-e-relatorio.md), a lista de setores não tem filtro por propriedade. O filtro "Propriedade" do frame SET 01.9 passa a ser por tipo de propriedade (Hotel ou Sede), que o contrato já oferece em `presence`, em `listSectors` e em `exportSectorsReport`.

> **PENDENTE:** o contrato não descreve o comportamento do texto de busca de setores (FEAT-ORG-007).

> **Decisão:** por Bianca Volpato em 2026-10-08, o gráfico de presença não tem estado próprio de carregamento nem de erro. Ele acompanha os estados da lista (4.1) e, nos estados vazio, nenhum resultado e erro, não é exibido, como nos frames.

### 6.2 Cadastro de setor

**Frames:** [SET 02.1 · Cadastrar — Dados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2013-18764) e [SET 02.3 · Cadastrar — Revisão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2013-18925). Os estados estão em [SET 02.5 · Erros de validação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2238-1705), [SET 02.6 · Enviando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2238-1783), [SET 02.7 · Nome duplicado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2253-5296) e [SET 02.8 · Concluído](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2253-5383).

| Etapa | Conteúdo | Validações e regras |
| --- | --- | --- |
| 1. Dados | Nome do setor ("Ex.: Financeiro"); Tipo do setor ("Selecione o tipo") | Nome e tipo obrigatórios (`RN-ORG-200`). Nome único, sem diferenciar maiúsculas e acentos (`RN-ORG-67`). Tipo: operacional, administrativo ou apoio, conforme o contrato |
| 2. Revisão | Nome e tipo; "Voltar" e "Cadastrar setor" | — |

O cadastro do setor não pede cargos, e o contrato não aceita `jobTitleIds` no `createSector`: o setor nasce sem cargos, e eles são escolhidos em Vínculos → Setores ([FEAT-ORG-008](../../03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md)). O frame [SET 02.2 · Cadastrar — Cargos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2013-18827) deixa de ser usado, e o SET 02.3 deixa de mostrar os cargos selecionados; os ajustes de frame estão na [TASK-UX-015](../../09-tasks/ux-ui/task-ux-015-criar-as-telas-de-vinculos-em-alta-fidelidade.md).

> **Decisão:** por Eduardo Kipper em 2026-11-09, registrada na decisão DOC-067 do Suricato, os cargos do setor continuam escolhidos só no menu Vínculos, como decidido em 2026-10-09, apesar de a revisão de telas voltar a mostrar a etapa de cargos.

| Resultado | Comportamento |
| --- | --- |
| Sucesso | O setor é criado ativo, com presença vazia e contagens em zero (FEAT-ORG-003). O pop-up "Setor cadastrado" / "<nome> foi criado e já aparece na lista de setores." oferece "Ver setor" e "Voltar à lista"; texto na seção 3.3 das Mensagens |
| Nome já usado | `SECTOR_ALREADY_EXISTS`; volta à etapa Dados, com o campo Nome em destaque e a mensagem "Já existe um setor com este nome." |
| Nome ou tipo inválidos | `VALIDATION_ERROR`; mensagem no campo; texto na seção 3.4 das Mensagens |

> Os campos obrigatórios e o código interno do setor foram decididos por Eduardo Kipper em 2026-10-09 (`RN-ORG-66` e `RN-ORG-200`). O código é gerado pelo sistema e não aparece no cadastro.

### 6.3 Detalhe do setor

**Frames:** [SET 03 · Detalhes](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2019-3441) e [SET 03.3 · Detalhes — Cargos do setor](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2255-1813). O SET 03.3 acrescenta "Cargos do setor" ("<n> cargos vinculados à <setor> e quantas pessoas ocupam cada um"), com sigla, nome, quantidade de colaboradores e "Ver" em cada cargo, e o link "Ver todos os cargos".

**Conteúdo:** resumo com nome, situação, quantidade de propriedades e de colaboradores; "Responsáveis por hotel", com busca "Buscar hotel ou responsável", "Filtros", cards por propriedade ("Gerente responsável", "Equipe", "Ver hotel") e "Mostrar mais" (4.4). O detalhe mostra em quais propriedades o setor está ativo (`RN-ORG-166`). Para quem tem `structures.history.read`, o detalhe mostra também o "Histórico recente", com as 5 alterações mais recentes do setor (4.6); para os demais, o bloco não aparece.

**Ações:** "Ver hotel" abre o setor na propriedade (5.7). Editar e inativar: ver 6.4 e 6.5.

> **PENDENTE:** o detalhe não mostra os botões de editar e inativar, que aparecem só em SET 04.1. O rótulo "Gestão por unidade" não tem origem identificada.

> O bloco "Histórico recente" do setor está no [HIST 12.02](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3136-4705) (4.6).

> O detalhe do setor vem de `getSector`; os cargos do setor, de `getSectorJobTitles`; e o "Histórico recente", de `listSectorHistory` (4.6).

### 6.4 Edição de setor

**Frames:** [SET 04.1 · Editar — Dados gerais](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2013-18413) e [SET 04 · Editar — Pop-up Atenção](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2013-19149). Os estados estão em [SET 04.5 · Alterações salvas](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2238-1865), [SET 04.6 · Conflito de edição](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2238-1942) e [SET 04.7 · Descartar alterações](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2253-5402).

**Dados gerais:** nome e tipo do setor. A troca de nome é permitida e fica no histórico com o nome anterior e o novo (`RN-ORG-68` e `RN-ORG-69`); o nome continua único.

**Cargos:** a edição do setor não altera os cargos do setor. A lista de cargos do setor é mantida em Vínculos → Setores ([FEAT-ORG-008](../../03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md)), especificada na [TASK-UX-016](../../09-tasks/ux-ui/task-ux-016-especificar-as-telas-de-vinculos.md). O frame [SET 04.4 · Editar — Cargos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2013-18483) deixa de ser usado nesta tela, e o seletor "Seção da edição" do setor deixa de oferecer a seção Cargos. Confirmado por Eduardo Kipper em 2026-11-09, na TASK-DOC-067.

**Confirmação:** o pop-up "Antes de confirmar" / "A troca será registrada no histórico e pode alterar fluxos em andamento.", com "Confirmar mesmo assim" e "Cancelar".

> A edição do setor usa `updateSector`, com `If-Match` (4.3).

> O modelo do vínculo de cargos foi decidido por Eduardo Kipper em 2026-10-06, na [TASK-DOC-038](../../09-tasks/documentacao/task-doc-038-completar-contrato-de-estrutura-para-as-features.md): o cargo é do catálogo e pode constar da lista de cargos de vários setores (`RN-ORG-201`). A passagem da lista de cargos do setor para o menu Vínculos foi decidida em 2026-10-09 e registrada na [TASK-DOC-043](../../09-tasks/documentacao/task-doc-043-documentar-o-menu-de-vinculos.md).

> **PENDENTE:** não está definida qual ação abre o pop-up SET 04.

### 6.5 Inativação de setor

**Frames:** botão "Inativar" em [SET 04.1 · Editar — Dados gerais](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2013-18413), [SET 03.1 · Inativar — Confirmação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2239-1825) e [SET 03.2 · Inativar — Bloqueio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2239-1841). Confirmação: "Inativar setor?" / "Este setor deixa de aparecer nas listas e não recebe novos vínculos. O histórico é mantido.", com "Inativar" e "Cancelar". Bloqueio: "Não é possível inativar" / "Este setor ainda tem 21 colaboradores e 5 cargos ativos. Transfira ou inative os vínculos antes.", com "Ver vínculos" e "Entendi".

**Comportamento** (FEAT-ORG-003 e `RN-ORG-61` a `RN-ORG-64`):

- Ação do Administrador.
- A confirmação usa o texto da seção 5.2 das Mensagens. A inativação do setor não inativa cargos, porque a `RN-ORG-94` foi descontinuada.
- A inativação é bloqueada enquanto houver vínculos ativos com tipos de propriedade, usuários, convites pendentes ou responsabilidades; a tela informa o motivo do bloqueio, com o texto da seção 5.2 das Mensagens.
- O setor inativo não aparece para seleção em novos vínculos (TASK-ORG-013).

> A inativação usa `inactivateSector`, com `If-Match`, e o bloqueio é `SECTOR_HAS_LINKED_USERS`, com `details` dos tipos de propriedade, usuários, convites pendentes e responsabilidades que impedem a inativação.

> **PENDENTE:** o bloqueio do frame não cita os vínculos com tipos de propriedade nem as responsabilidades (`RN-ORG-61` e `RN-ORG-64`), e menciona "5 cargos ativos", que não impedem a inativação.

### 6.6 Relatório de setores

**Frames:** botão "Exportar relatório" em [SET 01 · Lista](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2013-18569) e [SET 05 · Relatório de setores](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2255-2003), [SET 05.1 · Relatório — Gerando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2259-1888) e [SET 05.2 · Relatório — Falha ao gerar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2259-1947). O SET 05 mostra "Relatório de setores" ("Setores, cargos e colaboradores de toda a rede."), com a tabela "Setor / Hotéis/sedes / Colaboradores", o total, a data da última atualização e o botão "Gerar relatório". O SET 05.1 mostra "Estamos gerando o relatório. Isso pode levar alguns instantes.", com o botão "Gerando relatório…" e "Você pode continuar usando o sistema enquanto isso.". O SET 05.2 mostra "Não foi possível gerar o relatório. Tente novamente em instantes.", com "Tentar novamente" e "Se o problema continuar, fale com o suporte."

**Comportamento** (ADR-018 e FEAT-ORG-003):

- O relatório usa a busca e os filtros aplicados na lista e exporta todos os resultados, sem paginação. Com a situação "Todas", envia `status=all`, como a lista (4.1).
- O arquivo é CSV, com as colunas Setor, Tipo, Presença, Propriedades, Colaboradores e Status, e abre no Excel em português do Brasil.
- O download é feito com o cabeçalho `Authorization` e salvo a partir da resposta, sem token em URL (TASK-ORG-006).
- Quem não tem `structures.sectors.read` não vê a ação.
- Enquanto o arquivo é gerado, a ação fica bloqueada; em falha, a tela informa o erro e permite tentar de novo. Textos nos frames SET 05.1 e SET 05.2, reunidos na seção 5.3 das Mensagens.

> **Decisão:** por Bianca Volpato em 2026-10-08, a tela de relatório (SET 05, SET 05.1 e SET 05.2) está desenhada, mas não entra no MVP por enquanto. Vale o "Exportar relatório" da lista, em CSV, conforme o ADR-018.

> **Decisão:** por Eduardo Kipper em 2026-11-09, registrada na decisão DOC-067 do Suricato, o relatório é um arquivo CSV gerado na hora e baixado direto, conforme o ADR-018, e não tem tela própria. Os frames SET 05, SET 05.1 e SET 05.2 deixam de ser usados, e não há "data da última atualização" nem geração em segundo plano.

> A exportação é em CSV, no formato do ADR-018, com a permissão de leitura de setores (`RN-ORG-182`, alinhada na [TASK-DOC-042](../../09-tasks/documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md)). **PENDENTE:** a Matriz de permissões pede controle de exportação separado da visualização.

### 6.7 Reativação de setor

**Frames:** ainda não desenhados (seção 11). A ação fica no detalhe do setor inativo ([SET 03 · Detalhes](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2019-3441)).

**Contrato:** `activateSector` (`POST /sectors/{id}/activate`), sem corpo, com a permissão `structures.sectors.update` e `If-Match`. Decisões de Eduardo Kipper de 2026-10-22, registradas pela [TASK-DOC-047](../../09-tasks/documentacao/task-doc-047-registrar-reativacao-de-setor-e-propriedade-no-contrato.md).

**Fluxo** (FEAT-ORG-003 e `RN-ORG-70`):

1. O colaborador encontra o setor inativo pelo filtro de situação da lista (4.1) e abre o detalhe.
2. No detalhe do setor inativo, a ação "Reativar" aparece no lugar de "Inativar", somente para quem tem `structures.sectors.update`.
3. O aplicativo pede confirmação, informando que os vínculos anteriores não são restaurados. O texto está na seção 5.4 das Mensagens.
4. Confirmada, a reativação é enviada com o `ETag` da leitura em `If-Match`.

**Vínculos não restaurados:** a reativação não restaura os vínculos anteriores com propriedades, usuários ou responsáveis (`RN-ORG-71`). O setor reativado não volta a nenhum tipo de propriedade: a presença continua vazia até que ele seja incluído de novo em Vínculos → Propriedades ([FEAT-ORG-008](../../03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md)), e "Presente em" mostra o texto de setor sem presença da seção 5.1 das Mensagens.

| Resultado | Comportamento |
| --- | --- |
| Reativado | A situação passa a "Ativo" no detalhe, a ação volta a ser "Inativar", e o setor aparece como ativo na lista e passa a ser oferecido para novos vínculos. A tela mostra o aviso da seção 3.3 das Mensagens |
| Já ativo | `SECTOR_ALREADY_ACTIVE` (HTTP 409); nada é alterado, e a tela recarrega a situação atual, com o texto da seção 5.4 das Mensagens |
| Setor inexistente | `SECTOR_NOT_FOUND`; texto da seção 3.2 das Mensagens e volta à lista |
| Sem permissão | `FORBIDDEN`; segue 4.2 |
| Versão desatualizada | `PRECONDITION_FAILED` (HTTP 412); segue 4.3 |
| Serviço indisponível | `SERVICE_UNAVAILABLE` (HTTP 503); nada é alterado; texto "Não foi possível salvar. Tente novamente." da seção 3.2 das Mensagens |

> **PENDENTE:** o detalhe do setor não mostra os botões de editar e inativar (6.3), e por isso também não tem onde mostrar "Reativar". Desenhar a ação no detalhe junto com os demais botões (seção 11).

## 7. Cargos

### 7.1 Lista de cargos

**Frames:** [CARG 01 · Lista](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2013-20865), [CARG 01.2 · Lista — Sem resultados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2108-2032), [CARG 01.3 · Lista — Vazio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2108-2315) e [CARG 01.4 · Lista — Erro de carregamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2108-2597), [CARG 01.1 · Lista — Filtros abertos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2235-3124), [CARG 01.5 · Lista — Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2235-2541), [CARG 01.6 · Lista — Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2235-2841), [CARG 01.7 · Lista — Filtro de situação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2235-3430), [CARG 01.8 · Lista — Filtrada](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2260-2644) e [CARG 01.9 · Filtros — Opções do filtro](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2260-2928).

**Fluxo:**

1. "Cargos" mostra indicadores ("Cargos ativos", "Total de cargos", "Cargos inativos" e "Colaboradores") e "Cargos cadastrados".
2. O catálogo carrega por "Mostrar mais" e abre ordenado por nome, de A a Z (ADR-020), que o colaborador pode trocar em "Ordenar" (4.4).
3. "Buscar cargo" procura por trecho do nome, sem diferenciar maiúsculas. O painel "Filtrar cargos" oferece "Setor" ("Todos os setores") e "Situação" ("Todas", o padrão, "Ativas" e "Inativas", conforme 4.1).
4. Cada card mostra nome, situação e a quantidade de colaboradores vinculados, e abre o detalhe. O "setor" do card nos frames deixa de existir, porque o cargo não tem setor (`RN-ORG-107` e `RN-ORG-201`).
5. "Adicionar cargo" abre o cadastro.

**Termo:** o cargo é sempre tratado como `jobTitle`, nunca como `role` (ADR-020).

> O catálogo vem de `listJobTitles`, com paginação, busca, filtro de situação e a permissão `structures.jobTitles.read`; o cadastro, a edição, a ativação e a inativação têm operações próprias (ADR-020). **PENDENTE:** o filtro "Setor" do frame não existe no contrato, que filtra cargos por `sectorType`, `status` e `search`.

### 7.2 Cadastro de cargo

**Frames:** [CARG 02.1 · Cadastrar — Dados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2013-20671) e [CARG 02.2 · Cadastrar — Revisão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2013-21125). Os estados estão em [CARG 02.5 · Erros de validação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2238-1958), [CARG 02.6 · Enviando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2238-2049), [CARG 02.7 · Nome duplicado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2253-5434) e [CARG 02.8 · Concluído](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2253-5534).

| Etapa | Campos | Validações e regras |
| --- | --- | --- |
| 1. Dados | Nome do cargo; Perfis do cargo; Descrição do cargo | Nome obrigatório e único em todo o SURA (`RN-ORG-78` e `RN-ORG-81`). Ao menos um perfil, sem o `admin` (`RN-ORG-107` e [ADR-030](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md)). Descrição opcional (`RN-ORG-108`). Não há setor (`RN-ORG-201`) |
| 2. Revisão | Nome, perfis, situação "Ativo" e descrição; "Voltar" e "Cadastrar cargo" | — |

- O código é gerado pelo sistema, único e nunca reutilizado, e não aparece como campo nem em outra tela (`RN-ORG-109` e `RN-ORG-110`).
- O cargo nasce ativo (`RN-ORG-106`).
- O campo "Setor vinculado" dos frames deixa de existir, e o campo de perfis ainda não tem frame. Os ajustes de frame estão na [TASK-UX-015](../../09-tasks/ux-ui/task-ux-015-criar-as-telas-de-vinculos-em-alta-fidelidade.md).
- O cadastro grava em duas etapas, conforme o ADR-030: cria o cargo (`createJobTitle`) e, em seguida, grava os perfis dele no Serviço de Usuários (`replaceJobTitleRoles`).

| Resultado | Comportamento |
| --- | --- |
| Sucesso | O cargo aparece no catálogo, com os perfis gravados; o código gerado não aparece. O pop-up "Cargo cadastrado" oferece "Ver cargo" e "Voltar à lista", com o texto da seção 3.3 das Mensagens |
| Nome já usado | `JOB_TITLE_ALREADY_EXISTS`; cadastro recusado, com o campo Nome em destaque e a mensagem "Já existe um cargo com este nome no SURA."; texto na seção 6.1 das Mensagens |
| Cargo criado, perfis não gravados | O cargo fica sem perfil. A tela avisa e oferece concluir em Vínculos → Cargos; enquanto não tiver perfil, o cargo não recebe convite (ADR-030) |

> O texto do pop-up "Cargo cadastrado" do frame, "<nome> foi criado no setor <setor>.", cita o setor, que o cargo não tem; o texto proposto está na seção 3.3 das Mensagens. **PENDENTE:** o texto do aviso de perfis não gravados é definido na [TASK-UX-016](../../09-tasks/ux-ui/task-ux-016-especificar-as-telas-de-vinculos.md).

### 7.3 Detalhe do cargo

**Frame:** [CARG 03 · Detalhes](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2013-20747).

**Conteúdo:** "Detalhes do cargo", com nome, situação, descrição ("Sobre o cargo") e data da última atualização (`RN-ORG-165`). Ações "Editar" e "Inativar cargo". O "setor" do frame deixa de existir, porque o cargo não tem setor (`RN-ORG-201`). Com o Serviço de Usuários indisponível, o restante do detalhe aparece normalmente, com o texto da seção 6.3 das Mensagens no lugar dos colaboradores.

> **Decisão:** por Bianca Volpato em 2026-10-08, o código do cargo, gerado pelo sistema, não aparece nas telas.

> O "Histórico recente" do frame segue 4.6 e vem de `listJobTitleHistory` (TASK-DOC-064).

> **PENDENTE:** o frame tem "Colaboradores vinculados". A TASK-UX-011 põe os ocupantes como `posterior`, mas a FEAT-ORG-005 inclui os ocupantes no detalhe, e o Serviço de Usuários ainda não tem operação para listá-los. Definir se a seção de colaboradores entra no MVP.

### 7.4 Edição de cargo

**Frames:** [CARG 04 · Editar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2013-20601), [CARG 04.1 · Alterações salvas](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2238-2112), [CARG 04.3 · Descartar alterações](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2253-5553). O frame [CARG 04.2 · Conflito de edição](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2238-2188) não é usado (4.3).

**Comportamento:** o colaborador altera o nome ou a descrição (FEAT-ORG-005). A troca de nome é permitida mesmo com ocupantes ativos, não cria novo cargo e fica no histórico com o nome anterior e o novo (`RN-ORG-89`, `RN-ORG-90`, `RN-ORG-103` e `RN-ORG-104`). "Salvar alterações" registra no histórico do cargo.

> **Decisão:** por Bianca Volpato em 2026-10-08, o "Status" do cargo é selecionável na edição, como o da propriedade. O campo "Setor vinculado" do frame CARG 04 deixa de existir, porque o cargo do catálogo não tem setor (`RN-ORG-201`). Os perfis e o cargo superior do cargo são editados em Vínculos → Cargos ([FEAT-ORG-008](../../03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md)), e não nesta tela, por decisão de Eduardo Kipper de 2026-10-09, registrada na [TASK-DOC-043](../../09-tasks/documentacao/task-doc-043-documentar-o-menu-de-vinculos.md).

A edição do cargo não tem controle otimista: não há estado de conflito de edição (4.3).

### 7.5 Inativação de cargo

**Frames:** botão "Inativar cargo" em [CARG 03 · Detalhes](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2013-20747), [CARG 03.1 · Inativar — Confirmação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2239-1857) e [CARG 03.2 · Inativar — Bloqueio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2239-1873). Confirmação: "Inativar cargo?" / "Este cargo deixa de aparecer nas listas e não pode ser atribuído a novos colaboradores. O histórico é mantido.", com "Inativar" e "Cancelar". Bloqueio: "Não é possível inativar" / "Este cargo ainda está vinculado a 6 colaboradores. Transfira os colaboradores antes de inativar.", com "Ver vínculos" e "Entendi".

**Comportamento** (FEAT-ORG-005, `RN-ORG-84` e `RN-ORG-100`):

- Ação do Administrador, com a confirmação da seção 6.2 das Mensagens.
- Bloqueada enquanto houver ocupantes ativos ou convites pendentes com o cargo, com alerta informando o motivo, com o texto da seção 6.2 das Mensagens.
- O cargo inativo não aparece para seleção em novos vínculos e continua no histórico.

> A API exclui só o cargo que nunca entrou em uso e recusa o cargo em uso com `JOB_TITLE_IN_USE` (`RN-ORG-96`, decisão de 2026-10-06 na TASK-DOC-038). Por decisão de Eduardo Kipper de 2026-10-13, a tela não oferece exclusão no MVP: o cargo sai de uso pela inativação.

### 7.6 Reativação de cargo

**Frames:** ainda não desenhados (seção 11). A ação fica no detalhe do cargo inativo ([CARG 03 · Detalhes](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2013-20747)), no lugar de "Inativar cargo".

**Fluxo** (FEAT-ORG-005 e `RN-ORG-83`):

1. O colaborador encontra o cargo inativo pelo filtro de situação da lista (4.1) e abre o detalhe.
2. No detalhe do cargo inativo, a ação "Reativar cargo" aparece no lugar de "Inativar cargo", somente para quem tem `structures.jobTitles.update`.
3. O aplicativo pede confirmação, informando que os ocupantes anteriores não são restaurados. O texto está na seção 6.4 das Mensagens.
4. Confirmada, a reativação é enviada (`activateJobTitle`, `POST /job-titles/{id}/activate`, sem corpo e sem `If-Match`, porque o cargo não tem controle otimista).

**Vínculos não restaurados:** a reativação não restaura os vínculos anteriores com usuários (`RN-ORG-87`). Os colaboradores que ocupavam o cargo não voltam a ele; o cargo volta a poder ser atribuído a novos colaboradores.

| Resultado | Comportamento |
| --- | --- |
| Reativado | A situação passa a "Ativo" no detalhe, a ação volta a ser "Inativar cargo", e o cargo aparece como ativo na lista e passa a ser oferecido para novos vínculos. A tela mostra o aviso da seção 3.3 das Mensagens |
| Já ativo | `JOB_TITLE_ALREADY_ACTIVE` (HTTP 409); a tela recarrega a situação atual, com o texto da seção 6.4 das Mensagens |
| Cargo inexistente | `JOB_TITLE_NOT_FOUND`; texto da seção 3.2 das Mensagens e volta à lista |
| Sem permissão | `FORBIDDEN`; segue 4.2 |
| Permissão não resolvida | `SERVICE_UNAVAILABLE` (HTTP 503); nada é alterado; texto "Não foi possível salvar. Tente novamente." da seção 3.2 das Mensagens |

> O código `JOB_TITLE_ALREADY_ACTIVE` e o uso de `structures.jobTitles.update` na reativação ainda são desenho provisório no contrato (`x-sura-pendencias` de `activateJobTitle`). Se o contrato tornar a operação idempotente, o estado "Já ativo" deixa de existir.

## 8. Permissões por ação

A última coluna registra os perfis da versão anterior da Matriz de permissões. A Matriz atual descreve só as permissões de cada ação; no MVP, só o `admin` as recebe, e os demais perfis são cadastrados com as permissões e os escopos que a Matriz aceita (TASK-DOC-051; SPEC-020).

| Ação | Permissão no contrato ou ADR | Perfis na versão anterior da Matriz |
| --- | --- | --- |
| Listar e consultar propriedades | `structures.properties.read` | RH e Administrador; demais conforme escopo |
| Cadastrar propriedade | `structures.properties.create` | RH e Administrador |
| Editar e inativar propriedade | `structures.properties.update` | RH e Administrador; os perfis que inativam são definidos na homologação (5.5) |
| Reativar propriedade | `structures.properties.update` (TASK-DOC-047) | RH e Administrador ("Ativar/Inativar Propriedade") |
| Consultar o endereço pelo CEP, no cadastro e na edição de propriedade | `structures.properties.create` ou `structures.properties.update`, em `lookupPropertyAddressByPostalCode` (DOC-058, q2) | RH e Administrador, como o cadastro e a edição |
| Alterar setores do tipo de propriedade, em Vínculos → Propriedades | `structures.propertyTypeSectors.update` | Não consta da Matriz |
| Listar, consultar setores e exportar relatório | `structures.sectors.read` | RH e Administrador; demais conforme escopo |
| Cadastrar setor | `structures.sectors.create` | RH e Administrador |
| Editar e inativar setor | `structures.sectors.update` | Editar: RH e Administrador; inativar: Administrador |
| Reativar setor | `structures.sectors.update` (TASK-DOC-047) | Administrador ("Ativar/Inativar Setor") |
| Alterar a lista de cargos do setor, em Vínculos → Setores | `structures.sectorJobTitles.update` | RH e Administrador |
| Consultar cargos | `structures.jobTitles.read` (ADR-020) | RH e Administrador; demais conforme escopo |
| Cadastrar cargo | `structures.jobTitles.create` e, para gravar os perfis, `users.jobTitleRoles.update` (ADR-030) | RH e Administrador; a permissão dos perfis não consta da Matriz |
| Editar, ativar e inativar cargo | `structures.jobTitles.update` | Editar: RH e Administrador; ativar e inativar: Administrador |
| Consultar o setor na propriedade e os responsáveis dele (5.7) | `structures.properties.read`, escopo `property` (TASK-DOC-068) | RH e Administrador; demais conforme escopo |
| Trocar os responsáveis do setor na propriedade (5.7) | `structures.propertySectorManagers.update`, escopo `property` (DOC-068, q9, e ADR-036) | Administrador, no MVP |
| Consultar o histórico de propriedade, setor, setor na propriedade e cargo, e exportar o histórico do setor na propriedade em CSV | `structures.history.read`, escopo `property` (TASK-DOC-064 e DOC-068, q17 e q18) | Administrador, no MVP |

> **PENDENTE:** no contrato, usar a permissão da edição para inativar setor (`structures.sectors.update`) e para ativar e inativar cargo (`structures.jobTitles.update`) ainda é desenho provisório, e a Matriz de permissões atribui essas ações só ao Administrador.

Ações sem permissão não são oferecidas. Informações restritas aparecem só para quem tem a permissão, e a tela deixa claro quando uma ação não está disponível por falta de permissão (seção 16 do Mapa do Módulo).

## 9. Acessibilidade e responsividade

- A situação de propriedades, setores e cargos não é comunicada só por cor: o badge sempre tem texto (seção 16 do Mapa do Módulo).
- A descrição da foto da propriedade é usada como descrição acessível da imagem, conforme o texto de ajuda dos frames.
- Mensagens de validação ficam associadas ao campo correspondente e são anunciadas a tecnologias assistivas, assim como o início do carregamento e os estados de erro.
- O indicador de etapas informa a etapa atual e as concluídas por texto, e não só pelo ícone.
- Pop-ups de confirmação recebem o foco ao abrir e o devolvem à ação de origem ao fechar.
- Os frames existentes são mobile. **Decisão:** por Bianca Volpato em 2026-10-08, o layout deve ser responsivo. As telas maiores estão fora do escopo por enquanto.

## 10. Componentes do Design System

Os wireframes usam poucas instâncias do Design System: só **Pagination (Item)** nas listas e **Button** no pop-up SET 04. Os demais elementos estão desenhados como frames soltos. A tabela abaixo associa cada elemento ao componente do [Design System do SURA](../design-system/design-system-do-sura.md) de mesmo papel.

| Elemento nas telas | Componente do Design System | Situação no wireframe |
| --- | --- | --- |
| "Mostrar mais" das listas, no lugar da paginação (4.4) | **PENDENTE**: `Pagination` deixa de ser usado, e o componente do botão não está definido | Os frames anteriores à REVIEW TELAS usavam a instância `Pagination (Item)` |
| Selo "Rascunho salvo" dos cadastros (4.5) | **PENDENTE** | Frame solto |
| Botões de ação (Adicionar, Próximo, Salvar alterações, Inativar, Exportar) | `Button` | Instância só no pop-up SET 04; demais são frames soltos |
| Links "Ver todos", "Ver mais", "Remover", "Limpar" | `Text Button` | Frames soltos |
| Campos de texto, busca e área de observações | `Input` | Frames soltos |
| Seletores (tipo, estado, responsável, setor, cargo, seção da edição, filtros) | `Dropdown` | Instâncias renomeadas nos painéis de filtros de propriedades, setores e cargos, sem o nome do componente de origem; demais são frames soltos |
| Badges de situação e chips de setor | `Badge & Chip` | Frames soltos |
| Cards de lista, resumo e seções do detalhe | `Card (Vertical)` e `Card (Horizontal - Small)` | Frames soltos |
| Indicador de etapas dos cadastros | `Stepper` | Frame solto |
| Pop-ups de confirmação, bloqueio e conflito | `Pop-Up` | Frame solto, com botões `Button`. As camadas dos botões ainda têm nomes de outro modal ("BOTÃO — TENTAR NOVAMENTE" e "BOTÃO — FALAR COM O SUPORTE") |
| Avatares de colaboradores e responsáveis | `Avatar` | Imagens ou frames soltos |
| Cabeçalho | `Navbar Top` | Frame solto com o mesmo nome |
| Carregamento | `Loader` | Não aplicado; os frames de carregando usam cartões em esqueleto e o texto "Carregando…" |
| Estados de erro e alertas | `Alert` | Não aplicado; os estados usam blocos próprios |
| Alternância "Propriedades" / "Colaboradores" do gráfico | `Tab` ou `Button Group` | Frame solto |

> **PENDENTE:** a correspondência acima foi feita pelo papel do elemento, porque os frames não usam as instâncias. O design precisa confirmar os componentes e aplicá-los nos frames antes da implementação.

## 11. Frames e estados que faltam desenhar

Em 2026-10-08, foram desenhados no Figma os estados de carregando, sem permissão, filtro de situação, erros de validação, enviando, alteração salva, conflito de edição, foto, inativação, a alteração dos setores do tipo de propriedade, o CNPJ e os nomes duplicados, a conclusão dos cadastros, descartar alterações, ação sem permissão, os cargos no detalhe do setor, o relatório de setores, a lista filtrada, as opções dos filtros, a seção Foto sem foto e o código do cargo, citados nas seções 4 a 7. Ainda faltam:

| Tela | Estados ou telas sem frame |
| --- | --- |
| Listas (PROP, SET, CARG) | Opções dos filtros de região e de tipo de setor; campo "Situação" no painel de PROP 01.9 (4.1) |
| Setores do tipo de propriedade | Erros de setor inexistente e sem permissão |
| Setor | Botões de editar e inativar no detalhe |
| Cadastros de propriedade e de setor | Indicação dos campos obrigatórios e opcionais (`RN-ORG-198` e `RN-ORG-200`) |
| Endereço da propriedade, no cadastro (PROP 02.2) e na edição (PROP 04.2) | Campos Logradouro, Número, Complemento e Bairro no lugar de "Endereço completo", e os estados consultando o CEP, CEP encontrado, CEP não encontrado e CEP inválido (5.2.1), no modelo de USR 03.12, 03.2, 03.3 e 03.4 |
| Situação da propriedade, na página REVIEW TELAS (PROP 02.1 e 04.1) | Aviso de PROP 02.1 sem "Você pode mudar depois"; valor "Ativa" no lugar de "Ativo" em PROP 04.1 (5.2 e 5.4) |
| Reativação de propriedade (detalhe, PROP 03) | O pop-up com os responsáveis foi desenhado em PROP 13.18 a PROP 13.23, que não trazem a propriedade não inativa (5.8). Falta também o aviso de limite de 5 responsáveis no cadastro e na reativação, que só a edição tem (PROP 13.30), e a busca em andamento e sem resultado na folha de responsáveis (5.2.3) |
| Reativação de setor (detalhe, SET 03) | Ação "Reativar" no detalhe do setor inativo, pop-up de confirmação, aviso de reativado e setor já ativo (6.7) |
| Reativação de cargo (detalhe, CARG 03) | Ação "Reativar cargo" no detalhe do cargo inativo, pop-up de confirmação, aviso de reativado e cargo já ativo (7.6) |
| Ação sem permissão (PROP 07, SET 07, CARG 07) | Variante "reativar" do pop-up "Sem permissão para esta ação" |
| Listas da REVIEW TELAS (PROP, SET, CARG) | "Mostrar mais 10" e a contagem "Mostrando 10 de <total>", no lugar de 6 e 7 itens; estados de carregando e de erro do "Mostrar mais"; opções de "Ordenar" e o controle na lista de cargos; botão de filtros com 0 e sem número (4.4) |
| Cadastros da REVIEW TELAS (PROP 02, SET 02, CARG 02) | O mesmo tempo estimado em todas as etapas do SET 02; aviso "Continuar de onde parou?"; "Cancelar" sem o pop-up de descarte no cadastro (4.5) |
| Cadastro de propriedade (PROP 02.1 e PROP 02.2) | Estados da consulta por CNPJ: consultando, nome sugerido e CNPJ não encontrado (5.2.2) |
| Filtros da lista de setores (SET 01.9) | Filtro "Tipo de propriedade" (Hotel ou Sede) no lugar de "Propriedade" (6.1) |

> **PENDENTE:** desenhar os itens acima no Figma antes da aprovação desta especificação, conforme a pendência da TASK-UX-011. Os frames são desenhados por Bianca Volpato (decisão de 2026-10-08).

> **PENDENTE:** resolver as dependências que restam na seção 8 do [Conteúdo e Mensagens — Estrutura Organizacional](../conteudo-e-mensagens/mensagens-de-estrutura-organizacional.md).

## 12. Critérios de validação

- [ ] As listas de propriedades, setores e cargos abrem com o filtro de situação em "Todas" e mostram os itens de todas as situações, inclusive os inativos.
- [ ] O filtro de situação oferece "Todas", "Ativas" e "Inativas" em propriedades, setores e cargos; "Todas" envia `status=all`, e cada outra opção mostra somente os itens daquela situação.
- [ ] As listas carregam 10 itens por vez (`pageSize=10`); "Mostrar mais" acrescenta os próximos 10, ou a quantidade que falta quando restam menos de 10, e some quando todos os itens foram carregados.
- [ ] Com 70 propriedades, a lista mostra "Mostrando 10 de 70 propriedades" ao abrir e "Mostrando 20 de 70 propriedades" depois de um toque em "Mostrar mais".
- [ ] O botão do painel de filtros mostra a quantidade de itens dos filtros escolhidos antes de aplicá-los, mostra 0 quando nenhum item atende aos filtros e aparece sem número quando a contagem falha.
- [ ] As listas de propriedades, setores e cargos abrem em "Nome" com a seta para cima, de A a Z, sem prioridade por situação, e voltam a essa ordem quando o colaborador sai e volta à lista.
- [ ] "Ordenar" oferece os critérios "Nome" e "Data", e cada combinação de critério e seta envia o `sortBy` e o `sortOrder` da tabela da seção 4.4.
- [ ] O número do botão do painel de filtros é o `totalItems` da listagem consultada com os filtros escolhidos.
- [ ] O selo "Rascunho salvo" aparece quando o colaborador sai de um campo preenchido, e não aparece com o formulário vazio.
- [ ] Todas as etapas de um cadastro mostram o mesmo tempo estimado.
- [ ] Nos cadastros, "Cancelar" sai sem pedir confirmação, e, ao abrir de novo o mesmo cadastro em até 7 dias, o formulário vazio mostra o aviso "Continuar de onde parou?"; aceitar o aviso restaura os campos preenchidos e a foto escolhida.
- [ ] Preencher um campo do formulário vazio, sem aceitar o aviso, descarta o rascunho anterior.
- [ ] Um rascunho com mais de 7 dias não é oferecido e é apagado do aparelho.
- [ ] A busca de propriedades encontra por CNPJ com ou sem máscara e por nome sem diferenciar maiúsculas nem acentos.
- [ ] Cada lista apresenta os estados vazio, nenhum resultado e erro de carregamento conforme os frames 01.2 a 01.4.
- [ ] O cadastro de propriedade não é enviado sem tipo, nome, CNPJ, CEP, UF, cidade, logradouro e responsável, não tem campo de situação, e a propriedade cadastrada fica "Ativa".
- [ ] O cadastro de setor não é enviado sem nome ou sem tipo, e não tem etapa de cargos.
- [ ] O cadastro de cargo não tem setor e não é enviado sem ao menos um perfil.
- [ ] As edições de setor e de cargo não alteram cargos do setor, perfis do cargo nem cargo superior, mantidos no menu Vínculos.
- [ ] O cadastro de propriedade envia a foto ao Serviço de Arquivos antes de salvar.
- [ ] O cadastro com CNPJ já existente mostra a mensagem de duplicidade no campo CNPJ.
- [ ] O tipo de uma propriedade cadastrada não pode ser alterado na edição.
- [ ] Na edição, a situação aparece só para leitura e não é enviada.
- [ ] Uma edição de propriedade ou de setor sobre versão desatualizada recebe HTTP 412, recarrega o registro e não sobrescreve a alteração de outra pessoa.
- [ ] A inativação de propriedade pede confirmação e, quando bloqueada por usuários vinculados ou convites pendentes, mostra a quantidade.
- [ ] Os setores da propriedade são somente leitura, e a alteração dos setores do tipo avisa que vale para todas as propriedades do tipo.
- [ ] A alteração dos setores do tipo exige ao menos um setor marcado.
- [ ] Uma retirada de setor bloqueada mostra as propriedades que impediram a retirada.
- [ ] O cadastro de setor com nome já existente, mesmo com outra combinação de maiúsculas ou acentos, mostra mensagem de duplicidade.
- [ ] O relatório de setores respeita os filtros aplicados e é baixado sem token em URL.
- [ ] Nenhum cadastro pede código, e nenhuma tela mostra o código interno da propriedade, do setor ou do cargo.
- [ ] Nenhuma tela oferece exclusão de propriedade, setor ou cargo.
- [ ] Com o Serviço de Arquivos indisponível, a propriedade aparece sem foto; com o Serviço de Usuários indisponível, as contagens não aparecem e a tela continua funcionando.
- [ ] A situação é identificável por texto, e não apenas por cor.
- [ ] O detalhe de uma propriedade, de um setor e de um cargo inativos oferece a ação de reativar no lugar da de inativar, somente para quem tem a permissão.
- [ ] A reativação pede confirmação, e o texto da confirmação informa que os vínculos anteriores não são restaurados.
- [ ] Depois da reativação, a situação aparece como "Ativa" na propriedade e "Ativo" no setor e no cargo, e o item aparece como ativo na lista.
- [ ] A reativação de propriedade não é enviada sem um responsável escolhido, e a propriedade reativada aparece "Ativa", com o responsável escolhido.
- [ ] Depois da reativação, a propriedade não recupera os responsáveis anteriores, usuários nem convites, o setor continua sem presença, e o cargo não recupera ocupantes.
- [ ] Reativar uma propriedade que não está inativa, um setor ativo ou um cargo ativo não altera nada e recarrega a situação atual.
- [ ] A reativação de propriedade e de setor sobre versão desatualizada recebe HTTP 412 e segue o conflito de edição concorrente.
- [ ] No cadastro e na edição da propriedade, um CEP encontrado preenche Estado, Cidade, Logradouro e Bairro, bloqueados, e deixa Número e Complemento editáveis.
- [ ] Um CEP não encontrado, ou a consulta sem resposta, deixa Estado, Cidade, Logradouro, Número, Complemento e Bairro vazios e editáveis, e não bloqueia o cadastro.
- [ ] O cadastro com Logradouro "Avenida Central", Número "120", sem Complemento e com Bairro "Centro" envia `addressLine` igual a "Avenida Central, 120 — Centro".
- [ ] Um CEP em formato inválido mostra a mensagem de CEP inválido sem consultar o endereço.
- [ ] Na edição da propriedade, abrir a seção Endereço não substitui o endereço gravado.
- [ ] No cadastro, com o Nome da propriedade vazio, um CNPJ encontrado preenche o nome, que continua editável.
- [ ] Com o Nome da propriedade já digitado, a resposta da consulta por CNPJ não o substitui.
- [ ] A consulta por CNPJ não preenche nenhum campo da etapa Endereço.
- [ ] Com `COMPANY_NOT_FOUND` ou a consulta sem resposta, o cadastro continua com preenchimento manual, sem bloqueio.
- [ ] O painel de filtros da lista de setores oferece "Tipo de propriedade" (Hotel ou Sede), e não "Propriedade", e o relatório exportado respeita esse filtro.
- [ ] Nenhuma tela de setor oferece a tela de relatório SET 05 nem a escolha de cargos no cadastro ou na edição.
- [ ] O detalhe da propriedade, do setor e do cargo mostra as 5 alterações mais recentes a quem tem `structures.history.read`, e não mostra o histórico a quem não tem.
- [ ] O histórico completo mostra as alterações da mais recente para a mais antiga e filtra por período e por tipo de ação.
- [ ] Em "Ver alterações", o colaborador vê os campos alterados pela outra pessoa, com o valor de quando abriu a edição e o atual, e pode descartar as próprias mudanças ou revisá-las sobre a versão atual, com os campos em conflito destacados.

## 13. Referências

- [TASK-UX-011 — Especificar as telas de Estrutura Organizacional do MVP](../../09-tasks/ux-ui/task-ux-011-especificar-telas-de-estrutura-organizacional.md), origem desta especificação;
- [TASK-ORG-006 — Ajustar o aplicativo às decisões de Estrutura Organizacional](../../09-tasks/frontend/task-org-006-ajustes-do-aplicativo-de-estrutura.md), foto, presença, `ETag` e relatório;
- [TASK-ORG-012 — Implementar as telas de propriedades](../../09-tasks/frontend/task-org-012-telas-de-propriedades.md) e [TASK-ORG-013 — Implementar as telas de setores e cargos](../../09-tasks/frontend/task-org-013-telas-de-setores-e-cargos.md), desbloqueadas por esta especificação;
- [Conteúdo e Mensagens — Estrutura Organizacional](../conteudo-e-mensagens/mensagens-de-estrutura-organizacional.md), textos das mensagens;
- [TASK-UX-018 — Especificar a reativação e o preenchimento do endereço pelo CEP em Estrutura Organizacional](../../09-tasks/ux-ui/task-ux-018-especificar-reativacao-e-preenchimento-por-cep-em-estrutura.md), origem das seções 5.2.1, 5.8, 6.7 e 7.6;
- [TASK-DOC-047 — Registrar no contrato a reativação de setor e de propriedade](../../09-tasks/documentacao/task-doc-047-registrar-reativacao-de-setor-e-propriedade-no-contrato.md) e [TASK-ORG-024 — Reativar cargo, setor e propriedade no aplicativo](../../09-tasks/frontend/task-org-024-reativar-cargo-setor-e-propriedade-no-aplicativo.md), contrato e implementação da reativação;
- [ADR-027 — Consulta de endereço por CEP com ViaCEP](../../02-arquitetura/adrs/ADR-027-consulta-de-endereco-por-cep-com-viacep.md) e [Especificação de UX/UI — Usuários](especificacao-de-ux-ui-usuarios.md), consulta do CEP;
- [TASK-DOC-056 — Registrar os padrões transversais das telas revisadas](../../09-tasks/documentacao/task-doc-056-padroes-transversais-das-telas-revisadas.md), origem das seções 4.4 e 4.5;
- [TASK-DOC-061 — Definir o nome sugerido pelo CNPJ](../../09-tasks/documentacao/task-doc-061-nome-sugerido-pelo-cnpj.md) e [ADR-033 — Consulta de empresa por CNPJ com a BrasilAPI](../../02-arquitetura/adrs/ADR-033-consulta-de-empresa-por-cnpj-com-brasilapi.md), origem da seção 5.2.2;
- [TASK-DOC-067 — Definir o filtro por propriedade, os cargos no cadastro e o relatório de setores](../../09-tasks/documentacao/task-doc-067-setores-filtro-por-propriedade-cargos-e-relatorio.md), origem das decisões de 2026-11-09 nas seções 6.1, 6.2, 6.4 e 6.6;
- [TASK-DOC-064 — Definir o histórico e o "Ver alterações" da Estrutura Organizacional](../../09-tasks/documentacao/task-doc-064-historico-e-ver-alteracoes.md), origem das seções 4.3 (Ver alterações) e 4.6;
- [Referências do Figma](../figma/referencias-do-figma.md), [Inventário de wireframes](../figma/inventario-de-wireframes.md) e [Design System do SURA](../design-system/design-system-do-sura.md);
- [Wireframe — MODULO DE GESTÃO DE USUARIOS E ESTRUTURA ORGANIZACIONAL](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2013-2209).
