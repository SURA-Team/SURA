---
tipo: ux
aliases:
  - Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos
  - Sitemap de gestão de cadastros, acessos e arquivos
status: em-revisao
modulo:
  - estrutura-organizacional
  - usuarios
  - arquivos
area: ux-ui
atualizado_em: 2026-10-16
aprovado_por: Bianca Volpato
aprovado_em: 2026-10-15
tags:
  - tipo/ux
  - status/em-revisao
  - modulo/estrutura-organizacional
  - modulo/usuarios
  - modulo/arquivos
  - area/ux-ui
---

# Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos

**S.U.R.A. — Gestão de Cadastros, Acessos e Arquivos**

> **Fonte original:** [Mapa do Módulo.pdf](https://drive.google.com/file/d/1ln0q7HVf_usTiED5XTZKJW9ZtpjE4-rp/view)
>
> Este arquivo é uma conversão da fonte original para Markdown. O conteúdo funcional foi preservado; cabeçalhos, rodapés e quebras de página do PDF foram removidos.
>
> **Atualização de 2026-10-07:** o pré-cadastro, a aprovação pelo RH e o cadastro efetivo foram substituídos pelo cadastro por convite, conforme a decisão de Eduardo Kipper de 2026-10-06 registrada na [TASK-DOC-041](../../09-tasks/documentacao/task-doc-041-atualizar-acervo-para-cadastro-por-convite.md). A fonte original em PDF não reflete essa mudança.
>
> **Fontes ainda não incorporadas à `main`:** a FEAT-USER-012, a FEAT-USER-013, a FEAT-USER-014 e a FEAT-AUTH-009 foram aprovadas pelo autor no PR #43; o ADR-026 e o ADR-027, com decisão `proposto`, estão no PR #42; os nomes das permissões e as situações vêm do contrato de Usuários do PR #39. Elas só valem como decisão do projeto depois do merge e, até lá, são citadas pelo identificador, sem link.

## 1. Nome do módulo

Gestão de Cadastros, Acessos e Arquivos.

## 2. Objetivo da documentação

O objetivo desta documentação é representar a estrutura de navegação do módulo Gestão de Cadastros, Acessos e Arquivos, organizando suas principais áreas, telas, subfuncionalidades e relações entre os fluxos.

O mapa do módulo serve como base para orientar o desenho das interfaces, a construção dos fluxos de usuário e o alinhamento com o desenvolvimento, garantindo que todas as áreas necessárias estejam previstas antes da criação dos wireframes e protótipos.

## 3. Objetivo do módulo

O módulo Gestão de Cadastros, Acessos e Arquivos tem como objetivo centralizar o cadastro, a organização e o controle de usuários, propriedades, cargos, setores, perfis de acesso, permissões e arquivos dentro do S.U.R.A.

Ele permite que as informações relacionadas à estrutura organizacional da Rede Andrade sejam registradas, consultadas, atualizadas, aprovadas e controladas de forma padronizada, segura e rastreável.

## 4. Descrição geral do módulo

Este módulo reúne funcionalidades essenciais para a administração da base de usuários, acessos, vínculos organizacionais e arquivos do sistema.

Por meio dele, será possível:

- cadastrar e gerenciar usuários;
- organizar propriedades, setores, cargos e vínculos;
- definir perfis de acesso;
- controlar permissões por perfil, cargo ou necessidade de uso;
- consultar informações organizacionais;
- anexar, visualizar e controlar arquivos;
- manter histórico das alterações realizadas;
- garantir que cada usuário tenha acesso apenas às informações e funcionalidades permitidas.

## 5. Estrutura principal do módulo

```text
Gestão de Cadastros, Acessos e Arquivos
├── Gestão de Usuários
│   ├── Convite de funcionário
│   ├── Primeiro acesso e autocadastro
│   └── Usuários cadastrados
├── Estrutura Organizacional
├── Perfis e Permissões
├── Vínculos
├── Controle de Arquivos
└── Consultas
```

> **Atualização de 2026-10-16:** por decisão de Eduardo Kipper com Produto e UX/UI de 2026-10-09, registrada na [TASK-DOC-043](../../09-tasks/documentacao/task-doc-043-documentar-o-menu-de-vinculos.md), os setores de cada tipo de propriedade, os cargos de cada setor, os perfis e o cargo superior de cada cargo e as permissões de cada perfil passaram a ser mantidos no menu **Vínculos** (seção 6.6), e não mais nos cadastros. A fonte original em PDF não reflete essa mudança.

## 6. Mapa detalhado do módulo

### 6.1 Estrutura Organizacional

A área de Estrutura Organizacional organiza as informações relacionadas à composição da empresa dentro do sistema, como propriedades, setores, cargos, vínculos e hierarquias.

Essa área é importante porque o convite de um novo usuário indica propriedade, setor e cargo já cadastrados na estrutura.

```text
Estrutura Organizacional
├── Propriedades
│   ├── Lista de propriedades
│   ├── Cadastro de propriedade
│   ├── Detalhe da propriedade
│   └── Edição da propriedade
├── Setores
│   ├── Lista de setores
│   ├── Cadastro de setor
│   └── Edição de setor
├── Cargos
│   ├── Lista de cargos
│   ├── Cadastro de cargo
│   └── Edição de cargo
├── Vínculos
│   ├── Usuário × Propriedade
│   ├── Usuário × Setor
│   ├── Usuário × Cargo
│   └── Usuário × Gestor
└── Hierarquia
    ├── Estrutura por propriedade
    ├── Estrutura por setor
    └── Estrutura por cargo
```

#### Telas previstas — Estrutura Organizacional

| Tela | Objetivo |
|---|---|
| Lista de propriedades | Exibir propriedades cadastradas no sistema. |
| Cadastro de propriedade | Registrar uma nova unidade/propriedade. |
| Detalhe da propriedade | Exibir dados da propriedade e usuários vinculados. |
| Edição da propriedade | Permitir atualização dos dados da propriedade. |
| Lista de setores | Exibir setores cadastrados. |
| Cadastro de setor | Criar novo setor dentro da estrutura, sem cargos. Os cargos do setor ficam em Vínculos → Setores. |
| Edição de setor | Atualizar informações de um setor existente. |
| Lista de cargos | Exibir cargos existentes. |
| Cadastro de cargo | Criar novo cargo, sem setor e com ao menos um perfil. Os perfis e o cargo superior ficam em Vínculos → Cargos. |
| Edição de cargo | Atualizar informações de um cargo existente. |
| Hierarquia organizacional | Visualizar relações entre propriedades, setores, cargos, gestores e usuários. |

Os itens "Vínculos" da árvore acima tratam do vínculo oficial do usuário, que nasce do convite e muda pela transferência ([FEAT-USER-005](../../03-modulos/usuarios/features/feat-user-005-transferencia-de-usuario.md)). Eles não se confundem com o menu Vínculos da seção 6.6.

### 6.2 Perfis e Permissões

A área de Perfis e Permissões controla o acesso dos usuários às funcionalidades do sistema.

Essa área define quem pode visualizar, criar, editar, excluir, aprovar, anexar, baixar ou consultar determinadas informações.

No cadastro de usuários, os perfis e permissões são importantes porque só convida um novo funcionário quem tem a permissão de convite (`users.invitations.create`). Essa permissão tem escopo de propriedade ou setor, e o escopo define as travas de propriedade, setor e cargo do convite. Por exemplo, o gerente de hotel tem a propriedade fixa, e o gerente de um setor da sede só convida para o próprio setor. Não existem perfis padrão, exceto o `admin`: perfis como RH ou Gerente são configurados com as permissões necessárias.

```text
Perfis e Permissões
├── Lista de perfis
├── Cadastro de perfil
├── Detalhe do perfil
├── Edição de perfil
├── Matriz de permissões
│   ├── Permissões por módulo
│   ├── Permissões por funcionalidade
│   └── Permissões por ação
├── Usuários vinculados ao perfil
└── Histórico de alterações de permissões
```

#### Telas previstas — Perfis e Permissões

| Tela | Objetivo |
|---|---|
| Lista de perfis | Exibir todos os perfis de acesso cadastrados. |
| Cadastro de perfil | Criar um novo perfil de acesso. |
| Detalhe do perfil | Exibir informações e permissões do perfil. |
| Edição de perfil | Alterar nome e descrição de um perfil existente. As permissões do perfil são alteradas em Vínculos → Perfis. |
| Matriz de permissões | Visualizar e controlar permissões por módulo, funcionalidade e ação. |
| Usuários vinculados ao perfil | Exibir quais usuários utilizam determinado perfil. |
| Histórico de permissões | Registrar alterações feitas nos acessos. |

### 6.3 Controle de Arquivos

A área de Controle de Arquivos centraliza os documentos e arquivos vinculados a usuários, propriedades, setores ou processos internos.

No cadastro por convite, o convite não tem arquivos. A foto de perfil passa pelo Serviço de Arquivos, com verificação e armazenamento, mas não aparece nas pastas nem nas listagens de arquivos (finalidade `profilePhoto` no contrato de Arquivos do PR #38). A FEAT-USER-014 prevê que o próprio usuário anexe documentos ao perfil, de forma opcional, mas o contrato de Arquivos ainda não aceita esses documentos, que dependem do item `INV-001`. CPF, endereço e documentos de outros usuários só são vistos por quem tem `users.personalData.read`.

> **PENDENTE:** definir em qual categoria os documentos opcionais do usuário ficam no Serviço de Arquivos e quando o contrato passa a aceitá-los (P-06 da TASK-DOC-041 e `INV-001`).

```text
Controle de Arquivos
├── Lista de arquivos
├── Upload de arquivo
├── Detalhe do arquivo
├── Arquivos por usuário
├── Arquivos por propriedade
├── Categorias de arquivo
│   ├── Documento pessoal
│   ├── Documento admissional
│   ├── Contrato
│   ├── Comprovante
│   ├── Evidência
│   ├── Arquivo jurídico
│   ├── Arquivo operacional
│   └── Outros
├── Controle de acesso ao arquivo
└── Histórico do arquivo
```

#### Telas previstas — Controle de Arquivos

| Tela | Objetivo |
|---|---|
| Lista de arquivos | Exibir arquivos cadastrados no sistema. |
| Upload de arquivo | Permitir envio de novo arquivo. |
| Detalhe do arquivo | Exibir informações do arquivo, vínculo e permissões. |
| Arquivos por usuário | Exibir arquivos relacionados a um usuário cadastrado. |
| Arquivos por propriedade | Exibir arquivos relacionados a uma propriedade específica. |
| Histórico do arquivo | Exibir ações realizadas sobre o arquivo. |

### 6.4 Consultas

A área de Consultas permite localizar informações cadastradas no módulo de forma rápida e organizada.

As consultas contemplam os registros cadastrados no módulo, inclusive usuários nas situações descritas nas seções 7 e 8.

Os convites pendentes não entram nas consultas: eles têm lista própria na Gestão de Usuários (FEAT-USER-012).

> **PENDENTE:** definir se a busca de usuários encontra os usuários na situação convidado, que ainda não têm nome. A decisão será registrada na [FEAT-USER-008](../../03-modulos/usuarios/features/feat-user-008-busca-de-usuarios-e-perfis.md), conforme a subtask 041.6 da TASK-DOC-041.

```text
Consultas
├── Consulta de usuários
├── Consulta de propriedades
├── Consulta de cargos
├── Consulta de setores
├── Consulta de perfis
├── Consulta de arquivos
└── Filtros avançados
    ├── Nome
    ├── CPF
    ├── E-mail
    ├── Status do usuário
    ├── Propriedade
    ├── Setor
    ├── Cargo
    ├── Perfil de acesso
    ├── Tipo de arquivo
    ├── Responsável pelo envio
    └── Data de cadastro/upload
```

#### Telas previstas — Consultas

| Tela | Objetivo |
|---|---|
| Consulta de usuários | Buscar usuários cadastrados no sistema. |
| Consulta de propriedades | Buscar propriedades cadastradas. |
| Consulta de cargos | Buscar cargos disponíveis. |
| Consulta de setores | Buscar setores da estrutura. |
| Consulta de perfis | Buscar perfis de acesso. |
| Consulta de arquivos | Buscar arquivos vinculados a usuários, propriedades ou setores. |
| Filtros avançados | Refinar resultados conforme critérios específicos. |

### 6.5 Gestão de Usuários

A área de Gestão de Usuários concentra as funcionalidades relacionadas ao convite, ao primeiro acesso, ao autocadastro, à edição, à consulta, à transferência, à inativação e ao acompanhamento dos usuários do sistema.

O cadastro de usuário começa por um convite. Quem tem a permissão de convite envia o convite pelo aplicativo, informando somente e-mail, propriedade, setor, cargo e data de admissão. Não há aprovação prévia nem participação do RH (FEAT-USER-012).

O novo funcionário recebe dois e-mails: um com o link de download do aplicativo e outro de primeiro acesso, com uma senha temporária válida por 24 horas. No primeiro acesso, o aplicativo exige a troca de senha (FEAT-AUTH-009) e, em seguida, o autocadastro. O aplicativo bloqueia o uso até que os campos obrigatórios estejam preenchidos (FEAT-USER-013). Os dados informados pelo usuário valem direto, sem aprovação.

```text
Gestão de Usuários
├── Convite de funcionário
│   ├── Formulário de convite
│   │   ├── E-mail
│   │   ├── Propriedade
│   │   ├── Setor
│   │   ├── Cargo
│   │   └── Data de admissão
│   ├── Travas de propriedade, setor e cargo pelo escopo da permissão
│   ├── Lista de convites pendentes (convidado e convite expirado)
│   ├── Reenviar convite (convidado ou convite expirado)
│   └── Cancelar convite (convidado)
├── Primeiro acesso e autocadastro (aplicativo)
│   ├── E-mail com o link de download do aplicativo
│   ├── E-mail de primeiro acesso com a senha temporária
│   ├── Login com a senha temporária
│   ├── Troca de senha obrigatória
│   └── Autocadastro
│       ├── Nome, Sobrenome, CPF, Telefone e CEP (obrigatórios)
│       ├── Logradouro, bairro, cidade e UF (obrigatórios, preenchidos pelo CEP ou manualmente)
│       ├── Número e complemento (opcionais)
│       └── Foto de perfil (opcional)
├── Lista de usuários
├── Detalhe do usuário
├── Edição de usuário
├── Transferência de usuário
├── Status do usuário
│   ├── Convidado
│   ├── Cadastro pendente
│   ├── Ativo
│   ├── Convite expirado
│   ├── Convite cancelado
│   ├── Inativo
│   └── Bloqueado
├── Perfil de acesso do usuário
├── Dados do próprio perfil
├── Arquivos vinculados ao usuário
└── Histórico do usuário
```

> **PENDENTE:** definir quem atribui o perfil de acesso ao usuário convidado e em que momento, já que o convite tem somente e-mail, propriedade, setor, cargo e data de admissão. A decisão afeta a FEAT-USER-012 e a [FEAT-USER-011](../../03-modulos/usuarios/features/feat-user-011-vinculo-de-perfil-ao-usuario.md).

#### Telas previstas — Gestão de Usuários

| Tela | Objetivo |
|---|---|
| Formulário de convite | Permitir que quem tem a permissão de convite informe e-mail, propriedade, setor, cargo e data de admissão do novo funcionário. |
| Lista de convites pendentes | Exibir os convites enviados pelo próprio colaborador nas situações convidado e convite expirado, com as ações de reenviar e cancelar permitidas em cada situação. |
| Troca de senha no primeiro acesso | Exigir a troca da senha temporária, reutilizando o layout, os textos e o painel da política de senha da tela de nova senha (TASK-AUTH-020 e TASK-AUTH-033). |
| Autocadastro | Permitir que o novo usuário preencha os dados obrigatórios, o endereço pelo CEP ou manualmente e, se quiser, número, complemento e foto de perfil. |
| Lista de usuários | Exibir os usuários cadastrados no sistema. |
| Detalhe do usuário | Exibir as informações completas de um usuário cadastrado. |
| Edição de usuário | Permitir alteração de dados cadastrais conforme permissão. |
| Transferência de usuário | Alterar propriedade, setor e cargo do usuário. |
| Dados do próprio perfil | Permitir que o usuário consulte e edite os próprios dados permitidos, preencha dados opcionais e anexe documentos opcionais. |
| Histórico do usuário | Exibir registros de alterações e movimentações. |
| Arquivos do usuário | Exibir documentos e arquivos vinculados ao cadastro. |

### 6.6 Vínculos

O menu Vínculos reúne a manutenção das relações entre os cadastros, conforme a [FEAT-ORG-008 — Vínculos](../../03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md) e o [Fluxo do Usuário — Vínculos](../userflows/fluxo-de-vinculos.md). Ele aparece para quem tem ao menos uma permissão de vínculo e só mostra os tipos de vínculo que a pessoa pode ver ou editar (seção 14).

```text
Vínculos
├── Propriedades
│   ├── Tipo de propriedade: Sede ou Hotéis
│   └── Setores do tipo (+ adicionar setor)
├── Setores
│   ├── Lista de setores, com filtro (+ adicionar setor)
│   └── Cargos do setor (+ adicionar cargo)
├── Cargos
│   ├── Lista de cargos, com filtro (+ adicionar cargo)
│   └── Perfis do cargo e cargo superior (+ adicionar perfil)
└── Perfis
    ├── Lista de perfis, com filtro (+ adicionar perfil)
    └── Permissões do perfil
```

#### Telas previstas — Vínculos

| Tela | Objetivo |
|---|---|
| Tipos de vínculo | Escolher entre Propriedades, Setores, Cargos e Perfis, conforme as permissões. |
| Setores do tipo de propriedade | Escolher os setores de Sede ou de Hotéis, que valem para todas as propriedades do tipo. |
| Cargos do setor | Escolher os cargos do catálogo que constam da lista de cargos do setor. |
| Perfis e cargo superior do cargo | Escolher ao menos um perfil do cargo e o cargo superior na árvore de cargos. |
| Permissões do perfil | Escolher as permissões do perfil e o escopo de cada uma. |

O botão "adicionar" leva às telas de cadastro de setor, de cargo e de perfil das seções 6.1 e 6.2.

## 7. Situações do convite e do primeiro acesso

Antes de ficar ativo, o usuário convidado passa pelas situações abaixo. O ciclo é convidado → cadastro pendente → ativo, além de convite expirado e convite cancelado (FEAT-USER-012).

| Situação | Significado |
|---|---|
| Convidado | O convite foi enviado, e a senha temporária ainda não foi trocada. |
| Cadastro pendente | O usuário já trocou a senha temporária, mas ainda não concluiu o autocadastro obrigatório. O aplicativo bloqueia o uso até a conclusão. |
| Convite expirado | A senha temporária venceu, 24 horas depois do envio, sem ter sido trocada (`RN-AUTH-39`). |
| Convite cancelado | Quem convidou cancelou o convite. |

Convidado e convite expirado formam os **convites pendentes**. Quem convidou pode reenviar ou cancelar o convite nas situações convidado e convite expirado, conforme a FEAT-USER-012, o ADR-026 e o contrato de Usuários. O usuário passa de convidado a cadastro pendente na primeira requisição autenticada que o Serviço de Usuários recebe dele, o que só é possível depois da troca de senha (ADR-026). Quando o usuário conclui o autocadastro, ele passa à situação Ativo, descrita na seção 8.

> **PENDENTE:** as regras `RN-ORG-16`, `RN-ORG-58`, `RN-ORG-63` e `RN-ORG-100` (PR #48) exigem cancelar os convites pendentes, inclusive os expirados, antes de inativar propriedade, setor ou cargo. O contrato de Usuários só permite cancelar convites a quem os enviou. Falta definir como os convites enviados por outros colaboradores são cancelados nesse caso.

## 8. Status do usuário

Após a conclusão do autocadastro, o usuário pode possuir os seguintes status:

| Status | Significado |
|---|---|
| Ativo | Usuário cadastrado e liberado para acessar o sistema. |
| Inativo | Usuário sem acesso ao sistema, mas com registro mantido. |
| Bloqueado | Usuário com acesso temporariamente bloqueado por regra administrativa ou segurança. |

O antigo status Pendente, que indicava um usuário aguardando configuração ou liberação, foi substituído pela situação Cadastro pendente, da seção 7.

> **PENDENTE:** o contrato de Usuários (PR #39) ainda precisa conciliar a situação Bloqueado com a inativação, conforme a [FEAT-USER-006](../../03-modulos/usuarios/features/feat-user-006-inativacao-de-usuario.md).

## 9. Relação entre áreas do módulo

O módulo possui áreas interligadas. Algumas funcionalidades dependem de informações cadastradas em outras partes da estrutura.

### 9.1 Convite de funcionário

```text
Convite
├── E-mail do novo funcionário
├── Propriedade
├── Setor
├── Cargo
├── Data de admissão
├── Quem enviou o convite
└── Situação do convite
```

A propriedade, o setor e o cargo seguem o escopo da permissão de convite de quem convida. A data de admissão é obrigatória e aceita datas de 01/01/2000 até hoje; quando o ano informado é diferente do ano atual, o sistema pede uma confirmação antes de aceitar a data.

### 9.2 Cadastro do usuário

```text
Usuário
├── Dados cadastrais completos
├── Propriedade vinculada
├── Setor vinculado
├── Cargo vinculado
├── Gestor responsável
├── Perfil de acesso
├── Arquivos vinculados
└── Histórico do usuário
```

Para que o convite possa ser enviado, o sistema precisa ter previamente definidos:

- propriedades;
- setores;
- cargos;
- perfis de acesso;
- permissões, inclusive a permissão de convite;
- tipos de arquivos, quando aplicável.

O usuário convidado já tem vínculo com a propriedade, o setor e o cargo indicados no convite. Depois do autocadastro, Nome, Sobrenome, CPF, e-mail e data de admissão ficam somente para leitura para o próprio usuário e só são corrigidos por quem tem a permissão de editar usuários, cujo nome técnico ainda não foi definido ([FEAT-USER-004](../../03-modulos/usuarios/features/feat-user-004-consulta-e-edicao-de-usuarios.md)). Propriedade, setor e cargo mudam só pela transferência ([FEAT-USER-005](../../03-modulos/usuarios/features/feat-user-005-transferencia-de-usuario.md)).

### 9.3 Perfil de acesso

Um perfil de acesso está ligado diretamente às permissões do usuário.

```text
Perfil de acesso
├── Nome do perfil
├── Descrição
├── Permissões por módulo
├── Permissões por funcionalidade
├── Permissões por ação
└── Usuários vinculados
```

Exemplo:

Um perfil chamado RH pode receber permissões como transferir ou inativar usuários. Já um perfil de gerente de hotel pode receber a permissão de convite com escopo da propriedade dele.

### 9.4 Arquivos

Os arquivos podem estar vinculados a diferentes entidades dentro do sistema.

```text
Arquivo
├── Usuário
├── Propriedade
├── Setor
├── Processo interno
└── Histórico de ações
```

Cada arquivo deverá possuir informações mínimas para controle, como:

- nome do arquivo;
- tipo de arquivo;
- categoria;
- responsável pelo envio;
- data de envio;
- vínculo;
- permissão de visualização;
- histórico.

## 10. Navegação sugerida no menu

Sugestão de organização do menu dentro do S.U.R.A.:

```text
Menu Principal
└── Gestão de Cadastros, Acessos e Arquivos
    ├── Usuários
    │   ├── Convites
    │   └── Usuários cadastrados
    ├── Estrutura Organizacional
    ├── Perfis e Permissões
    ├── Vínculos
    ├── Arquivos
    └── Consultas
```

O item Vínculos só aparece para quem tem ao menos uma permissão de vínculo (seção 14).

O primeiro acesso e o autocadastro acontecem no aplicativo, logo após o login do novo usuário, e não são acessados pelo menu.

## 11. Ações principais por área

### 11.1 Convite de funcionário

| Ação | Descrição |
|---|---|
| Enviar convite | Informar e-mail, propriedade, setor, cargo e data de admissão do novo funcionário. |
| Confirmar data de admissão | Confirmar a data quando o ano informado é diferente do ano atual. |
| Visualizar convites pendentes | Acompanhar os convites enviados pelo próprio colaborador nas situações convidado e convite expirado. |
| Reenviar convite | Enviar novamente o convite, com uma nova senha temporária, nas situações convidado e convite expirado. |
| Cancelar convite | Cancelar um convite na situação convidado. |
| Visualizar situação | Acompanhar se o convite está como convidado ou convite expirado. |

### 11.2 Primeiro acesso e autocadastro

| Ação | Descrição |
|---|---|
| Baixar o aplicativo | Usar o link recebido no e-mail de download. |
| Entrar com a senha temporária | Fazer o primeiro login com a senha recebida no e-mail de primeiro acesso. |
| Trocar a senha | Definir uma nova senha, conforme o painel da política de senha. |
| Preencher o autocadastro | Informar Nome, Sobrenome, CPF, Telefone e CEP e, se quiser, número e complemento. |
| Consultar endereço pelo CEP | Preencher logradouro, bairro, cidade e UF a partir do CEP, consultado pelo Serviço de Usuários (ADR-027). Se o CEP não for encontrado ou a consulta falhar, o usuário preenche o endereço manualmente. |
| Enviar foto de perfil | Enviar a foto de perfil, de forma opcional. |
| Concluir o autocadastro | Liberar o uso do aplicativo após o preenchimento dos campos obrigatórios. |

### 11.3 Gestão de usuários cadastrados

| Ação | Descrição |
|---|---|
| Visualizar usuário | Consultar dados de um usuário cadastrado. |
| Editar usuário | Alterar dados cadastrais, inclusive corrigir Nome, Sobrenome, CPF, e-mail e data de admissão, com registro no histórico. |
| Transferir usuário | Alterar propriedade, setor e cargo do usuário. |
| Definir perfil de acesso | Determinar permissões do usuário no sistema. |
| Inativar usuário | Remover acesso do usuário sem apagar o registro. |
| Reativar usuário | Liberar acesso novamente, se permitido. |
| Editar o próprio perfil | Permitir que o usuário altere telefone, endereço, foto e dados opcionais, com registro no histórico. |
| Visualizar histórico | Consultar alterações realizadas no cadastro. |

### 11.4 Estrutura Organizacional

| Ação | Descrição |
|---|---|
| Visualizar propriedade | Consultar dados da propriedade. |
| Cadastrar propriedade | Criar nova propriedade no sistema. |
| Editar propriedade | Atualizar dados da propriedade. |
| Cadastrar setor | Criar novo setor, sem cargos. |
| Editar setor | Atualizar informações de setor. Não altera os cargos do setor. |
| Cadastrar cargo | Criar novo cargo, sem setor e com ao menos um perfil. |
| Editar cargo | Atualizar informações de cargo. Não altera perfis nem cargo superior. |
| Visualizar hierarquia | Consultar vínculos entre usuários, cargos, setores e propriedades. |

### 11.5 Perfis e Permissões

| Ação | Descrição |
|---|---|
| Visualizar perfil | Consultar perfil de acesso. |
| Criar perfil | Criar novo perfil de permissão. |
| Editar perfil | Alterar nome e descrição de um perfil. |
| Vincular usuário ao perfil | Associar usuários a determinado perfil, na tela do usuário. |
| Remover usuário do perfil | Remover associação entre usuário e perfil, na tela do usuário. |
| Visualizar matriz de permissões | Consultar permissões disponíveis. |
| Alterar permissões | Liberar ou restringir ações dentro do sistema, em Vínculos → Perfis. |
| Ver histórico | Consultar alterações feitas em permissões. |

### 11.6 Controle de Arquivos

| Ação | Descrição |
|---|---|
| Visualizar arquivo | Consultar arquivo salvo no sistema. |
| Enviar arquivo | Realizar upload de novo arquivo. |
| Baixar arquivo | Fazer download do arquivo, se permitido. |
| Substituir arquivo | Atualizar arquivo existente, mantendo histórico. |
| Excluir arquivo | Remover arquivo, se permitido pela regra do sistema. |
| Categorizar arquivo | Definir tipo ou categoria do arquivo. |
| Vincular arquivo | Associar arquivo a usuário, propriedade ou setor. |
| Consultar histórico | Visualizar ações realizadas no arquivo. |

### 11.7 Consultas

| Ação | Descrição |
|---|---|
| Buscar registro | Localizar informações cadastradas. |
| Aplicar filtros | Refinar resultados conforme critérios. |
| Limpar filtros | Remover filtros aplicados. |
| Abrir detalhe | Acessar a página detalhada do item encontrado. |
| Exportar resultado | Exportar lista, caso permitido. |

### 11.8 Vínculos

| Ação | Descrição |
|---|---|
| Escolher o tipo de vínculo | Abrir Propriedades, Setores, Cargos ou Perfis, conforme as permissões. |
| Alterar os setores do tipo de propriedade | Marcar os setores de Sede ou de Hotéis, com aviso de que a lista vale para todas as propriedades do tipo. |
| Alterar os cargos do setor | Marcar os cargos do catálogo que constam da lista de cargos do setor. |
| Alterar os perfis do cargo | Marcar ao menos um perfil do cargo, sem o `admin`. Vale para convites e transferências futuros. |
| Alterar o cargo superior | Posicionar o cargo na árvore de cargos, sem ciclo e só com cargo superior ativo. |
| Alterar as permissões do perfil | Marcar as permissões do perfil e o escopo de cada uma. |
| Adicionar | Abrir o cadastro de setor, de cargo ou de perfil. |

## 12. Hierarquia de telas

### Nível 1 — Entrada do módulo

- Gestão de Cadastros, Acessos e Arquivos.

Essa é a área principal do módulo, acessada pelo menu do S.U.R.A.

### Nível 2 — Áreas principais

- Convites;
- Usuários;
- Estrutura Organizacional;
- Perfis e Permissões;
- Vínculos;
- Arquivos;
- Consultas.

Essas áreas representam os grandes grupos funcionais do módulo. O primeiro acesso e o autocadastro ficam fora dessa hierarquia, porque acontecem no aplicativo logo após o login do novo usuário.

### Nível 3 — Telas internas

- Lista;
- Cadastro;
- Convite;
- Detalhe;
- Edição;
- Histórico;
- Filtros;
- Upload;
- Matriz de permissões.

Essas são as telas utilizadas para executar as ações específicas.

## 13. Mapa visual simplificado

```text
Gestão de Cadastros, Acessos e Arquivos
├── Usuários
│   ├── Convites
│   │   ├── Enviar convite
│   │   ├── Visualizar convites pendentes
│   │   ├── Reenviar convite
│   │   └── Cancelar convite
│   ├── Primeiro acesso e autocadastro (aplicativo)
│   │   ├── Entrar com a senha temporária
│   │   ├── Trocar a senha
│   │   ├── Preencher o autocadastro
│   │   └── Enviar foto de perfil
│   ├── Listar usuários
│   ├── Visualizar usuário
│   ├── Editar usuário
│   ├── Transferir usuário
│   ├── Inativar usuário
│   ├── Editar o próprio perfil
│   ├── Visualizar arquivos
│   └── Visualizar histórico
├── Estrutura Organizacional
│   ├── Propriedades
│   │   ├── Listar propriedades
│   │   ├── Cadastrar propriedade
│   │   ├── Visualizar propriedade
│   │   └── Editar propriedade
│   ├── Setores
│   │   ├── Listar setores
│   │   ├── Cadastrar setor
│   │   └── Editar setor
│   ├── Cargos
│   │   ├── Listar cargos
│   │   ├── Cadastrar cargo
│   │   └── Editar cargo
│   └── Hierarquia
│       ├── Visualizar estrutura
│       ├── Visualizar vínculos
│       └── Visualizar gestores
├── Perfis e Permissões
│   ├── Listar perfis
│   ├── Criar perfil
│   ├── Visualizar perfil
│   ├── Editar perfil
│   ├── Matriz de permissões
│   ├── Usuários vinculados
│   └── Histórico de alterações
├── Vínculos
│   ├── Propriedades → setores do tipo
│   ├── Setores → cargos do setor
│   ├── Cargos → perfis do cargo e cargo superior
│   └── Perfis → permissões do perfil
├── Arquivos
│   ├── Listar arquivos
│   ├── Enviar arquivo
│   ├── Visualizar arquivo
│   ├── Arquivos por usuário
│   ├── Categorizar arquivo
│   ├── Vincular arquivo
│   ├── Baixar arquivo
│   ├── Substituir arquivo
│   └── Histórico do arquivo
└── Consultas
    ├── Consultar usuários
    ├── Consultar propriedades
    ├── Consultar setores
    ├── Consultar cargos
    ├── Consultar perfis
    ├── Consultar arquivos
    └── Filtros avançados
```

## 14. Permissões iniciais do fluxo

Não existem perfis padrão, exceto o `admin`. Perfis como RH ou Gerente são configurados com as permissões abaixo, no modelo de autorização do [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md). Os códigos citados vêm do contrato de Usuários do PR #39.

| Ação | Permissão necessária | Escopo |
|---|---|---|
| Enviar convite | `users.invitations.create` | Propriedade ou setor da permissão, que trava propriedade, setor e cargo do convite |
| Visualizar convites pendentes | `users.invitations.create` | Só os convites enviados pelo próprio colaborador |
| Reenviar ou cancelar convite | `users.invitations.create` e ser quem enviou o convite | O próprio convite, nas situações permitidas pela seção 7 |
| Trocar a senha no primeiro acesso e concluir o autocadastro | Ser o usuário convidado | Os próprios dados |
| Editar telefone, endereço, foto e dados opcionais | Ser o próprio usuário | O próprio perfil, com registro no histórico |
| Visualizar usuários | `users.users.read` | Conforme a [FEAT-USER-004](../../03-modulos/usuarios/features/feat-user-004-consulta-e-edicao-de-usuarios.md) |
| Ver CPF, endereço e documentos de outros usuários | `users.personalData.read` | Sem ela, esses dados não são exibidos |
| Corrigir Nome, Sobrenome, CPF, e-mail e data de admissão | Permissão de editar usuários (nome técnico PENDENTE) | Conforme a FEAT-USER-004, com registro no histórico |
| Transferir usuário | `users.users.transfer` | Conforme a [FEAT-USER-005](../../03-modulos/usuarios/features/feat-user-005-transferencia-de-usuario.md) |
| Inativar usuário | `users.users.inactivate` | Conforme a [FEAT-USER-006](../../03-modulos/usuarios/features/feat-user-006-inativacao-de-usuario.md) |
| Reativar usuário | Permissão de reativação (nome técnico PENDENTE) | Fluxo próprio, ainda sem feature |
| Definir perfil de acesso | Permissão de vincular perfil ao usuário | Conforme a [FEAT-USER-011](../../03-modulos/usuarios/features/feat-user-011-vinculo-de-perfil-ao-usuario.md) |
| Alterar permissões | Permissão de vincular permissões ao perfil | Conforme a [FEAT-USER-010](../../03-modulos/usuarios/features/feat-user-010-vinculo-de-permissoes-ao-perfil.md) |
| Abrir o menu Vínculos e cada tipo de vínculo | As permissões de ver ou editar cada tipo de vínculo | Conforme a seção 6 da [Matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md) (status: em revisão) |
| Visualizar histórico | Permissão de consultar o histórico | Conforme a [FEAT-USER-007](../../03-modulos/usuarios/features/feat-user-007-historico-de-usuarios-e-perfis.md) |

> **PENDENTE:** definir se outros colaboradores com `users.invitations.create` no mesmo escopo também podem ver, reenviar e cancelar os convites de quem convidou (FEAT-USER-012 e contrato de Usuários).

> **PENDENTE:** o contrato de Usuários ainda não define a permissão nem a operação de edição de outro usuário e de reativação.

## 15. Principais dependências do módulo

| Funcionalidade | Depende de |
|---|---|
| Convite de funcionário | Colaborador com a permissão de convite e propriedade, setor e cargo cadastrados. |
| Envio do convite | E-mail, propriedade, setor, cargo e data de admissão preenchidos. |
| Reenvio e cancelamento do convite | Convite enviado pelo mesmo colaborador, na situação convidado ou convite expirado. |
| Primeiro acesso | Senha temporária válida, recebida no e-mail de primeiro acesso. |
| Autocadastro | Troca de senha concluída no primeiro acesso. |
| Endereço automático | Consulta do CEP ao ViaCEP pelo Serviço de Usuários, com preenchimento manual em caso de falha (ADR-027). |
| Foto de perfil | Serviço de Arquivos, com verificação e armazenamento. |
| Vínculo do usuário | Propriedade, setor e cargo indicados no convite; o gestor responsável é derivado da estrutura. |
| Perfil de acesso | Perfis e permissões previamente cadastrados. |
| Arquivos do usuário | Usuário cadastrado. |
| Consulta avançada | Dados cadastrados e filtros definidos. |
| Histórico | Registro das ações realizadas no sistema. |

## 16. Pontos de atenção para o design

Durante a criação das telas, alguns pontos precisam ser considerados:

- o sistema deve diferenciar claramente o convite pendente do usuário ativo;
- quem convidou deve entender se o convite está como convidado ou convite expirado, e quais ações cada situação permite;
- os campos travados pelo escopo da permissão de convite devem aparecer preenchidos e sem edição;
- a data de admissão com ano diferente do ano atual deve exigir confirmação antes de ser aceita;
- o novo usuário deve entender que precisa trocar a senha e concluir o autocadastro antes de usar o aplicativo;
- o usuário não deve ser considerado ativo antes de concluir o autocadastro;
- Nome, Sobrenome, CPF, e-mail e data de admissão devem aparecer somente para leitura no perfil do próprio usuário;
- o histórico deve registrar as alterações dos dados do usuário, inclusive as feitas pelo próprio usuário;
- o usuário deve entender facilmente onde está dentro do módulo;
- as áreas de cadastro, acesso e arquivos precisam estar bem separadas;
- a navegação deve evitar excesso de telas soltas;
- as ações sensíveis, como inativar usuário ou alterar permissão, devem ter confirmação;
- informações restritas devem aparecer apenas para usuários autorizados;
- o módulo deve deixar claro quando uma ação não está disponível por falta de permissão;
- os filtros precisam ser fáceis de encontrar e utilizar;
- o histórico precisa ser acessível nas telas de detalhe;
- os arquivos precisam estar vinculados de forma clara ao usuário, propriedade ou setor correspondente;
- a foto de perfil não deve aparecer nas pastas nem nas listagens de arquivos;
- os status devem ser visualmente identificáveis, sem depender apenas de cor.

## 17. Estados previstos no mapa do módulo

As telas previstas no mapa devem considerar os seguintes estados:

| Estado | Aplicação |
|---|---|
| Carregando | Ao abrir listas, detalhes ou consultas. |
| Lista vazia | Quando não houver registros cadastrados. |
| Nenhum resultado encontrado | Quando a busca não retornar dados. |
| Erro de carregamento | Quando o sistema não conseguir buscar as informações. |
| Sem permissão | Quando o usuário tentar acessar algo restrito. |
| Confirmação da data de admissão | Quando o ano da data de admissão é diferente do ano atual. |
| Convite enviado | Quando o convite é enviado ao novo funcionário. |
| Falha no envio do convite | Quando a emissão da senha ou o envio dos e-mails falha; o convite não aparece como enviado, e o colaborador pode tentar de novo. |
| Convite reenviado | Quando quem convidou envia o convite novamente. |
| Convite cancelado | Quando quem convidou cancela o convite. |
| Convite expirado | Quando a senha temporária vence, 24 horas depois do envio, sem ter sido trocada. |
| Senha temporária vencida | Quando o convidado tenta entrar com a senha temporária correta, mas vencida. |
| Troca de senha obrigatória | Quando o novo usuário entra pela primeira vez com a senha temporária. |
| Cadastro pendente | Quando o novo usuário ainda não concluiu o autocadastro e o aplicativo está bloqueado. |
| CEP não encontrado | Quando o CEP não é encontrado ou a consulta falha, e o endereço passa a ser preenchido manualmente. |
| Foto recusada | Quando a foto de perfil é recusada na verificação de conteúdo; o autocadastro pode ser concluído sem foto. |
| Autocadastro concluído | Quando o novo usuário conclui o autocadastro e passa a ativo. |
| Alteração salva | Após edição de dados. |
| Arquivo enviado | Após upload realizado com sucesso. |
| Ação confirmada | Após inativação, alteração de permissão ou vínculo. |

## 18. Sugestão de ordem para desenvolvimento das telas no design

Para facilitar o desenho no Figma, a ordem recomendada é:

1. Tela inicial do módulo.
2. Formulário de convite.
3. Lista de convites pendentes, com reenvio e cancelamento.
4. Troca de senha no primeiro acesso.
5. Autocadastro.
6. Dados do próprio perfil.
7. Lista de usuários.
8. Detalhe do usuário.
9. Edição de usuário.
10. Histórico do usuário.
11. Lista de propriedades.
12. Cadastro/detalhe de propriedade.
13. Lista de setores e cargos.
14. Lista de perfis.
15. Cadastro de perfil.
16. Matriz de permissões.
17. Lista de arquivos.
18. Upload de arquivo.
19. Detalhe do arquivo.
20. Consulta avançada.
21. Estados de erro, vazio, sucesso e sem permissão.

## 19. Entregável esperado no design

A documentação de Mapa do Módulo deve gerar os seguintes entregáveis:

- estrutura textual do módulo;
- mapa visual no FigJam;
- hierarquia de telas;
- lista de áreas principais;
- lista de telas previstas;
- relação entre convite, primeiro acesso e autocadastro;
- relação entre funcionalidades;
- dependências entre cadastros, acessos e arquivos;
- base para criação dos fluxos de usuário;
- base para criação dos wireframes;
- base para definição da matriz de permissões;
- base para alinhamento com desenvolvimento.

## 20. Resumo final

O Mapa do Módulo organiza a estrutura do módulo Gestão de Cadastros, Acessos e Arquivos dentro do S.U.R.A., definindo suas áreas principais, telas internas, ações, dependências e caminhos de navegação.

Com o cadastro por convite, o módulo passa a considerar três etapas principais: o convite enviado por quem tem a permissão de convite, o primeiro acesso com troca obrigatória da senha temporária e o autocadastro feito pelo próprio usuário.

Essa separação é essencial para garantir que o processo seja claro, rastreável e seguro, evitando que um usuário com convite ou cadastro pendente seja confundido com um usuário ativo no sistema.

Essa documentação será usada como base para o design das telas, construção dos fluxos, definição das permissões, criação dos wireframes e alinhamento com o desenvolvimento.

## Referências

- [Fluxos principais do usuário de Estrutura Organizacional](../userflows/fluxos-principais-do-usuario-estrutura-organizacional.md)
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md)
- [Módulo — Estrutura Organizacional](../../00-governanca/areas/modulo-estrutura-organizacional.md), com o índice completo do módulo

---

**Área:** [UX/UI](../../00-governanca/areas/area-ux-ui.md) · **Módulo:** [Estrutura Organizacional](../../00-governanca/areas/modulo-estrutura-organizacional.md)
