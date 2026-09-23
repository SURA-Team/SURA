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
atualizado_em: 2026-09-21
aprovado_por:
aprovado_em:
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
│   ├── Pré-cadastro
│   ├── Aprovação de Pré-Cadastro
│   └── Cadastro efetivo
├── Estrutura Organizacional
├── Perfis e Permissões
├── Controle de Arquivos
└── Consultas
```

## 6. Mapa detalhado do módulo

### 6.1 Estrutura Organizacional

A área de Estrutura Organizacional organiza as informações relacionadas à composição da empresa dentro do sistema, como propriedades, setores, cargos, vínculos e hierarquias.

Essa área é importante porque o cadastro efetivo do usuário depende do vínculo correto com propriedade, setor, cargo e gestor responsável.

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
| Cadastro de setor | Criar novo setor dentro da estrutura. |
| Edição de setor | Atualizar informações de um setor existente. |
| Lista de cargos | Exibir cargos existentes. |
| Cadastro de cargo | Criar novo cargo. |
| Edição de cargo | Atualizar informações de um cargo existente. |
| Hierarquia organizacional | Visualizar relações entre propriedades, setores, cargos, gestores e usuários. |

### 6.2 Perfis e Permissões

A área de Perfis e Permissões controla o acesso dos usuários às funcionalidades do sistema.

Essa área define quem pode visualizar, criar, editar, excluir, aprovar, anexar, baixar ou consultar determinadas informações.

No fluxo de cadastro de usuários, os perfis e permissões são importantes porque o gerente deve ter acesso ao pré-cadastro, enquanto o RH deve ter acesso à aprovação e finalização do cadastro efetivo.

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
| Edição de perfil | Alterar permissões de um perfil existente. |
| Matriz de permissões | Visualizar e controlar permissões por módulo, funcionalidade e ação. |
| Usuários vinculados ao perfil | Exibir quais usuários utilizam determinado perfil. |
| Histórico de permissões | Registrar alterações feitas nos acessos. |

### 6.3 Controle de Arquivos

A área de Controle de Arquivos centraliza os documentos e arquivos vinculados a usuários, propriedades, setores ou processos internos.

No fluxo de pré-cadastro, os arquivos podem estar relacionados aos documentos enviados inicialmente pelo gerente ou anexados posteriormente pelo RH, conforme regra definida para o sistema.

```text
Controle de Arquivos
├── Lista de arquivos
├── Upload de arquivo
├── Detalhe do arquivo
├── Arquivos por pré-cadastro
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
| Arquivos por pré-cadastro | Exibir arquivos vinculados a um pré-cadastro em análise. |
| Arquivos por usuário | Exibir arquivos relacionados a um usuário cadastrado oficialmente. |
| Arquivos por propriedade | Exibir arquivos relacionados a uma propriedade específica. |
| Histórico do arquivo | Exibir ações realizadas sobre o arquivo. |

### 6.4 Consultas

A área de Consultas permite localizar informações cadastradas no módulo de forma rápida e organizada.

As consultas devem contemplar tanto registros oficiais quanto registros em andamento, como pré-cadastros pendentes, devolvidos ou aprovados.

```text
Consultas
├── Consulta de pré-cadastros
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
    ├── Status do pré-cadastro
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
| Consulta de pré-cadastros | Buscar pré-cadastros por status, responsável, propriedade ou dados do usuário. |
| Consulta de usuários | Buscar usuários cadastrados oficialmente no sistema. |
| Consulta de propriedades | Buscar propriedades cadastradas. |
| Consulta de cargos | Buscar cargos disponíveis. |
| Consulta de setores | Buscar setores da estrutura. |
| Consulta de perfis | Buscar perfis de acesso. |
| Consulta de arquivos | Buscar arquivos vinculados a usuários, pré-cadastros, propriedades ou setores. |
| Filtros avançados | Refinar resultados conforme critérios específicos. |

### 6.5 Gestão de Usuários

A área de Gestão de Usuários concentra as funcionalidades relacionadas ao pré-cadastro, aprovação, cadastro efetivo, edição, consulta, ativação, inativação e acompanhamento dos usuários do sistema.

O cadastro de usuário será iniciado por meio de um pré-cadastro preenchido pelo gerente responsável. Após o preenchimento, o gerente envia as informações para análise do RH, que será responsável por conferir os dados e aprovar, devolver para ajuste ou reprovar o pré-cadastro.

Somente após a aprovação do RH o cadastro poderá seguir como cadastro efetivo dentro do S.U.R.A.

```text
Gestão de Usuários
├── Pré-cadastro de usuário
│   ├── Formulário de pré-cadastro
│   ├── Preenchimento pelo gerente
│   ├── Salvar como rascunho
│   ├── Envio para análise do RH
│   ├── Correção de pré-cadastro devolvido
│   ├── Status do pré-cadastro
│   │   ├── Rascunho
│   │   ├── Enviado
│   │   ├── Em análise
│   │   ├── Devolvido para ajuste
│   │   ├── Aprovado
│   │   └── Reprovado
│   └── Histórico do pré-cadastro
├── Aprovação de pré-cadastro
│   ├── Lista de pré-cadastros pendentes
│   ├── Detalhe do pré-cadastro
│   ├── Conferência dos dados
│   ├── Aprovar pré-cadastro
│   ├── Devolver para ajuste
│   ├── Reprovar pré-cadastro
│   └── Registro da decisão do RH
├── Cadastro efetivo do usuário
│   ├── Geração do cadastro após aprovação
│   ├── Complemento de dados pelo RH
│   ├── Vínculo com propriedade
│   ├── Vínculo com setor
│   ├── Vínculo com cargo
│   ├── Vínculo com gestor responsável
│   ├── Definição de perfil de acesso
│   └── Ativação do usuário no sistema
├── Lista de usuários
├── Detalhe do usuário
├── Edição de usuário
├── Status do usuário
│   ├── Ativo
│   ├── Inativo
│   ├── Pendente
│   └── Bloqueado
├── Perfil de acesso do usuário
├── Arquivos vinculados ao usuário
└── Histórico do usuário
```

#### Telas previstas — Gestão de Usuários

| Tela | Objetivo |
|---|---|
| Lista de pré-cadastros | Exibir os pré-cadastros enviados, pendentes, aprovados, devolvidos ou reprovados. |
| Formulário de pré-cadastro | Permitir que o gerente preencha as informações iniciais do usuário. |
| Rascunho de pré-cadastro | Permitir que o gerente salve o preenchimento antes de enviar ao RH. |
| Detalhe do pré-cadastro | Exibir as informações preenchidas pelo gerente para análise. |
| Aprovação de pré-cadastro | Permitir que o RH aprove, devolva para ajuste ou reprove o pré-cadastro. |
| Ajuste de pré-cadastro | Permitir que o gerente corrija informações devolvidas pelo RH. |
| Cadastro efetivo do usuário | Consolidar o cadastro aprovado e permitir complemento de dados pelo RH. |
| Lista de usuários | Exibir os usuários cadastrados oficialmente no sistema. |
| Detalhe do usuário | Exibir as informações completas de um usuário cadastrado. |
| Edição de usuário | Permitir alteração de dados cadastrais conforme permissão. |
| Histórico do usuário | Exibir registros de alterações, aprovações e movimentações. |
| Arquivos do usuário | Exibir documentos e arquivos vinculados ao cadastro. |

## 7. Status do pré-cadastro

| Status | Significado |
|---|---|
| Rascunho | O gerente iniciou o preenchimento, mas ainda não enviou ao RH. |
| Enviado | O gerente enviou o pré-cadastro para análise. |
| Em análise | O RH está conferindo as informações. |
| Devolvido para ajuste | O RH encontrou alguma inconsistência e devolveu ao gerente. |
| Aprovado | O RH validou as informações e liberou o cadastro efetivo. |
| Reprovado | O RH recusou o pré-cadastro por inconsistência ou impossibilidade de continuidade. |

## 8. Status do usuário

Após o cadastro efetivo, o usuário pode possuir os seguintes status:

| Status | Significado |
|---|---|
| Ativo | Usuário cadastrado e liberado para acessar o sistema. |
| Pendente | Usuário cadastrado, mas ainda aguardando alguma configuração ou liberação. |
| Inativo | Usuário sem acesso ao sistema, mas com registro mantido. |
| Bloqueado | Usuário com acesso temporariamente bloqueado por regra administrativa ou segurança. |

## 9. Relação entre áreas do módulo

O módulo possui áreas interligadas. Algumas funcionalidades dependem de informações cadastradas em outras partes da estrutura.

### 9.1 Pré-cadastro de usuário

```text
Pré-cadastro
├── Dados iniciais do usuário
├── Propriedade indicada
├── Setor indicado
├── Cargo indicado
├── Gerente responsável pelo envio
├── Arquivos anexados, se aplicável
├── Status do pré-cadastro
└── Histórico de análise
```

### 9.2 Cadastro efetivo do usuário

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

Para que o cadastro efetivo seja concluído, o sistema precisa ter previamente definidos:

- propriedades;
- setores;
- cargos;
- perfis de acesso;
- permissões;
- tipos de arquivos, quando aplicável.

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

Um perfil chamado RH pode permitir análise e aprovação de pré-cadastros, cadastro de usuários e edição de dados. Já um perfil chamado Gerente Operacional pode permitir criação e acompanhamento dos pré-cadastros da sua unidade.

### 9.4 Arquivos

Os arquivos podem estar vinculados a diferentes entidades dentro do sistema.

```text
Arquivo
├── Pré-cadastro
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
    │   ├── Pré-cadastros
    │   ├── Aprovação RH
    │   └── Usuários cadastrados
    ├── Estrutura Organizacional
    ├── Perfis e Permissões
    ├── Arquivos
    └── Consultas
```

## 11. Ações principais por área

### 11.1 Pré-cadastro

| Ação | Descrição |
|---|---|
| Criar pré-cadastro | Iniciar o preenchimento de um novo pré-cadastro de usuário. |
| Salvar rascunho | Permitir que o gerente salve as informações antes do envio. |
| Editar rascunho | Alterar informações enquanto o pré-cadastro ainda não foi enviado. |
| Enviar para análise | Encaminhar o pré-cadastro ao RH. |
| Corrigir pré-cadastro devolvido | Permitir ajuste após devolução do RH. |
| Reenviar para análise | Enviar novamente após correções. |
| Visualizar status | Acompanhar a situação do pré-cadastro. |
| Visualizar histórico | Consultar movimentações do pré-cadastro. |

### 11.2 Aprovação RH

| Ação | Descrição |
|---|---|
| Visualizar pré-cadastros pendentes | Consultar pré-cadastros aguardando análise. |
| Conferir dados | Validar informações preenchidas pelo gerente. |
| Aprovar pré-cadastro | Confirmar que as informações estão corretas. |
| Devolver para ajuste | Solicitar correção ao gerente. |
| Reprovar pré-cadastro | Recusar o pré-cadastro quando não for possível seguir. |
| Informar motivo | Registrar motivo da devolução ou reprovação. |
| Visualizar histórico | Consultar decisões e movimentações anteriores. |

### 11.3 Cadastro efetivo de usuário

| Ação | Descrição |
|---|---|
| Gerar cadastro efetivo | Criar ou liberar o cadastro oficial após aprovação do RH. |
| Complementar dados | Adicionar informações necessárias ao cadastro oficial. |
| Vincular propriedade | Associar usuário a uma unidade/hotel. |
| Vincular setor | Associar usuário a um setor. |
| Vincular cargo | Associar usuário a um cargo. |
| Vincular gestor | Associar usuário ao gestor responsável. |
| Definir perfil de acesso | Determinar permissões do usuário no sistema. |
| Ativar usuário | Liberar acesso, conforme regra definida. |
| Visualizar usuário | Consultar dados de um usuário cadastrado. |
| Editar usuário | Alterar dados cadastrais. |
| Inativar usuário | Remover acesso do usuário sem apagar o registro. |
| Reativar usuário | Liberar acesso novamente, se permitido. |
| Visualizar histórico | Consultar alterações realizadas no cadastro. |

### 11.4 Estrutura Organizacional

| Ação | Descrição |
|---|---|
| Visualizar propriedade | Consultar dados da propriedade. |
| Cadastrar propriedade | Criar nova propriedade no sistema. |
| Editar propriedade | Atualizar dados da propriedade. |
| Cadastrar setor | Criar novo setor. |
| Editar setor | Atualizar informações de setor. |
| Cadastrar cargo | Criar novo cargo. |
| Editar cargo | Atualizar informações de cargo. |
| Visualizar hierarquia | Consultar vínculos entre usuários, cargos, setores e propriedades. |

### 11.5 Perfis e Permissões

| Ação | Descrição |
|---|---|
| Visualizar perfil | Consultar perfil de acesso. |
| Criar perfil | Criar novo perfil de permissão. |
| Editar perfil | Alterar permissões de um perfil. |
| Vincular usuário ao perfil | Associar usuários a determinado perfil. |
| Remover usuário do perfil | Remover associação entre usuário e perfil. |
| Visualizar matriz de permissões | Consultar permissões disponíveis. |
| Alterar permissões | Liberar ou restringir ações dentro do sistema. |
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
| Vincular arquivo | Associar arquivo a pré-cadastro, usuário, propriedade ou setor. |
| Consultar histórico | Visualizar ações realizadas no arquivo. |

### 11.7 Consultas

| Ação | Descrição |
|---|---|
| Buscar registro | Localizar informações cadastradas. |
| Consultar pré-cadastro | Localizar pré-cadastros por status ou responsável. |
| Aplicar filtros | Refinar resultados conforme critérios. |
| Limpar filtros | Remover filtros aplicados. |
| Abrir detalhe | Acessar a página detalhada do item encontrado. |
| Exportar resultado | Exportar lista, caso permitido. |

## 12. Hierarquia de telas

### Nível 1 — Entrada do módulo

- Gestão de Cadastros, Acessos e Arquivos.

Essa é a área principal do módulo, acessada pelo menu do S.U.R.A.

### Nível 2 — Áreas principais

- Pré-cadastros;
- Aprovação RH;
- Usuários;
- Estrutura Organizacional;
- Perfis e Permissões;
- Arquivos;
- Consultas.

Essas áreas representam os grandes grupos funcionais do módulo.

### Nível 3 — Telas internas

- Lista;
- Cadastro;
- Pré-cadastro;
- Detalhe;
- Edição;
- Aprovação;
- Histórico;
- Filtros;
- Upload;
- Matriz de permissões.

Essas são as telas utilizadas para executar as ações específicas.

## 13. Mapa visual simplificado

```text
Gestão de Cadastros, Acessos e Arquivos
├── Usuários
│   ├── Pré-cadastros
│   │   ├── Criar pré-cadastro
│   │   ├── Salvar rascunho
│   │   ├── Enviar para análise
│   │   ├── Corrigir pré-cadastro devolvido
│   │   ├── Reenviar para análise
│   │   └── Visualizar histórico do pré-cadastro
│   ├── Aprovação RH
│   │   ├── Visualizar pré-cadastros pendentes
│   │   ├── Conferir dados enviados
│   │   ├── Aprovar pré-cadastro
│   │   ├── Devolver para ajuste
│   │   ├── Reprovar pré-cadastro
│   │   └── Registrar decisão
│   ├── Cadastro efetivo
│   │   ├── Gerar cadastro após aprovação
│   │   ├── Complementar dados do usuário
│   │   ├── Vincular propriedade
│   │   ├── Vincular setor
│   │   ├── Vincular cargo
│   │   ├── Vincular gestor
│   │   ├── Definir perfil de acesso
│   │   └── Ativar usuário
│   ├── Listar usuários
│   ├── Visualizar usuário
│   ├── Editar usuário
│   ├── Inativar usuário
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
├── Arquivos
│   ├── Listar arquivos
│   ├── Enviar arquivo
│   ├── Visualizar arquivo
│   ├── Arquivos por pré-cadastro
│   ├── Arquivos por usuário
│   ├── Categorizar arquivo
│   ├── Vincular arquivo
│   ├── Baixar arquivo
│   ├── Substituir arquivo
│   └── Histórico do arquivo
└── Consultas
    ├── Consultar pré-cadastros
    ├── Consultar usuários
    ├── Consultar propriedades
    ├── Consultar setores
    ├── Consultar cargos
    ├── Consultar perfis
    ├── Consultar arquivos
    └── Filtros avançados
```

## 14. Permissões iniciais do fluxo

| Ação | Gerente | RH | Administrador |
|---|---|---|---|
| Criar pré-cadastro | Sim | Sim | Sim |
| Editar pré-cadastro em rascunho | Sim | Sim | Sim |
| Enviar pré-cadastro para análise | Sim | Sim | Sim |
| Visualizar pré-cadastros da sua unidade | Sim | Sim | Sim |
| Visualizar todos os pré-cadastros | Não | Sim | Sim |
| Aprovar pré-cadastro | Não | Sim | Sim |
| Devolver pré-cadastro para ajuste | Não | Sim | Sim |
| Reprovar pré-cadastro | Não | Sim | Sim |
| Complementar cadastro efetivo | Não | Sim | Sim |
| Definir perfil de acesso | Não | Sim/Restrito | Sim |
| Alterar permissões | Não | Não/Restrito | Sim |
| Inativar usuário | Não | Sim/Restrito | Sim |
| Visualizar histórico | Parcial | Sim | Sim |

## 15. Principais dependências do módulo

| Funcionalidade | Depende de |
|---|---|
| Pré-cadastro de usuário | Gerente com permissão para iniciar cadastro. |
| Envio do pré-cadastro | Campos obrigatórios preenchidos. |
| Aprovação do pré-cadastro | Análise e validação do RH. |
| Devolução do pré-cadastro | Motivo informado pelo RH. |
| Reenvio do pré-cadastro | Correção feita pelo gerente. |
| Cadastro efetivo do usuário | Pré-cadastro aprovado. |
| Vínculo do usuário | Propriedade, setor, cargo e gestor responsável. |
| Perfil de acesso | Perfis e permissões previamente cadastrados. |
| Arquivos do pré-cadastro | Pré-cadastro criado ou enviado. |
| Arquivos do usuário | Usuário cadastrado oficialmente. |
| Consulta avançada | Dados cadastrados e filtros definidos. |
| Histórico | Registro das ações realizadas no sistema. |

## 16. Pontos de atenção para o design

Durante a criação das telas, alguns pontos precisam ser considerados:

- o sistema deve diferenciar claramente pré-cadastro de cadastro efetivo;
- o gerente deve entender quando o pré-cadastro está em rascunho, enviado, devolvido ou aprovado;
- o RH deve ter uma tela clara para análise dos pré-cadastros pendentes;
- a ação de aprovar, devolver ou reprovar deve ser objetiva e segura;
- toda devolução ou reprovação deve exigir motivo;
- o histórico deve registrar as movimentações do pré-cadastro e do cadastro efetivo;
- o usuário não deve ser considerado oficialmente cadastrado antes da aprovação do RH;
- o cadastro efetivo deve herdar informações do pré-cadastro aprovado;
- o RH deve conseguir complementar informações após aprovação;
- o usuário deve entender facilmente onde está dentro do módulo;
- as áreas de cadastro, acesso e arquivos precisam estar bem separadas;
- a navegação deve evitar excesso de telas soltas;
- as ações sensíveis, como inativar usuário ou alterar permissão, devem ter confirmação;
- informações restritas devem aparecer apenas para usuários autorizados;
- o módulo deve deixar claro quando uma ação não está disponível por falta de permissão;
- os filtros precisam ser fáceis de encontrar e utilizar;
- o histórico precisa ser acessível nas telas de detalhe;
- os arquivos precisam estar vinculados de forma clara ao pré-cadastro, usuário, propriedade ou setor correspondente;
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
| Rascunho salvo | Quando o gerente salva o pré-cadastro sem enviar. |
| Pré-cadastro enviado | Quando o gerente envia o pré-cadastro para análise do RH. |
| Pré-cadastro em análise | Quando o RH inicia a conferência das informações. |
| Pré-cadastro devolvido | Quando o RH solicita correção ao gerente. |
| Pré-cadastro aprovado | Quando o RH valida as informações. |
| Pré-cadastro reprovado | Quando o RH recusa o pré-cadastro. |
| Cadastro efetivo criado | Quando o cadastro oficial é gerado após aprovação. |
| Alteração salva | Após edição de dados. |
| Arquivo enviado | Após upload realizado com sucesso. |
| Ação confirmada | Após inativação, alteração de permissão ou vínculo. |

## 18. Sugestão de ordem para desenvolvimento das telas no design

Para facilitar o desenho no Figma, a ordem recomendada é:

1. Tela inicial do módulo.
2. Lista de pré-cadastros.
3. Formulário de pré-cadastro.
4. Detalhe do pré-cadastro.
5. Tela de aprovação RH.
6. Tela de devolução/reprovação com motivo.
7. Ajuste de pré-cadastro devolvido.
8. Cadastro efetivo do usuário.
9. Lista de usuários.
10. Detalhe do usuário.
11. Edição de usuário.
12. Histórico do usuário.
13. Lista de propriedades.
14. Cadastro/detalhe de propriedade.
15. Lista de setores e cargos.
16. Lista de perfis.
17. Cadastro de perfil.
18. Matriz de permissões.
19. Lista de arquivos.
20. Upload de arquivo.
21. Detalhe do arquivo.
22. Consulta avançada.
23. Estados de erro, vazio, sucesso e sem permissão.

## 19. Entregável esperado no design

A documentação de Mapa do Módulo deve gerar os seguintes entregáveis:

- estrutura textual do módulo;
- mapa visual no FigJam;
- hierarquia de telas;
- lista de áreas principais;
- lista de telas previstas;
- relação entre pré-cadastro, aprovação e cadastro efetivo;
- relação entre funcionalidades;
- dependências entre cadastros, acessos e arquivos;
- base para criação dos fluxos de usuário;
- base para criação dos wireframes;
- base para definição da matriz de permissões;
- base para alinhamento com desenvolvimento.

## 20. Resumo final

O Mapa do Módulo organiza a estrutura do módulo Gestão de Cadastros, Acessos e Arquivos dentro do S.U.R.A., definindo suas áreas principais, telas internas, ações, dependências e caminhos de navegação.

Com o ajuste do fluxo de cadastro, o módulo passa a considerar três etapas principais: pré-cadastro preenchido pelo gerente, aprovação realizada pelo RH e cadastro efetivo do usuário.

Essa separação é essencial para garantir que o processo seja claro, rastreável e seguro, evitando que um usuário em pré-cadastro seja confundido com um usuário oficialmente cadastrado no sistema.

Essa documentação será usada como base para o design das telas, construção dos fluxos, definição das permissões, criação dos wireframes e alinhamento com o desenvolvimento.

## Referências

- [Fluxos principais do usuário de Estrutura Organizacional](../userflows/fluxos-principais-do-usuario-estrutura-organizacional.md)
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md)
- [Módulo — Estrutura Organizacional](../../00-governanca/areas/modulo-estrutura-organizacional.md), com o índice completo do módulo

---

**Área:** [UX/UI](../../00-governanca/areas/area-ux-ui.md) · **Módulo:** [Estrutura Organizacional](../../00-governanca/areas/modulo-estrutura-organizacional.md)
