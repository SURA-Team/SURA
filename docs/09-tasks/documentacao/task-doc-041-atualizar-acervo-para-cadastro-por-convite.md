---
tipo: task
status: aprovado
identificador: TASK-DOC-041
execucao: concluida
modulo: usuarios
area: documentacao
atualizado_em: 2026-10-16
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-16
tags:
  - tipo/task
  - status/aprovado
  - modulo/usuarios
  - modulo/autenticacao-e-acessos
  - modulo/estrutura-organizacional
  - modulo/arquivos
  - area/documentacao
  - execucao/concluida
---

# TASK-DOC-041 — Atualizar o acervo para o cadastro de funcionários por convite

## Objetivo

Substituir no acervo o cadastro de usuários conduzido pelo RH por um cadastro por convite. Quem tem a permissão de convidar envia o convite pelo aplicativo. O novo funcionário recebe uma senha temporária, troca a senha no primeiro acesso e completa os próprios dados. O resultado esperado é um acervo sem contradições: as features antigas ficam obsoletas, as novas features e os ADRs ficam criados, e as regras, os contratos, os documentos de UX e as Tasks afetadas ficam atualizados, inclusive nos PRs abertos.

**Prazo:** quinta-feira, 2026-10-08.

## Contexto

Categoria: documentação. Módulos: Usuários (principal), Autenticação e Acessos, Estrutura Organizacional e Arquivos.

### Problema

O fluxo aprovado em 2026-10-03 coloca o RH no centro do cadastro:

1. o gerente envia um pré-cadastro ao RH ([FEAT-USER-001](../../03-modulos/usuarios/features/feat-user-001-pre-cadastro-de-usuario.md));
2. o RH pede os dados ao candidato e faz o cadastro completo, com vínculo e documentos ([FEAT-USER-002](../../03-modulos/usuarios/features/feat-user-002-cadastro-de-usuario-com-documentos.md));
3. o RH ou o Administrador libera o acesso temporário ([FEAT-USER-003](../../03-modulos/usuarios/features/feat-user-003-link-de-acesso.md)).

O RH informou que não quer participar do cadastro dos novos usuários. Além disso, o RH não tem o e-mail pessoal do colaborador, o que já havia motivado a pendência registrada na TASK-DOC-039 (PR #39).

### Solução decidida por Eduardo Kipper em 2026-10-06

| Tema | Decisão |
| --- | --- |
| Papel do RH | O RH deixa de participar do cadastro. Ele passa a ser apenas um perfil configurável, que recebe permissões como transferir ou inativar usuários. Não existem perfis padrão, exceto o `admin` |
| Quem convida | Quem tem a permissão de convite. As travas de propriedade, setor e cargo seguem o **escopo** da permissão. Exemplos: o gerente de hotel tem a propriedade fixa; o gerente de um setor da sede só convida para o próprio setor |
| Dados do convite | Somente e-mail, propriedade, setor, cargo e data de admissão (contratação). Não há aprovação prévia |
| E-mails | Dois e-mails: um com o link de download do aplicativo e outro de primeiro acesso, com uma **senha temporária**. O token (código do ADR-014) continua exclusivo da redefinição de senha |
| Validade e gestão do convite | A senha temporária vale até 1 dia. Quem convidou pode reenviar ou cancelar o convite |
| Primeiro acesso | O aplicativo exige a troca de senha, reutilizando a tela de troca de senha com o painel da política de senha (TASK-AUTH-020/033) |
| Autocadastro obrigatório | Nome\*, Sobrenome\*, CPF\*, Telefone\*, CEP\* com endereço preenchido automaticamente e foto de perfil (opcional). O aplicativo bloqueia o uso até que os campos obrigatórios estejam preenchidos |
| Dados opcionais | Outros dados, como a data de nascimento, são preenchidos depois, no perfil, de forma opcional |
| Validação dos dados | Os dados informados pelo usuário valem direto, sem aprovação |
| Documentos | O usuário pode anexar documentos, mas eles não são obrigatórios para o cadastro |
| CEP | Consulta ao ViaCEP (gratuito e sem chave de acesso), registrada em ADR próprio |
| Foto de perfil | Passa pelo Serviço de Arquivos, com verificação e armazenamento, mas não aparece em pastas nem em listagens de arquivos |
| Situações do usuário | Ciclo convidado → cadastro pendente → ativo, além de convite expirado e convite cancelado. "Convidado" significa que a senha temporária foi enviada e ainda não foi usada (P-01) |
| Edição dos próprios dados | Nome, Sobrenome, CPF e e-mail ficam travados para o próprio usuário depois do autocadastro e só são corrigidos por quem tem a permissão de editar usuários (FEAT-USER-004), com registro no histórico. Telefone, endereço, foto e dados opcionais são editáveis pelo próprio usuário, com registro no histórico. Propriedade, setor e cargo mudam só pela transferência (FEAT-USER-005). Novos dados podem surgir com o tempo (P-02) |
| Data de admissão | Obrigatória no convite. Aceita datas de 01/01/2000, ano em que a empresa passou a existir, até hoje; datas futuras ou anteriores a 2000 são recusadas. Quando o ano informado é diferente do ano atual, o sistema pede uma confirmação antes de aceitar a data. O usuário a vê no próprio perfil, somente para leitura, e não a altera. Só quem tem a permissão de editar usuários (FEAT-USER-004) a corrige, inclusive a do próprio perfil, com registro no histórico. Por enquanto a data é só registrada e não define o início do vínculo (P-10) |
| Permissão de convite | Permissão própria de convite, com escopo de propriedade ou setor, no modelo de autorização do ADR-007 (P-08) |
| Ajustes nos PRs abertos | Feitos nas próprias branches dos PRs #34, #37, #38 e #39, antes do merge (P-07) |
| Entrega de 23/10 | O envio dos e-mails é feito por mock, igual ao link de redefinição já mockado |
| Documentação | Novas features são criadas, e a FEAT-USER-001, a FEAT-USER-002 e a FEAT-USER-003 ficam com `status: obsoleto` |

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch base:** `main`
- **Branches de trabalho:** uma por subtask, indicadas abaixo. Cada subtask tem o próprio pull request, para não sobrecarregar o revisor.
- **PRs abertos afetados:** [#39](https://github.com/SURA-Team/docs-sura/pull/39) (contrato de Usuários), [#38](https://github.com/SURA-Team/docs-sura/pull/38) (contrato de Arquivos), [#37](https://github.com/SURA-Team/docs-sura/pull/37) (contrato de Estrutura e Matriz de permissões) e [#34](https://github.com/SURA-Team/docs-sura/pull/34) (TASK-AUTH-020/033).

### Responsáveis e revisores (P-09)

Decisão de Eduardo Kipper em 2026-10-06. Nas subtasks 041.1 a 041.5, os revisores se alternam entre João, Henrique e Guilherme.

| Subtask | Responsável | Revisor |
| --- | --- | --- |
| 041.1 — ADRs | Eduardo Kipper | João |
| 041.2 — Features | Eduardo Kipper | Henrique |
| 041.3 — Autenticação | Eduardo Kipper | Guilherme |
| 041.4 — Contratos | Eduardo Kipper | João |
| 041.5 — Estrutura Organizacional | Eduardo Kipper | Henrique |
| 041.6 — Referências | Eduardo Kipper | Bianca |
| 041.7 — UX/UI e Tasks | Bianca | Eduardo Kipper |

## O que deve ser feito (escopo)

As subtasks seguem a ordem de dependência. A 041.1 e a 041.2 dão a base para as demais. Da 041.3 à 041.7, as subtasks podem correr em paralelo.

### 041.1 — ADRs do convite e da consulta de CEP

Branch: `docs/task-doc-041-1-adrs-convite-e-cep`

- Criar o **ADR-026 — Convite e credencial temporária** (status `Proposto`). O ADR deve decidir:
  - qual serviço gera a senha temporária e qual envia cada e-mail, considerando que o [ADR-025](../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md) proíbe que o Serviço de Usuários receba senhas;
  - a nova chamada entre o Serviço de Usuários e a Auth API, já que o ADR-025 só prevê consultas e revogação;
  - como a Auth API sinaliza ao aplicativo que a troca de senha é obrigatória;
  - a validade de 1 dia, o uso único da senha temporária e a invalidação da senha anterior no reenvio e no cancelamento;
  - o mock de e-mail no ambiente local, conforme o [ADR-021](../../02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md).
- Registrar no ADR-026 o que ele altera no ADR-025, ou propor a revisão do ADR-025.
- Criar o **ADR-027 — Consulta de endereço por CEP com ViaCEP** (status `Proposto`). O ADR deve decidir:
  - se a consulta parte do aplicativo ou do backend;
  - o comportamento em timeout ou indisponibilidade (preenchimento manual);
  - os limites de uso do serviço gratuito;
  - as alternativas consideradas, como a BrasilAPI.

### 041.2 — Novas features de Usuários e obsolescência das antigas

Branch: `docs/task-doc-041-2-features-de-convite`

- Criar as Feature Specs, usando o [template de Feature Spec](../../../templates/feature-spec.md):
  - **FEAT-USER-012 — Convite de funcionário**: envio com e-mail, propriedade, setor, cargo e data de admissão, travas pelo escopo da permissão, lista de convites pendentes, reenvio, cancelamento e expiração;
  - **FEAT-USER-013 — Autocadastro no primeiro acesso**: campos obrigatórios, bloqueio do aplicativo até a conclusão, CEP automático e foto de perfil;
  - **FEAT-USER-014 — Dados do próprio perfil**: edição dos dados pelo próprio usuário, dados opcionais e anexo opcional de documentos.
- Criar a **FEAT-AUTH-009 — Primeiro acesso com senha temporária** no módulo de Autenticação e Acessos: login com a senha temporária, troca obrigatória com o painel da política de senha e senha temporária expirada.
- Marcar a FEAT-USER-001, a FEAT-USER-002 e a FEAT-USER-003 como `status: obsoleto`, com a tag `status/obsoleto` e um aviso que aponte para as features que as substituem.
- Atualizar o [Overview de Usuários](../../03-modulos/usuarios/README.md): a entidade Pré-cadastro, a lista de funcionalidades, o recorte do MVP e as pendências das linhas 110 e 114.

### 041.3 — Autenticação e Acessos

Branch: `docs/task-doc-041-3-autenticacao-primeiro-acesso` (os ajustes de TASK-AUTH-020/033 vão na branch do PR #34)

- [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md): `RN-AUTH-01`, para que as situações convidado e cadastro pendente permitam o login, e `RN-AUTH-02` (e-mail duplicado no convite).
- [Requisitos funcionais de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/requisitos-funcionais.md): incluir o primeiro acesso e a troca obrigatória, relacionando-os ao `RF-AUTH-24`.
- Contrato OpenAPI de Autenticação: incluir a resposta de login que exige a troca de senha e a troca no primeiro acesso, conforme o ADR-026.
- PR #34: substituir nas Pendências da TASK-AUTH-020 e da TASK-AUTH-033 a referência à FEAT-USER-003 pela FEAT-AUTH-009.
- [Mensagens de recuperação e política de senha](../../05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-recuperacao-e-politica-de-senha.md): incluir as mensagens de senha temporária expirada ou inválida e de troca obrigatória.

### 041.4 — Contratos de Usuários e de Arquivos (PRs #39 e #38)

Branches: as dos próprios PRs, `docs/task-doc-030-039-contrato-de-usuarios` e `docs/task-doc-033-040-contrato-de-arquivos`

- `usuarios.openapi.yaml`: incluir as operações de convite (criar, listar pendentes, reenviar e cancelar), com a data de admissão no corpo do convite, o autocadastro e a edição do próprio perfil (`/users/me`), as novas situações e os erros de e-mail e CPF duplicados.
- `usuarios.openapi.yaml`: rever `createUser` e `UserInput`, além das descrições das linhas 275 e 920, que citam o RH.
- TASK-DOC-039: resolver a pendência da linha 90, sobre o pré-cadastro no MVP, com a nova decisão.
- `arquivos.openapi.yaml` e TASK-DOC-040: incluir a foto de perfil como arquivo verificado e armazenado, mas oculto das pastas e listagens. Incluir também os documentos opcionais do usuário.

### 041.5 — Estrutura Organizacional (PR #37)

Branch: `docs/task-doc-038-contrato-de-estrutura-para-as-features` para o contrato e a matriz. As regras e as features entram em `docs/task-doc-041-5-estrutura-convites`.

- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md): tratar as regras conforme a proposta da tabela abaixo.
- FEAT-ORG-001, FEAT-ORG-002, FEAT-ORG-003 e FEAT-ORG-005: trocar "pré-cadastros em andamento" por "convites pendentes" nos bloqueios de inativação e retirada.
- `estrutura-organizacional.openapi.yaml`: renomear `preRegistrationsCount` para o equivalente de convites pendentes.
- [Matriz de permissões](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md): incluir as ações de convite e indicar que as travas seguem o escopo da permissão.

**Proposta para as regras `RN-ORG` (a validar pelo responsável):**

| Regra | Hoje | Proposta |
| --- | --- | --- |
| `RN-ORG-16` | Propriedade com pré-cadastros em andamento não é inativada | Alterar: convites pendentes |
| `RN-ORG-29` | Pré-cadastros encerrados não são reabertos | Alterar: convites cancelados pela inativação não são reenviados automaticamente |
| `RN-ORG-58` | Pré-cadastros impedem o encerramento de Setor × Propriedade | Alterar: convites pendentes |
| `RN-ORG-63` | Pré-cadastros devem ser tratados antes da inativação do setor | Alterar: convites pendentes devem ser cancelados |
| `RN-ORG-100` | Pré-cadastros impedem a inativação do cargo | Alterar: convites pendentes |
| `RN-ORG-101` | Pré-cadastros são ajustados, transferidos ou encerrados | Alterar ou tornar obsoleta: o convite não é editado; só pode ser cancelado e refeito |
| `RN-ORG-102` | O histórico do pré-cadastro é preservado | Alterar: o histórico do convite é preservado |
| Listas das linhas 152, 164, 282, 606, 1234 e 1245 | "Novos pré-cadastros" ou "pré-cadastros pendentes" | Trocar por "novos convites" ou "convites pendentes" |
| Linha 1559 | Perfis identificados: Administrador, Suporte, RH... | Conflita com "sem perfis padrão, exceto `admin`"; registrar o conflito |

Usuários em cadastro pendente já têm vínculo. Por isso, propõe-se que eles contem como usuários com vínculo ativo, e não como convites.

### 041.6 — Referências de Usuários e produto

Branch: `docs/task-doc-041-6-referencias-de-usuarios`

- FEAT-USER-004, FEAT-USER-005, FEAT-USER-006, FEAT-USER-007 e FEAT-USER-011: trocar o ator "Recursos Humanos e Administrador" por "colaborador com a permissão correspondente".
- FEAT-USER-008: tratar as pendências que citam o pré-cadastro (linhas 76 e 82), incluindo se a busca encontra convites.
- [Modelo de Dados Conceitual Inicial](../../02-arquitetura/diagramas/modelo-de-dados-conceitual-inicial.md): substituir a entidade Pré-cadastro por Convite e incluir as situações do usuário.
- [Inventário de funcionalidades](../../01-produto/visao-e-estrategia/inventario-de-funcionalidades-de-cadastros-acessos-e-arquivos.md), [Visão do Produto](../../01-produto/visao-e-estrategia/visao-do-produto.md) e [Discovery de busca global](../../01-produto/discovery-e-pesquisas/discovery-de-busca-global-entre-modulos.md): substituir o pré-cadastro e o RH no cadastro.
- ADR-008 e ADR-013: apenas registrar o impacto, porque são ADRs aprovados e qualquer revisão é decisão do responsável.

### 041.7 — UX/UI e Tasks de implementação

Branch: `docs/task-doc-041-7-ux-e-tasks`

- [Mapa do Módulo](../../05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md): seções 6.5, 7, 9.1, 11.1 e 14.
- [Fluxos principais de Estrutura Organizacional](../../05-experiencia-do-usuario/userflows/fluxos-principais-do-usuario-estrutura-organizacional.md): trechos sobre pré-cadastro e RH.
- Criar o **Fluxo de convite e primeiro acesso** em `05-experiencia-do-usuario/userflows/` e o conteúdo dos dois e-mails em `conteudo-e-mensagens/`.
- Atualizar o escopo da TASK-UX-012, da TASK-USER-005 e da TASK-USER-008, e o envio de e-mail da TASK-INFRA-007 (mock).
- Verificar se a TASK-INFRA-012 (lojas de aplicativo) define o link de download usado no e-mail.
- Atualizar o índice das [Tasks do SURA](../README.md) com a TASK-DOC-041.

## O que não deve ser feito (fora do escopo)

- Implementar código no `SURA` ou no `sura-app`. As Tasks de implementação do convite, do primeiro acesso e do autocadastro serão criadas depois da aprovação das features.
- Escolher o provedor definitivo de e-mail, que é tratado na TASK-INFRA-007.
- Criar perfis padrão além do `admin`.
- Alterar o ator RH nas features de Estrutura Organizacional que não envolvem o cadastro de usuários, como cadastro de propriedade, setor e cargo.

## Regras e referências

- [FEAT-USER-001](../../03-modulos/usuarios/features/feat-user-001-pre-cadastro-de-usuario.md), [FEAT-USER-002](../../03-modulos/usuarios/features/feat-user-002-cadastro-de-usuario-com-documentos.md) e [FEAT-USER-003](../../03-modulos/usuarios/features/feat-user-003-link-de-acesso.md), que se tornam obsoletas.
- [ADR-025 — Dados de usuário na autenticação](../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md), [ADR-014](../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md), [ADR-015](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md), [ADR-021](../../02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md) e [ADR-023](../../02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md).
- `RN-AUTH-01` e `RN-AUTH-02`; `RN-ORG-16`, `RN-ORG-29`, `RN-ORG-58`, `RN-ORG-63` e `RN-ORG-100` a `RN-ORG-102`; `RF-AUTH-24`.
- TASK-DOC-039, TASK-DOC-040, TASK-DOC-038, TASK-AUTH-020, TASK-AUTH-032, TASK-AUTH-033, TASK-USER-005, TASK-USER-008, TASK-UX-012 e TASK-INFRA-007.
- [Fluxo de alteração do acervo](../../00-governanca/fluxo-de-alteracao-do-acervo.md): documentos aprovados são alterados por rascunho e promoção; documentos `em-revisao`, no lugar.

## Dependências

- A 041.3 e a 041.4 dependem da decisão do ADR-026 sobre qual serviço gera a senha e envia os e-mails.
- A 041.3, a 041.4, a 041.5, a 041.6 e a 041.7 dependem dos identificadores e do conteúdo das features da 041.2.
- Os PRs #39, #38, #37 e #34 só recebem merge depois dos ajustes desta Task, para que nenhum documento que contradiz a nova decisão chegue à `main`.

## Entregáveis

- ADR-026 e ADR-027 (`Proposto`).
- FEAT-USER-012, FEAT-USER-013, FEAT-USER-014 e FEAT-AUTH-009.
- FEAT-USER-001, FEAT-USER-002 e FEAT-USER-003 com `status: obsoleto`.
- Fluxo de convite e primeiro acesso e o conteúdo dos e-mails.
- Documentos e contratos atualizados, conforme as subtasks.
- Sete pull requests (um por subtask) e os ajustes nos PRs #34, #37, #38 e #39.

## Critérios de aceite

- [x] O ADR-026 define qual serviço gera a senha temporária e qual envia cada e-mail, sem que o Serviço de Usuários receba a senha.
- [x] O ADR-027 define a origem da consulta ao ViaCEP e o comportamento quando o serviço está indisponível.
- [x] A FEAT-USER-012 registra que o convite tem só e-mail, propriedade, setor, cargo e data de admissão, e que as travas seguem o escopo da permissão.
- [x] A FEAT-USER-012 cobre o reenvio, o cancelamento e a expiração do convite em 1 dia.
- [x] A FEAT-AUTH-009 exige a troca de senha no primeiro acesso, com o painel da política de senha, e trata a senha temporária expirada.
- [x] A FEAT-USER-013 lista Nome, Sobrenome, CPF, Telefone e CEP como obrigatórios e a foto como opcional, e registra o bloqueio do aplicativo até a conclusão.
- [x] A FEAT-USER-014 registra quais dados o próprio usuário edita e o anexo opcional de documentos.
- [x] A FEAT-USER-001, a FEAT-USER-002 e a FEAT-USER-003 estão com `status: obsoleto`, a tag `status/obsoleto` e um link para as features que as substituem.
- [x] Nenhum documento de `docs/` fora das features obsoletas descreve o RH como responsável pelo cadastro ou pelo envio de acesso.
- [x] Cada regra `RN-ORG` citada nesta Task está alterada ou obsoleta, conforme a decisão do responsável.
- [x] O contrato de Usuários (PR #39) contém as operações de convite, autocadastro e perfil próprio, e não cita o RH.
- [x] O contrato de Estrutura (PR #37) não usa mais `preRegistrationsCount`.
- [x] A TASK-AUTH-020 e a TASK-AUTH-033 (PR #34) apontam para a FEAT-AUTH-009, e não para a FEAT-USER-003.
- [x] Uma busca por "pré-cadastro" em `docs/` só encontra as features obsoletas e as referências históricas.
- [x] Cada subtask foi entregue em pull request próprio, com os links relativos verificados.

### Tratamento das pendências desta Task

- [x] A P-07 e a P-09 foram resolvidas antes do início da 041.1, com a decisão registrada nesta Task.
- [x] As decisões da P-01, da P-02, da P-08 e da P-10 estão aplicadas nos documentos de destino, com o decisor e a data.
- [x] As pendências de P-03 a P-06 foram tratadas na subtask indicada: resolvidas, com a decisão e o decisor registrados no documento de destino, ou transferidas a esse documento como `PENDENTE`, com o mesmo conteúdo.
- [x] Nenhuma pendência de P-01 a P-10 permanece só nesta Task: cada uma aponta, na versão concluída, para a decisão tomada ou para o documento que a herdou.

## Pendências

Cada pendência indica a subtask em que é tratada e o documento que recebe a decisão. As marcadas como **bloqueante** precisam de decisão para que a subtask seja concluída. As demais podem ser transferidas ao documento de destino como `PENDENTE`, conforme os critérios de aceite.

| Id | Pendência | Subtask | Documento de destino | Bloqueante | Situação |
| --- | --- | --- | --- | --- | --- |
| P-01 | Situações do usuário | 041.2 | FEAT-USER-012 e Overview de Usuários | Sim | Resolvida em 2026-10-06, ver Contexto |
| P-02 | Edição dos dados pelo próprio usuário | 041.2 | FEAT-USER-014 | Sim | Resolvida em 2026-10-06, ver Contexto |
| P-03 | Outros dados obrigatórios, número e complemento | 041.2 | FEAT-USER-013 e ADR-027 | Não | Transferida à FEAT-USER-013 e ao ADR-027, ver abaixo |
| P-04 | Validação do CPF e e-mail duplicado | 041.2 e 041.3 | FEAT-USER-012, FEAT-USER-013 e `RN-AUTH-02` | Não | Resolvida na FEAT-USER-013 e em `RN-AUTH-02`, ver abaixo |
| P-05 | Dados pessoais e LGPD | 041.2 | FEAT-USER-013 e FEAT-USER-014 | Não | Visibilidade resolvida; aceite de termo transferido à FEAT-USER-013, ver abaixo |
| P-06 | Visibilidade e categoria dos documentos opcionais | 041.4 | FEAT-USER-014 e contrato de Arquivos | Não | Transferida à FEAT-USER-014 e ao contrato de Arquivos, ver abaixo |
| P-07 | Ajustes nos PRs abertos | Antes da 041.1 | Esta Task | Sim | Resolvida em 2026-10-06, ver Contexto |
| P-08 | Nome e escopo da permissão de convite | 041.4 | Contrato de Usuários e FEAT-USER-012 | Sim | Resolvida em 2026-10-06, ver Contexto |
| P-09 | Responsável e revisores | Antes da 041.1 | Esta Task | Sim | Resolvida em 2026-10-06, ver Repositório e branch |
| P-10 | Regras da data de admissão | 041.2 e 041.4 | FEAT-USER-012, FEAT-USER-014 e contrato de Usuários | Não | Resolvida em 2026-10-06, ver Contexto |

As decisões da P-01, da P-02, da P-07, da P-08, da P-09 e da P-10 foram tomadas por Eduardo Kipper em 2026-10-06 e estão registradas nas seções Contexto e Repositório e branch.

> **P-03 — transferida.** O outro dado obrigatório do autocadastro está como `PENDENTE` na [FEAT-USER-013](../../03-modulos/usuarios/features/feat-user-013-autocadastro-no-primeiro-acesso.md), seção de pendências. A FEAT-USER-013 já trata número e complemento como opcionais, mas o [ADR-027](../../02-arquitetura/adrs/ADR-027-consulta-de-endereco-por-cep-com-viacep.md) ainda mantém essa definição como `PENDENTE`; o conflito precisa ser conciliado no ADR-027.

> **P-04 — resolvida.** A validação do CPF (dígito verificador, números iguais e unicidade) está nas validações da [FEAT-USER-013](../../03-modulos/usuarios/features/feat-user-013-autocadastro-no-primeiro-acesso.md). O e-mail já usado por um usuário ou por um convite pendente é recusado, conforme `RN-AUTH-02` das [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md), por decisão de Eduardo Kipper de 2026-10-06.

> **P-05 — parcialmente resolvida e transferida.** Quem vê CPF e endereço está definido na [FEAT-USER-013](../../03-modulos/usuarios/features/feat-user-013-autocadastro-no-primeiro-acesso.md), por decisão de Eduardo Kipper de 2026-10-06. O aceite de termo pela LGPD no primeiro acesso está como `PENDENTE` na mesma feature.

> **P-06 — transferida.** A visibilidade e a categoria dos documentos opcionais estão como `PENDENTE` na [FEAT-USER-014](../../03-modulos/usuarios/features/feat-user-014-dados-do-proprio-perfil.md) e no [contrato OpenAPI do Serviço de Arquivos](../../04-contratos/openapi/arquivos.openapi.yaml).

> **Observação sobre o prazo:** o prazo de 2026-10-08 é curto para sete PRs. Se não couber, a prioridade sugerida é 041.1 → 041.2 → 041.4 → 041.5 → 041.3 → 041.6 → 041.7, já que os contratos dos PRs abertos bloqueiam o merge deles.
