# Especificação da funcionalidade: Usuários — lista, convite, detalhe e inativação

**Branch da spec**: `feat/SPEC-015-usuarios-lista-convite-e-detalhe`

**Tarefa no Suricato**: SPEC-015 — Usuários: lista, convite, detalhe e inativação

**Criada em**: 2026-11-23

**Entrada**: descrição de quem pediu: "Usuários: lista, convite, detalhe e inativação. Use como base as Tasks TASK-USER-023, TASK-USER-024, TASK-USER-026, TASK-USER-028 (docs/09-tasks/), a referência FEAT-USER-004, 006, 008 e 012 e as decisões já registradas no acervo. Descreva só o que ainda falta fazer, sem repetir o que já está entregue."

## Referências do acervo

O que já existe e **não é repetido aqui**: as telas de Usuários do aplicativo entregues pela [TASK-USER-008](../../docs/09-tasks/frontend/task-user-008-telas-de-usuarios.md) (convite, convites pendentes, lista com busca e filtros, detalhe e inativação), o tratamento do cargo sem perfil no convite ([TASK-USER-019](../../docs/09-tasks/frontend/task-user-019-tratar-cargo-sem-perfil-no-convite.md)) e a transferência ([TASK-USER-018](../../docs/09-tasks/frontend/task-user-018-transferir-usuario-no-aplicativo.md)). Esta spec descreve **só o que muda** para as telas ficarem iguais aos frames da página da spec no Figma (ver "Telas e frames do Figma") e conforme as decisões posteriores do acervo. Convites pendentes (TASK-USER-025), edição (TASK-USER-027) e autocadastro (TASK-USER-029) ficam fora.

- Feature Specs: [FEAT-USER-004](../../docs/03-modulos/usuarios/features/feat-user-004-consulta-e-edicao-de-usuarios.md), [FEAT-USER-006](../../docs/03-modulos/usuarios/features/feat-user-006-inativacao-de-usuario.md), [FEAT-USER-008](../../docs/03-modulos/usuarios/features/feat-user-008-busca-de-usuarios-e-perfis.md), [FEAT-USER-012](../../docs/03-modulos/usuarios/features/feat-user-012-convite-de-funcionario.md); também [FEAT-USER-013](../../docs/03-modulos/usuarios/features/feat-user-013-autocadastro-no-primeiro-acesso.md) e [FEAT-USER-015](../../docs/03-modulos/usuarios/features/feat-user-015-reativacao-de-usuario.md), citadas pelas Tasks e pelas decisões abaixo.
- Regras: `RN-ORG-167` e `RN-ORG-168` (inativos ocultos por padrão), `RN-ORG-113` (gestor derivado), `RN-USER-82` a `RN-USER-85` (inativação e último responsável), `RN-AUTH-02` (e-mail único), nas [Regras de negócio](../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md), seção `RN-USER`.
- Decisões e ADRs: [ADR-034](../../docs/02-arquitetura/adrs/ADR-034-edicao-de-usuario-por-terceiros-e-reativacao-no-mvp.md) (DOC-072: sem edição de outro usuário; CPF mascarado sem `users.personalData.read`, ampliado para o e-mail e o telefone pela DEC-072 q5; reativação no MVP), [ADR-016](../../docs/02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md), [ADR-026](../../docs/02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md), [ADR-007](../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), [ADR-019](../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md); DOC-056 (padrões das telas revisadas), DOC-057 e DEC-012 (filtro de situação e "Convite pendente"); DEC-072 q1 a q6 (inativação com o bloco "Novo principal", recusas sem frame, frames do usuário inativo, cargos do setor no convite, dados pessoais mascarados e filtro "Todos").
- Comportamento, textos e estados atuais: [Especificação de UX/UI — Usuários](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md), seções 4, 5, 9, 10, 11 e 14.
- Contrato: [Contrato OpenAPI de Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml), operações `listUsers`, `getUser`, `inviteUser` e `inactivateUser`. Esta spec muda o contrato em `listUsers` (situação "Convite pendente" numa só consulta e busca só no nome sem `users.personalData.read`), em `getUser` e na resposta de `inactivateUser` (CPF, e-mail e telefone mascarados, FR-026 e ADR-055); o detalhe está no plano.
- Tasks substituídas por esta spec: [TASK-USER-023](../../docs/09-tasks/frontend/task-user-023-atualizar-a-lista-de-usuarios.md), [TASK-USER-024](../../docs/09-tasks/frontend/task-user-024-atualizar-o-convite-de-colaborador.md), [TASK-USER-026](../../docs/09-tasks/frontend/task-user-026-atualizar-o-detalhe-do-usuario.md) e [TASK-USER-028](../../docs/09-tasks/frontend/task-user-028-atualizar-a-inativacao-do-usuario.md).

## Esclarecimentos

### Sessão 2026-12-04

- Q: Os textos da inativação podem prometer "dá para reativar depois", e a 015 inclui a ação de reativar? → A: os textos ficam, porque a reativação está no MVP (DOC-072 q4, ADR-034); a ação e o fluxo de reativar são da SPEC-016, e a 015 não oferece ação de reativar.
- Q: Como aparece o card de quem está em "Convite pendente" ou "Cadastro pendente" e ainda não tem nome, e a busca o encontra? → A: o card mostra o e-mail no lugar do nome, com cargo, setor, propriedade e a situação; a busca por e-mail encontra a pessoa.
- Q: Qual o formato do CPF mascarado e quem aplica a máscara? → A: o Serviço de Usuários devolve o CPF já mascarado, no formato `***.456.789-**`, a quem não tem `users.personalData.read`; o CPF completo nunca chega ao aparelho. Decisão de mão única que cabe ao Eduardo Kipper (DOC-072): registrada como proposta, a confirmar por ele na aba Decisões antes do plano. *(Confirmada no item 4 do [ADR-055 — Mascaramento de dados pessoais em Usuários](../../docs/02-arquitetura/adrs/ADR-055-mascaramento-de-dados-pessoais-em-usuarios.md).)*

### Sessão 2026-12-09

- Q: A inativação da SPEC-015 incorpora o bloco "Novo principal" da SPEC-013? → A: Sim. A inativação (USR 15.44 a 15.55) incorpora o bloco "Novo principal" (PROP 13.24 a 13.26): um bloco por propriedade, só depois do primeiro envio, e o bloqueio pelo último responsável. A tabela de telas da SPEC-013 passa a apontar a inativação para a SPEC-015, numa alteração feita fora desta spec (DEC-072 q1, Bee, 2026-12-09).
- Q: Como aparecem as recusas da inativação que não têm frame? → A: No padrão do bloqueio do USR 15.50, com **Entendi**, e os textos "Não é possível inativar o único administrador." (`USER_ADMIN_MINIMUM`) e "Você só pode inativar quem tem cargo abaixo do seu." (trava de cargo) (DEC-072 q2, Bee, 2026-12-09).
- Q: O detalhe do usuário inativo e o aviso de e-mail inativo no convite viram um frame só cada um, com o botão da SPEC-016? E o detalhe do inativo mostra do vínculo e do motivo só o que o contrato devolve? → A: Sim, as duas. O USR 15.38 e o USR 15.30 são os frames únicos, com o botão da SPEC-016 só para quem tem `users.users.reactivate`; do vínculo e do motivo, o detalhe do inativo mostra só o que o contrato devolve. Se o Tech Lead incluir no contrato o que o frame mostra a mais, o frame fica como está (DEC-072 q3, Bee, 2026-12-09).
- Q: A escolha do cargo no convite oferece só os cargos ativos do setor escolhido? → A: Sim, como no USR 15.20 (DEC-072 q4, Bee, 2026-12-09).
- Q: O e-mail e o telefone também aparecem mascarados para quem não tem a permissão de dados pessoais, como no USR 15.37? → A: Sim, porque também são dados pessoais. A DOC-072 q3 e o FR-026 passam a cobrir o CPF, o e-mail e o telefone, e o Tech Lead registra a regra num ADR de LGPD (DEC-072 q5, Bee, 2026-12-09). *(Registrada no [ADR-055 — Mascaramento de dados pessoais em Usuários](../../docs/02-arquitetura/adrs/ADR-055-mascaramento-de-dados-pessoais-em-usuarios.md), com os formatos do FR-026 e a busca só por nome sem a permissão.)*
- Q: O que o filtro de situação "Todos" mostra? → A: Tudo menos os inativos, incluindo convite cancelado e usuário bloqueado, como na proposta técnica do Tech Lead de 2026-12-09 (DEC-072 q6, Bee, 2026-12-09).

## Dependências entre specs

Specs sem merge na `dev` que este `spec.md` declara como dependência:

- SPEC-016 — Edição e reativação de usuário: o botão **Reativar usuário** nos frames únicos USR 15.30 e USR 15.38, só para quem tem `users.users.reactivate` (FR-022; DEC-072 q3) (confirmar na trilha de specs).

## Telas e frames do Figma

Frames da página SPEC 015 — USUÁRIOS — LISTA, CONVITE E DETALHE, seção Mobile, do arquivo WIREFRAME ([página](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3139-4590)). Os frames trazem os textos e os estados de cada tela; esta spec não copia propriedades visuais. O comportamento de cada estado está nas tabelas de estados das histórias.

| Tela | Frames | Estados que se aplicam | Depende de |
| --- | --- | --- | --- |
| Lista de usuários | [USR 15.01 · Preenchida](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3139-4593), [USR 15.02 · Busca por e-mail (convite pendente)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3139-4783), [USR 15.03 · Filtrada (Inativo)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3139-4860), [USR 15.04 · Leitura sem convite](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3139-4971), [USR 15.05 · Mostrar mais carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3139-5135) | Inicial, preenchido, carregamento (mais itens), sem permissão de convite | — |
| Filtros | [USR 15.06 · Painel aberto](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3139-5264), [USR 15.07 · Filtros preenchidos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3139-5430), [USR 15.08 · Período inválido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3139-5594), [USR 15.09 · Filtros aplicados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3139-5772) | Inicial, preenchido, erro | — |
| Lista — estados | [USR 15.10 · Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3139-5879), [USR 15.11 · Vazio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3139-5968), [USR 15.12 · Nenhum resultado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3139-6033), [USR 15.13 · Erro de carregamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3139-6100), [USR 15.14 · Erro ao carregar mais](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3139-6165), [USR 15.15 · Sem conexão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3139-6298), [USR 15.16 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3139-6363) | Carregamento, vazio, nenhum resultado, erro, offline, sem permissão | — |
| Convite | [USR 15.17 · Inicial](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3140-5394), [USR 15.18 · Preenchido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3140-5492), [USR 15.19 · Campos travados pelo escopo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3140-5592), [USR 15.20 · Escolher cargo do setor](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3140-5698), [USR 15.21 · Descartar alterações](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3140-5812), [USR 15.22 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3140-5824) | Inicial, preenchido, campos travados, confirmação, sem permissão | — |
| Convite — validação | [USR 15.23 · Mensagens de validação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3140-5865), [USR 15.24 · Propriedade não escolhida](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3140-5975), [USR 15.25 · Data fora do intervalo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3140-6077), [USR 15.26 · Setor não ativo na propriedade](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3140-6179), [USR 15.27 · Cargo de outro setor](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3140-6281), [USR 15.28 · E-mail já cadastrado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3140-6383), [USR 15.29 · E-mail com convite pendente](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3140-6485), [USR 15.30 · E-mail de usuário inativo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3140-6588) | Erro | SPEC-016 (confirmar na trilha) |
| Convite — envio e resultado | [USR 15.31 · Confirmar data de admissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3140-6705), [USR 15.32 · Enviando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3140-6710), [USR 15.33 · Convite enviado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3140-6810), [USR 15.34 · Falha no envio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3140-6882), [USR 15.35 · Sem conexão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3140-6986) | Confirmação, carregamento, sucesso, erro, indisponível, offline | — |
| Detalhe do usuário | [USR 15.36 · Preenchido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3141-6109), [USR 15.37 · Sem permissão de dados pessoais](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3141-6216), [USR 15.38 · Usuário inativo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3141-6318), [USR 15.39 · Só consulta](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3141-6393) | Preenchido, sem permissão (dados pessoais; inativar e transferir), usuário inativo | SPEC-016 (confirmar na trilha) |
| Detalhe — estados | [USR 15.40 · Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3141-6477), [USR 15.41 · Erro de carregamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3141-6535), [USR 15.42 · Não encontrado ou sem acesso](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3141-6587), [USR 15.43 · Sem conexão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3141-6639) | Carregamento, erro, indisponível, não encontrado ou sem acesso, offline | — |
| Inativar usuário | [USR 15.44 · Inicial](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3141-6691), [USR 15.45 · Motivo preenchido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3141-6768), [USR 15.46 · Motivo ausente](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3141-6841), [USR 15.47 · Confirmação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3141-6932), [USR 15.48 · Enviando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3141-6937), [USR 15.49 · Inativado com sucesso](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3141-7021) | Inicial, preenchido, erro de validação, confirmação, carregamento, sucesso | — |
| Inativar — estados | [USR 15.50 · Último responsável](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3141-7033), [USR 15.51 · Indisponibilidade](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3141-7052), [USR 15.52 · Usuário já inativo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3141-7064), [USR 15.53 · Descartar alterações](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3141-7083), [USR 15.54 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3141-7095), [USR 15.55 · Sem conexão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3141-7106), [USR 15.58](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3343-6942) (único administrador), [USR 15.59](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3343-6949) (trava de cargo) | Erro (bloqueio), indisponível, confirmação, sem permissão, offline | — |
| Inativar — novo principal (da SPEC-013) | [USR 15.56](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3343-6690) e [USR 15.57](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3343-6796) (bloco "Novo principal"), e PROP 13.24 a PROP 13.26, da página da SPEC-013 (DEC-072 q1) | Preenchido, erro (bloqueio pelo último responsável) | — |

O aviso 'Rascunho salvo' (SPEC-014) foi ocultado dos frames de entrega desta spec (USR 15.18 a 15.20, 15.23 a 15.30, 15.32, 15.34 e 15.35), conforme as Regras para telas do SURA (E2). Não implementar.

> **Frames únicos:** o USR 15.38 (detalhe do usuário inativo) e o USR 15.30 (e-mail de usuário inativo no convite) são o frame único de cada tela, com o botão de reativar da SPEC-016 só para quem tem `users.users.reactivate` (DEC-072 q3).

> **Divergência resolvida (ADR-055):** o USR 15.37 mostrava o e-mail como `ma***@redeandrade.com.br`; o frame passou a mostrar `m***@redeandrade.com.br`, com um caractere, como no FR-026. O CPF (`***.456.789-**`) e o celular (`(41) *****-4321`) já seguiam o FR-026; o frame não mostra telefone fixo.

> **Recusas da inativação:** o único administrador (`USER_ADMIN_MINIMUM`, USR 15.58) e a trava de cargo (USR 15.59) seguem o padrão do bloqueio do USR 15.50, com **Entendi** e os textos do FR-028 (DEC-072 q2).

## Cenários de usuário e testes *(obrigatório)*

### História de usuário 1 - Encontrar usuários na lista revisada (Prioridade: P1)

O colaborador com permissão de consulta abre "Usuários", vê quantos usuários existem, busca por nome (e por e-mail, com a permissão de dados pessoais), ordena, filtra por situação, propriedade, setor, cargo e data de cadastro e carrega mais resultados com "Mostrar mais". A lista sempre respeita o escopo da permissão e esconde os inativos, salvo com o filtro de situação.

**Por que esta prioridade**: é a porta de entrada do módulo; o detalhe, o convite e a inativação partem dela.

**Teste independente**: com um conjunto de usuários de várias situações, abrir a lista, buscar, filtrar e carregar mais, e conferir cada estado contra os frames USR 15.01 a 15.16.

**Cenários de aceite**:

1. **Dado** um colaborador com permissão de consulta, **quando** abre a lista, **então** vê o título "Usuários", a busca, o botão **Filtros**, a quantidade de usuários, o controle **Ordenar**, um card por usuário (iniciais, nome, "Cargo · Setor", situação em texto e propriedade) e o botão fixo **Convidar colaborador** no rodapé, como em USR 15.01.
2. **Dado** mais usuários do que a primeira página, **quando** o colaborador toca em **Mostrar mais**, **então** a lista acrescenta os próximos 10 e a contagem acumulada ("Mostrando N de total") é atualizada (USR 15.05; se falhar, USR 15.14).
3. **Dado** o painel de filtros aberto, **quando** o colaborador escolhe situação (Todos, Ativo, Inativo, Convite pendente, Cadastro pendente), propriedade, setor, cargo e período "De"/"Até" e aplica, **então** a lista mostra só o que atende a todos os filtros, e o painel mostra os filtros preenchidos como em USR 15.06 e 15.07; a lista mostra os filtros aplicados (USR 15.09).
4. **Dado** uma data inicial posterior à final, **quando** o colaborador tenta aplicar, **então** o painel mostra "A data inicial não pode ser depois da final" (USR 15.08) e a lista não é filtrada.
5. **Dado** a situação "Todos", **quando** a lista é carregada, **então** aparecem os usuários de todas as situações, inclusive convite cancelado e bloqueado, e nenhum inativo (DEC-072 q6); com a situação "Inativo", só inativos aparecem (USR 15.03).
6. **Dado** um usuário fora do escopo do colaborador, **quando** qualquer busca ou filtro é feito, **então** esse usuário nunca aparece.
7. **Dado** cada situação de tela (carregando, vazio, nenhum resultado, erro de carregamento, sem permissão), **quando** ela ocorre, **então** a lista mostra o estado correspondente da tabela "Estados da lista" abaixo, com a ação indicada.
8. **Dado** um colaborador sem `users.personalData.read`, **quando** busca por um trecho do e-mail de outro usuário, **então** a busca considera só o nome, e o usuário não aparece por causa do e-mail; com a permissão, a busca encontra pelo nome e pelo e-mail (FR-001, ADR-055, item 5).

**Estados da lista** (frames em "Telas e frames do Figma"):

| Estado | Comportamento | Ação |
| --- | --- | --- |
| Inicial / preenchido | Cards, contagem, **Ordenar**, **Mostrar mais** e barra fixa | **Convidar colaborador** (só com permissão de convite) |
| Carregamento | Cards em esqueleto; busca e **Convidar colaborador** continuam visíveis | — |
| Vazio (nenhum usuário cadastrado) | Mensagem de vazio dentro do bloco | **Convidar colaborador** |
| Nenhum resultado | Mensagem de nenhum usuário para a busca ou os filtros | **Limpar busca** |
| Erro | Mensagem de que não foi possível carregar | **Tentar novamente** |
| Sem permissão | Título e subtítulo mantidos; lista e busca ocultas; texto sem o nome técnico da permissão | **Voltar ao início** |
| Filtros inválidos | Erro de período no painel; nada é filtrado | Corrigir as datas |
| Erro ao carregar mais | Os cards já carregados ficam, com a mensagem abaixo deles | **Tentar novamente** |
| Offline | A lista informa a falta de conexão ("Sem internet") e permite repetir | **Tentar novamente** |

Componentes do Design System, pelo nome: Navbar: Top, Input, Dropdown, Card, Badge & Chip, Avatar, Button, Alert, Loader (ver a seção 15 da Especificação de UX/UI — Usuários).

---

### História de usuário 2 - Enviar o convite com o formulário revisado (Prioridade: P1)

O colaborador com permissão de convite preenche o formulário de etapa única (e-mail, propriedade, setor, cargo e data de admissão), com os campos que o escopo fixa já preenchidos e travados, e recebe uma resposta clara para cada resultado possível do envio.

**Por que esta prioridade**: é a forma de entrada de novos funcionários no SURA.

**Teste independente**: percorrer o formulário com dados válidos e com cada tipo de erro, e conferir cada estado contra os frames USR 15.17 a 15.35.

**Cenários de aceite**:

1. **Dado** o formulário "Dados do convite" em etapa única, **quando** o colaborador o abre, **então** vê os cinco campos e os botões, como em USR 15.17 e 15.18.
2. **Dado** um escopo que fixa propriedade (e, se for o caso, setor), **quando** o formulário abre, **então** esses campos aparecem preenchidos, sem edição, com o aviso "Alguns campos não podem ser mudados" (USR 15.19).
3. **Dado** um setor escolhido, **quando** o colaborador abre a escolha do cargo, **então** só os cargos ativos desse setor são oferecidos (USR 15.20, DEC-072 q4).
4. **Dado** e-mail inválido, campo obrigatório ausente, propriedade não escolhida, data fora de 01/01/2000 até hoje, setor não ativo na propriedade ou cargo de outro setor, **quando** o colaborador tenta enviar, **então** o convite não é enviado e o erro aparece junto ao campo, como em USR 15.23 a 15.27.
5. **Dado** uma data de admissão com ano diferente do atual, **quando** o colaborador envia, **então** o aviso de confirmação (USR 15.31) aparece e o convite só segue com **Confirmar e enviar**; **Revisar data** volta a editar a data sem enviar.
6. **Dado** um e-mail já cadastrado (ativo, cadastro pendente), com convite pendente ou de usuário inativo, **quando** o colaborador envia, **então** o convite não é enviado e a mensagem de USR 15.28, 15.29 (com o link "Ver convites pendentes") ou 15.30 aparece, mantendo os dados preenchidos; no USR 15.30, o botão de reativar da SPEC-016 aparece só para quem tem `users.users.reactivate` (DEC-072 q3).
7. **Dado** um envio em andamento, **quando** o colaborador aguarda, **então** o botão mostra "Enviando convite…" e a tela fica bloqueada (USR 15.32).
8. **Dado** uma falha no envio, **quando** a resposta chega, **então** o convite não aparece como enviado, os dados são mantidos e **Tentar novamente** repete o envio sem duplicar o convite (USR 15.34; sem conexão, USR 15.35).
9. **Dado** o envio com sucesso, **quando** a resposta chega, **então** a tela mostra o resumo do convite com **Convidar outro colaborador** e **Voltar para usuários** (USR 15.33).
10. **Dado** alterações não salvas, **quando** o colaborador tenta sair do convite, **então** a confirmação de descartar alterações (USR 15.21) aparece.
11. **Dado** um colaborador sem permissão de convite, **quando** tenta convidar (ou o servidor recusa o escopo), **então** vê o aviso de USR 15.22, sem o nome técnico da permissão.

**Estados do convite** (frames em "Telas e frames do Figma"):

| Estado | Comportamento |
| --- | --- |
| Inicial | Formulário com os campos vazios, sem rascunho (DEC-099) |
| Campos travados | Campos fixados pelo escopo preenchidos, sem edição, com aviso |
| Validação | Erro por campo (obrigatório, e-mail, data, propriedade, setor, cargo) e envio bloqueado |
| Confirmação | Aviso de ano da admissão diferente do atual; descartar alterações |
| Enviando | "Enviando convite…", tela bloqueada |
| Sucesso | Resumo do convite e as duas saídas |
| Erro | Falha no envio com **Tentar novamente**, dados mantidos; e-mail já cadastrado, com convite pendente ou de usuário inativo |
| Indisponível / offline | Tratados como a falha no envio; sem conexão, a mensagem diz "Sem internet" |
| Sem permissão | Aviso de USR 15.22 |

Componentes do Design System, pelo nome: Input, Dropdown, Button, Alert, Pop-Up, Loader.

---

### História de usuário 3 - Consultar o detalhe do usuário revisado (Prioridade: P2)

O colaborador abre um usuário da lista e vê o resumo, o vínculo, o contato e, conforme a permissão, os dados pessoais; vê também o bloco de inativação e os estados de carregamento, erro e acesso negado.

**Por que esta prioridade**: é o ponto de partida da inativação e da leitura do cadastro, mas depende da lista.

**Teste independente**: abrir usuários ativo, inativo, com e sem permissão de dados pessoais, inexistente e fora do escopo, e conferir contra os frames USR 15.36 a 15.43.

**Cenários de aceite**:

1. **Dado** um usuário ativo dentro do escopo, **quando** o colaborador abre o detalhe, **então** vê nome, situação, cargo e os dados do usuário (vínculo com propriedade, gestor e setor; contato com e-mail e telefone; dados pessoais), como em USR 15.36, e o bloco "Inativar usuário" no fim da tela com a explicação do efeito.
2. **Dado** o colaborador sem a permissão de dados pessoais, **quando** abre o detalhe de outro usuário, **então** o endereço não aparece e o CPF, o e-mail e o telefone aparecem mascarados nos formatos do FR-026, por exemplo `***.456.789-**`, `m***@redeandrade.com.br` e `(41) *****-4321` (USR 15.37).
3. **Dado** um usuário inativo, **quando** o colaborador abre o detalhe, **então** vê o aviso de acesso bloqueado, sem dados restritos e sem as ações de inativar e transferir, e, do vínculo e do motivo da inativação, só o que o contrato devolve (USR 15.38, DEC-072 q3); o botão de reativar da SPEC-016 aparece só para quem tem `users.users.reactivate`.
4. **Dado** um usuário inexistente ou fora do escopo, **quando** o colaborador abre o detalhe, **então** vê a mesma tela para os dois casos, com **Voltar para usuários** (USR 15.42).
5. **Dado** o carregamento ou a falha dele, **quando** o detalhe é aberto, **então** vê o estado de carregando (USR 15.40) ou o de erro com **Tentar novamente** (USR 15.41; sem conexão, USR 15.43).
6. **Dado** qualquer usuário, **quando** o detalhe é aberto, **então** não há ação de editar os dados de outro usuário (ADR-034), e **Transferir usuário** continua onde a especificação de UX/UI o definiu (USR 15.36).
7. **Dado** o colaborador sem a permissão de dados pessoais, **quando** abre o próprio detalhe, **então** vê o próprio CPF, e-mail e telefone completos (FR-026).

**Estados do detalhe** (frames em "Telas e frames do Figma"):

| Estado | Comportamento |
| --- | --- |
| Inicial / preenchido | Resumo, dados do usuário e bloco de inativação |
| Carregamento | Blocos em esqueleto e texto de carregando |
| Erro | Mensagem e **Tentar novamente** |
| Indisponível | Mesma tela de erro de carregamento |
| Não encontrado / sem acesso | Mensagem única e **Voltar para usuários** |
| Sem permissão (dados pessoais) | Endereço oculto; CPF, e-mail e telefone mascarados (FR-026); subtítulo do bloco ajustado |
| Usuário inativo | Aviso de acesso bloqueado; sem dados restritos; do vínculo e do motivo, só o que o contrato devolve; sem ações de inativar e transferir; botão de reativar da SPEC-016 só com `users.users.reactivate` (DEC-072 q3) |
| Offline | Como o erro de carregamento, com a mensagem "Sem internet" |

Componentes do Design System, pelo nome: Navbar: Top, Card, Badge & Chip, Avatar, Button, Alert, Loader.

---

### História de usuário 4 - Inativar um usuário com motivo (Prioridade: P2)

O colaborador com permissão de inativação informa o motivo, confirma e vê o resultado, ou o bloqueio quando a inativação não pode acontecer. Nada aparece como concluído antes da resposta de sucesso.

**Por que esta prioridade**: é a ação de maior impacto (revoga o acesso na hora), mas é usada com menos frequência que a consulta e o convite.

**Teste independente**: inativar um usuário com sucesso e provocar cada recusa (sem motivo, último responsável, indisponibilidade, já inativo, sem permissão), conferindo contra USR 15.44 a 15.55.

**Cenários de aceite**:

1. **Dado** o detalhe de um usuário ativo, **quando** o colaborador toca em **Inativar usuário**, **então** a tela "Inativar usuário" mostra o resumo do usuário, o campo de motivo em texto livre e a barra fixa com **Cancelar** e **Inativar usuário** (USR 15.44).
2. **Dado** o motivo vazio, **quando** o colaborador tenta avançar, **então** o campo é indicado (USR 15.46) e a inativação não avança nem pede confirmação.
3. **Dado** o motivo preenchido, **quando** o colaborador toca em **Inativar usuário**, **então** o pop-up de atenção pede confirmação com **Sim, inativar usuário** e **Manter ativo** (USR 15.47), e nada é enviado antes disso.
4. **Dado** a confirmação, **quando** o envio está em andamento, **então** o botão mostra o gerúndio da ação e a tela fica bloqueada (USR 15.48).
5. **Dado** a resposta de sucesso, **quando** ela chega, **então** o pop-up de concluído (USR 15.49) aparece com **Voltar para usuários**, e só então a inativação aparece como concluída.
6. **Dado** o último responsável ativo de uma propriedade, **quando** a inativação é pedida, **então** ela é bloqueada, a situação não muda e a tela mostra USR 15.50 (`RN-USER-85`).
7. **Dado** indisponibilidade, **quando** a inativação falha, **então** ela aparece como não concluída (USR 15.51; sem conexão, USR 15.55), o usuário continua ativo e o colaborador pode repetir com segurança.
8. **Dado** um usuário já inativo, **quando** a inativação é pedida, **então** a tela mostra USR 15.52 e nada é alterado.
9. **Dado** o motivo preenchido, **quando** o colaborador tenta sair, **então** a confirmação de descartar alterações (USR 15.53) aparece.
10. **Dado** um colaborador sem permissão de inativar, **quando** tenta a ação, **então** vê o aviso de USR 15.54, sem o nome técnico da permissão.
11. **Dado** um usuário que é responsável principal em propriedades, **quando** o primeiro envio da inativação é feito, **então** a tela mostra o bloco "Novo principal" (PROP 13.24 a 13.26), um por propriedade, e, se ele for o último responsável, o bloqueio do USR 15.50 (DEC-072 q1).
12. **Dado** o único administrador ou um usuário com cargo que não está abaixo do de quem inativa, **quando** a inativação é pedida, **então** ela é recusada no padrão do bloqueio do USR 15.50, com **Entendi** e o texto do FR-028, e nada é alterado (DEC-072 q2).

**Estados da inativação** (frames em "Telas e frames do Figma"):

| Estado | Comportamento |
| --- | --- |
| Inicial | Resumo do usuário, motivo vazio, **Cancelar** e **Inativar usuário** |
| Validação | Motivo ausente indicado no campo |
| Confirmação | Pop-up de atenção; descartar alterações |
| Enviando | Gerúndio no botão, tela bloqueada |
| Sucesso | Pop-up de concluído e **Voltar para usuários** |
| Erro / bloqueio | Último responsável; usuário já inativo; único administrador e trava de cargo, no padrão do USR 15.50, com **Entendi** (DEC-072 q2) |
| Indisponível / offline | Inativação não concluída, com repetição possível; sem conexão, a mensagem diz "Sem internet" |
| Sem permissão | Aviso de USR 15.54 |

Componentes do Design System, pelo nome: Input, Button, Pop-Up, Alert, Loader.

### Casos de borda

- O colaborador perde a conexão durante o envio do convite ou da inativação: a ação não aparece como concluída e pode ser repetida sem duplicar o convite nem a inativação.
- O escopo do colaborador muda entre uma página e outra da lista: o servidor continua limitando o resultado ao escopo.
- O colaborador filtra por "Inativo" e abre um usuário inativo: o detalhe mostra o aviso de acesso bloqueado, sem dados restritos.
- O e-mail é de um convite cancelado: o convite é aceito normalmente, sem mensagem de e-mail em uso (FEAT-USER-012).
- A propriedade é trocada no formulário do convite: setor e cargo escolhidos são limpos (seção 5.1 da Especificação de UX/UI).
- O usuário é inativado enquanto outro colaborador está com o detalhe aberto: a nova tentativa de inativar mostra "já inativo" e não altera nada.

## Requisitos *(obrigatório)*

Os códigos FR valem só dentro desta spec; regras e requisitos do acervo são citados pelo identificador.

### Requisitos funcionais

**Lista**

- **FR-001**: A lista DEVE mostrar a busca por nome e, para quem tem `users.personalData.read`, também por e-mail; sem a permissão, a busca DEVE procurar só no nome, para que buscas sucessivas não revelem o e-mail de ninguém (ADR-055, item 5). O campo diz "Buscar por nome ou e-mail" para quem tem a permissão e "Buscar por nome" para quem não tem (DEC-105 q2). O botão **Convites pendentes** fica abaixo da busca, só para quem tem permissão de convite (DEC-105 q3). A lista DEVE mostrar também o botão **Filtros**, a quantidade de usuários, o controle **Ordenar** e um card por usuário com iniciais, nome, cargo, setor, situação em texto e propriedade (USR 15.01).
- **FR-002**: A lista DEVE carregar 10 usuários por vez, com **Mostrar mais** e a contagem acumulada, conforme DOC-056 (USR 15.01, 15.05 e 15.14).
- **FR-003**: O painel de filtros DEVE oferecer situação (Todos, Ativo, Inativo, Convite pendente, Cadastro pendente), propriedade, setor, cargo e data de cadastro (De e Até), e mostrar os filtros preenchidos (USR 15.06, 15.07 e 15.09); "Convite pendente" junta convidado e convite expirado (DEC-012).
- **FR-004**: A lista DEVE ocultar os inativos, exceto com o filtro de situação "Inativo" (`RN-ORG-167` e `RN-ORG-168`); com "Todos", DEVE mostrar todas as outras situações, inclusive convite cancelado e bloqueado (DEC-072 q6), e DEVE mostrar só usuários dentro do escopo da permissão.
- **FR-005**: O sistema DEVE recusar o período com data inicial posterior à final, mostrando "A data inicial não pode ser depois da final" e sem filtrar (USR 15.08).
- **FR-006**: A lista DEVE mostrar o botão fixo **Convidar colaborador** só a quem tem permissão de convite, e os estados de carregando, vazio, nenhum resultado, erro e sem permissão com as ações da tabela da história 1 (USR 15.04 e 15.10 a 15.16).

**Convite**

- **FR-007**: O formulário DEVE ter etapa única com e-mail, propriedade, setor, cargo e data de admissão, e DEVE mostrar travados e preenchidos os campos fixados pelo escopo, com o aviso "Alguns campos não podem ser mudados" (USR 15.17 a 15.19). A escolha do cargo DEVE oferecer só os cargos ativos do setor escolhido (USR 15.20, DEC-072 q4).
- **FR-008**: O convite NÃO DEVE ser enviado, e o erro DEVE aparecer junto ao campo, quando faltar campo, o e-mail for inválido, a propriedade não for escolhida, a data estiver fora de 01/01/2000 até hoje, o setor não estiver ativo na propriedade ou o cargo for de outro setor (USR 15.23 a 15.27).
- **FR-009**: O sistema DEVE exigir a confirmação da data de admissão quando o ano for diferente do atual, com **Confirmar e enviar** e **Revisar data** (USR 15.31).
- **FR-010**: O sistema DEVE recusar e-mail já cadastrado, com convite pendente (com o link para os convites pendentes) ou de usuário inativo, com a mensagem do frame correspondente, mantendo os dados (USR 15.28, 15.29 e 15.30).
- **FR-011**: O envio DEVE mostrar "Enviando convite…"; só depois do sucesso DEVE mostrar o resumo com **Convidar outro colaborador** e **Voltar para usuários**; na falha DEVE manter os dados e oferecer **Tentar novamente** sem duplicar o convite (USR 15.32 a 15.35).
- **FR-012**: Sair do convite com alterações não salvas DEVE pedir a confirmação de descartar (USR 15.21, DEC-105 q1); a falta de permissão DEVE mostrar o aviso de USR 15.22, sem o nome técnico da permissão.

**Detalhe**

- **FR-013**: O detalhe DEVE mostrar nome, situação, cargo, o vínculo (propriedade, gestor e setor), o contato (e-mail e telefone), os dados pessoais conforme a permissão e, no fim, o bloco "Inativar usuário" com a explicação do efeito (USR 15.36).
- **FR-014**: O detalhe NÃO DEVE oferecer a edição dos dados de outro usuário nem o botão "Editar usuário" (ADR-034, DOC-072); o USR 15.36 não tem o botão e mantém **Transferir usuário**.
- **FR-015**: Sem a permissão de dados pessoais, o detalhe DEVE ocultar o endereço e tratar o CPF, o e-mail e o telefone conforme FR-026 (USR 15.37).
- **FR-016**: O detalhe de usuário inativo DEVE mostrar o aviso de acesso bloqueado, sem dados restritos e sem as ações de inativar e transferir, e, do vínculo e do motivo da inativação, só o que o contrato devolve (USR 15.38, DEC-072 q3).
- **FR-017**: O detalhe DEVE mostrar os estados de carregando, erro com **Tentar novamente** e usuário não encontrado ou sem acesso (mesma tela para os dois), com **Voltar para usuários** (USR 15.40 a 15.43).

**Inativação**

- **FR-018**: A tela de inativação DEVE mostrar o resumo do usuário, o motivo em texto livre obrigatório e a barra fixa com **Cancelar** e **Inativar usuário**; sem motivo, DEVE indicar o campo e não avançar (USR 15.44 a 15.46).
- **FR-019**: A inativação DEVE pedir confirmação com **Sim, inativar usuário** e **Manter ativo** antes de enviar, mostrar o envio em andamento e só aparecer como concluída depois da resposta de sucesso, com **Voltar para usuários** (USR 15.47 a 15.49).
- **FR-020**: O sistema DEVE bloquear a inativação do último responsável ativo de uma propriedade, mostrando USR 15.50 (`RN-USER-85`); em indisponibilidade DEVE mostrá-la como não concluída e permitir repetir (USR 15.51 e 15.55); para usuário já inativo DEVE mostrar USR 15.52.
- **FR-027**: A inativação DEVE incorporar o bloco "Novo principal" da SPEC-013 (PROP 13.24 a 13.26): um bloco por propriedade em que o usuário é responsável principal, mostrado só depois do primeiro envio (USR 15.56 e 15.57), e o bloqueio pelo último responsável (USR 15.50, `RN-USER-85`) (DEC-072 q1).
- **FR-028**: As recusas pelo único administrador (USR 15.58) e pela trava de cargo (USR 15.59) DEVEM seguir o padrão do bloqueio do USR 15.50, com **Entendi**: "Não é possível inativar o único administrador." (`USER_ADMIN_MINIMUM`) e "Você só pode inativar quem tem cargo abaixo do seu." (trava de cargo) (DEC-072 q2).
- **FR-021**: Sair da inativação com o motivo preenchido DEVE pedir a confirmação de descartar (USR 15.53); a falta de permissão DEVE mostrar o aviso de USR 15.54, sem o nome técnico da permissão.
- **FR-022**: Os textos que prometem "dá para reativar depois" (detalhe, confirmação e resultado da inativação) e o aviso de e-mail de usuário inativo no convite DEVEM ser mantidos, porque a reativação está no MVP (DOC-072 q4, ADR-034). Os textos da confirmação, do concluído e da indisponibilidade da inativação (USR 15.47, 15.49 e 15.51) NÃO DEVEM ter gênero (DEC-105 q4). Esta spec NÃO DEVE oferecer ação de reativar: o botão, quem reativa, a permissão e as telas são da SPEC-016. O botão aparece nos frames únicos USR 15.38 e USR 15.30, só para quem tem `users.users.reactivate`, e é entregue pela SPEC-016 (DEC-072 q3).

**Transversais**

- **FR-023**: Toda ação (convite, inativação) DEVE aparecer como concluída só depois da resposta de sucesso; em falha, DEVE informar que não foi concluída e permitir repetir.
- **FR-024**: Nenhuma mensagem de falta de permissão DEVE mostrar o nome técnico da permissão.
- **FR-025**: A lista DEVE exibir os usuários nas situações "Convite pendente" e "Cadastro pendente", que ainda não têm nome: o card DEVE mostrar o e-mail no lugar do nome, com as iniciais tiradas do e-mail, o cargo, o setor, a propriedade e a situação, e a busca por e-mail DEVE encontrá-los para quem tem `users.personalData.read`. Sem a permissão, o card mostra o e-mail mascarado (FR-026), e a busca, que procura só no nome, não os encontra (FR-001). Se o contrato da busca já aceita essas situações, e como, fica no plano.
- **FR-026**: A lista e o detalhe DEVEM mostrar o CPF, o e-mail e o telefone de outro usuário mascarados a quem não tem `users.personalData.read`, e completos a quem tem (DOC-072 q3 e DEC-072 q5). A pessoa DEVE ver sempre os próprios dados completos. Os formatos são: CPF `***.456.789-**` (do 4º ao 9º dígito visíveis); e-mail com o primeiro caractere, `***`, `@` e o domínio completo (`a***@exemplo.com`); celular `(41) *****-8888`; fixo `(41) ****-8888` (DDD e os 4 últimos dígitos). A máscara DEVE ser aplicada pelo Serviço de Usuários: o dado completo NÃO DEVE chegar ao aparelho de quem não tem a permissão (Constituição, princípios IV e VIII). Regra e formatos no [ADR-055 — Mascaramento de dados pessoais em Usuários](../../docs/02-arquitetura/adrs/ADR-055-mascaramento-de-dados-pessoais-em-usuarios.md), itens 1, 2 e 4.

### Entidades principais

- **Usuário**: pessoa com acesso ao SURA; tem situação (convidado, convite expirado, convite cancelado, cadastro pendente, ativo, inativo, bloqueado), vínculo oficial (propriedade, setor e cargo), gestor derivado, contato e dados pessoais restritos.
- **Convite**: registro do envio para um e-mail, com propriedade, setor, cargo, data de admissão, quem convidou e a data; prazo de 24 horas para o primeiro acesso.
- **Inativação**: registro do encerramento do acesso, com motivo em texto livre, quem inativou e a data.

## Critérios de sucesso *(obrigatório)*

### Resultados mensuráveis

- **SC-001**: Em 100% dos frames revisados citados nas histórias (USR 15.01 a 15.59), a tela do aplicativo mostra o estado, os textos e as ações do frame, verificado por revisão visual contra o Figma.
- **SC-002**: Um colaborador com permissão de convite envia um convite válido em até 2 minutos, sem erro de preenchimento que não esteja indicado junto ao campo.
- **SC-003**: Nenhum convite, nenhuma inativação e nenhum outro resultado de ação aparece como concluído sem resposta de sucesso, em 100% dos cenários de falha e de indisponibilidade testados.
- **SC-004**: Nenhum usuário fora do escopo e nenhum usuário inativo (fora do filtro de situação) aparece na lista em 100% dos casos testados de busca e filtros.
- **SC-005**: Em 100% dos casos de falta de permissão, a mensagem não mostra o nome técnico da permissão.
- **SC-006**: Um colaborador acha um usuário pelo nome ou por filtros em até 3 interações a partir da lista aberta.

## Premissas

- O aplicativo já tem as telas da TASK-USER-008; esta spec cobre só a revisão das telas e os comportamentos novos descritos acima, sem refazer o que já funciona (por exemplo, o convite com os cinco campos e a confirmação de ano).
- **Divergência resolvida:** o detalhe (USR 15.36) não mostra "Editar usuário" e mantém "Transferir usuário", como pedem a ADR-034 (sem edição de outro usuário) e a Especificação de UX/UI — Usuários (seções 10, 12.1 e 14.2). A TASK-USER-026 previa o botão "Editar usuário"; essa parte não é feita.
- **Textos da confirmação e do resultado da inativação:** a Especificação de UX/UI (de 2026-10-13) traz "Confirmar" e "Cancelar"; o frame USR 15.47 traz **Sim, inativar usuário** e **Manter ativo**. Vale o frame; a Especificação de UX/UI deve ser atualizada no plano.
- O contrato de Usuários muda no PR do plano (Constituição, princípio II): `listUsers` ganha a situação "Convite pendente" numa só consulta, com total exato (DEC-012), e a busca só no nome sem `users.personalData.read`; `listUsers`, `getUser` e a resposta de `inactivateUser` devolvem o CPF, o e-mail e o telefone mascarados (FR-026, ADR-055). O escopo da permissão de convite, para travar os campos e filtrar as opções, vem das permissões e do vínculo do próprio usuário, sem rota nova (plano).
- O convite não tem rascunho nesta spec: "Rascunho salvo" e "Continuar de onde parou?" só voltam depois do merge da SPEC-014, com o parecer do Jurídico (DEC-099 q1).
- Estados que não tinham frame na seção 14.1 da Especificação de UX/UI, como o carregando e o erro do "Mostrar mais" e o controle "Ordenar", estão nos frames USR 15.05, 15.14 e 15.01; se faltar frame para outro estado dessa seção, valem os textos propostos naquela especificação.
- O detalhe do usuário inativo mostra, do vínculo e do motivo da inativação, só o que o contrato devolve; se o Tech Lead incluir no contrato o que o USR 15.38 mostra a mais, o frame fica como está (DEC-072 q3, que resolve a pendência da seção 10 da Especificação de UX/UI).
- A tabela de telas da SPEC-013 passa a apontar a inativação para esta spec (DEC-072 q1); essa alteração é feita na SPEC-013, fora desta spec.
- Convites pendentes (TASK-USER-025), edição (TASK-USER-027), autocadastro (TASK-USER-029), transferência e a reativação em si ficam fora desta spec.
- Depende dos serviços de Usuários e de Estrutura Organizacional já existentes; enquanto algum não responder, valem os mocks gerados do contrato (ADR-021).
