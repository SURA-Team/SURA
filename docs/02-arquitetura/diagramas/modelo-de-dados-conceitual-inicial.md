---
tipo: referencia
status: em-revisao
area: arquitetura
atualizado_em: 2026-10-07
aprovado_por:
aprovado_em:
tags:
  - tipo/referencia
  - status/em-revisao
  - area/arquitetura
---

# Modelo de Dados Conceitual Inicial

**S.U.R.A. — Gestão de Cadastros, Acessos e Arquivos**

> **Fonte original:** [Google Docs](https://docs.google.com/document/d/1aqO8wNUJhsvyZ4Ic2-biB0YAAWap6AOGW4QkGbZPltA/edit)
>
> Este arquivo é uma conversão da fonte original para Markdown. O conteúdo conceitual, as tabelas e os relacionamentos foram preservados; os diagramas textuais foram mantidos em blocos editáveis.
>
> As regras, cardinalidades e pendências registradas refletem a fonte original. Em caso de divergência, prevalecem as regras de negócio e demais documentos vigentes do repositório.
>
> **Atualização de 2026-10-07 (subtask 041.6 da TASK-DOC-041):** o pré-cadastro enviado ao RH e a aprovação do RH, previstos na fonte original, foram substituídos pelo cadastro por convite, por decisão de Eduardo Kipper de 2026-10-06, registrada na [TASK-DOC-041](../../09-tasks/documentacao/task-doc-041-atualizar-acervo-para-cadastro-por-convite.md). Este modelo passou a representar o Convite e as situações do usuário desse fluxo. O comportamento está na [FEAT-USER-012](../../03-modulos/usuarios/features/feat-user-012-convite-de-funcionario.md), na [FEAT-USER-013](../../03-modulos/usuarios/features/feat-user-013-autocadastro-no-primeiro-acesso.md) e na [FEAT-AUTH-009](../../03-modulos/autenticacao-e-acessos/features/feat-auth-009-primeiro-acesso-com-senha-temporaria.md).

## 1. Nome da documentação

Modelo de Dados Conceitual Inicial

## 2. Módulo relacionado

Gestão de Cadastros, Acessos e Arquivos

## 3. Objetivo da documentação

O objetivo desta documentação é representar, em nível conceitual, as principais entidades do módulo Gestão de Cadastros, Acessos e Arquivos e como elas se relacionam dentro do S.U.R.A.

Este modelo não tem como finalidade detalhar banco de dados, tabelas técnicas, tipos de campos, APIs ou regras de implementação. O foco é organizar a lógica principal das informações que sustentam o módulo, servindo como base para o design das telas, fluxos, permissões, validações e alinhamento com desenvolvimento.

O modelo parte da estrutura definida no Mapa do Módulo, que organiza o módulo em Gestão de Usuários, Estrutura Organizacional, Perfis e Permissões, Controle de Arquivos e Consultas. O Mapa do Módulo previa três etapas no cadastro de usuário: pré-cadastro preenchido pelo gerente, aprovação pelo RH e cadastro efetivo. Por decisão de Eduardo Kipper de 2026-10-06, essas etapas foram substituídas pelo cadastro por convite: quem tem a permissão de convite envia o convite, e o próprio funcionário troca a senha temporária e faz o autocadastro.

## 4. Escopo do modelo conceitual

Este modelo contempla as entidades principais necessárias para representar:

- convite de funcionário;
- primeiro acesso e autocadastro pelo próprio funcionário;
- cadastro do usuário e seus dados pessoais;
- estrutura organizacional;
- propriedades;
- setores;
- cargos;
- vínculos organizacionais;
- gestores;
- perfis de acesso;
- permissões;
- arquivos;
- histórico e auditoria;
- consultas e relatórios.

O documento de casos de uso da Estrutura Organizacional reforça a presença de entidades como propriedades, setores, cargos, hierarquia, vínculos organizacionais, histórico/auditoria e relatórios, além das ações de listar, consultar, cadastrar, editar, ativar, inativar, excluir, vincular, transferir, validar e exportar informações organizacionais.

## 5. Visão geral das entidades principais

```text
Gestão de Cadastros, Acessos e Arquivos
│
├── Convite
├── Usuário
├── Propriedade
├── Setor
├── Cargo
├── Gestor Responsável
├── Vínculo Organizacional
├── Hierarquia Organizacional
├── Perfil de Acesso
├── Permissão
├── Arquivo
├── Histórico/Auditoria
└── Consulta/Relatório
```

## 6. Entidades conceituais

### 6.1 Convite

O Convite representa a etapa inicial do cadastro de um funcionário. Ele é enviado por quem tem a permissão de convite, como um gerente de hotel, um gerente de setor da sede, a direção ou o administrador, conforme o escopo da permissão (ADR-007). Não há aprovação do RH. Fonte: decisão de Eduardo Kipper de 2026-10-06, registrada na [TASK-DOC-041](../../09-tasks/documentacao/task-doc-041-atualizar-acervo-para-cadastro-por-convite.md).

#### Representa

O registro de um novo funcionário que ainda não concluiu o primeiro acesso.

#### Informações conceituais principais

| Informação | Descrição |
| --- | --- |
| E-mail | E-mail do funcionário, usado no login. |
| Propriedade | Unidade/hotel do vínculo oficial. |
| Setor | Setor do vínculo oficial. |
| Cargo | Cargo do vínculo oficial. |
| Data de admissão | Data de contratação, de 01/01/2000 até hoje. |
| Quem convidou | Colaborador que enviou o convite. |
| Data de envio e validade | Momento do envio e fim da validade da senha temporária, 24 horas depois. |
| Histórico de movimentações | Envio, reenvio, cancelamento e expiração. |

#### Situações previstas

| Situação | Significado |
| --- | --- |
| Convidado | Convite enviado; senha temporária ainda não trocada. |
| Convite expirado | Senha temporária vencida sem uso; o convite pode ser reenviado. |
| Convite cancelado | Convite encerrado por quem convidou. |

Depois da troca da senha temporária, o convite deixa de estar pendente e o usuário passa à situação cadastro pendente, conforme a seção 6.3.

### 6.2 Aprovação de Pré-cadastro (descontinuada)

A fonte original previa a análise do pré-cadastro pelo RH, com aprovação, devolução e reprovação. Essa entidade foi descontinuada em 2026-10-06 pelo cadastro por convite, que não tem aprovação. A seção é mantida apenas para preservar a numeração do documento.

### 6.3 Usuário

O Usuário representa a pessoa cadastrada no S.U.R.A. Ele é registrado no envio do convite e completa os próprios dados no autocadastro do primeiro acesso.

O vínculo oficial e a data de admissão vêm do convite; nome, sobrenome, CPF, telefone, endereço e foto vêm do autocadastro (FEAT-USER-013); o gestor é derivado da estrutura (`RN-ORG-113`); e o perfil de acesso é atribuído conforme a FEAT-USER-011.

#### Representa

Uma pessoa cadastrada oficialmente no sistema.

#### Informações conceituais principais

| Informação | Descrição |
| --- | --- |
| Dados pessoais | Nome, sobrenome, CPF, telefone, endereço e foto, informados pelo próprio usuário no autocadastro. |
| Convite de origem | Convite que originou o usuário, com quem convidou e a data de admissão. |
| Propriedade vinculada | Unidade/hotel à qual o usuário pertence. |
| Setor vinculado | Setor onde o usuário atua. |
| Cargo vinculado | Cargo ocupado pelo usuário. |
| Gestor responsável | Gestor associado ao usuário. |
| Perfil de acesso | Perfil que define suas permissões. |
| Status do usuário | Situação do usuário no sistema. |
| Arquivos vinculados | Documentos associados ao usuário. |
| Histórico do usuário | Registro do convite, do autocadastro, das alterações e das movimentações. |

#### Status previstos

| Status | Significado |
| --- | --- |
| Convidado | Convite enviado; o usuário ainda não trocou a senha temporária. |
| Cadastro pendente | Senha trocada; autocadastro ainda não concluído. |
| Ativo | Autocadastro concluído; usuário liberado para usar o sistema conforme as permissões. |
| Convite expirado | Senha temporária vencida sem uso. |
| Convite cancelado | Convite encerrado por quem convidou. |
| Inativo | Usuário sem acesso ao sistema, mas com registro mantido. |
| Bloqueado | Usuário com acesso temporariamente bloqueado. |

As cinco primeiras situações vêm da decisão de Eduardo Kipper de 2026-10-06, registrada na [TASK-DOC-041](../../09-tasks/documentacao/task-doc-041-atualizar-acervo-para-cadastro-por-convite.md); inativo e bloqueado vêm da fonte original.

### 6.4 Propriedade

A Propriedade representa uma unidade, hotel ou local organizacional ao qual usuários, setores e vínculos podem estar associados.

No documento de casos de uso, a área de propriedades contempla ações como listar propriedades, consultar propriedade, cadastrar propriedade, editar propriedade, ativar/inativar propriedade, excluir propriedade e consultar usuários da propriedade.

#### Representa

Uma unidade organizacional da empresa dentro do S.U.R.A.

#### Informações conceituais principais

| Informação | Descrição |
| --- | --- |
| Identificação da propriedade | Nome ou referência da unidade. |
| Status da propriedade | Ativa ou inativa. |
| Setores vinculados | Setores associados à propriedade. |
| Usuários vinculados | Usuários alocados na propriedade. |
| Histórico da propriedade | Alterações realizadas no cadastro da propriedade. |

#### Relações principais

```text
Propriedade
│
├── possui Setores
├── possui Usuários vinculados
├── pode estar ligada a Arquivos
└── possui Histórico
```

### 6.5 Setor

O Setor representa uma área interna da estrutura organizacional.

O documento de casos de uso indica ações relacionadas a setores, como listar, consultar, cadastrar, editar, ativar/inativar, excluir, consultar usuários do setor, vincular setor à propriedade e definir responsável pelo setor.

#### Representa

Uma área ou departamento dentro de uma propriedade ou dentro da estrutura organizacional.

#### Informações conceituais principais

| Informação | Descrição |
| --- | --- |
| Nome do setor | Identificação do setor. |
| Propriedade vinculada | Propriedade à qual o setor pertence, quando aplicável. |
| Responsável pelo setor | Usuário responsável pelo setor. |
| Usuários vinculados | Usuários associados ao setor. |
| Status do setor | Ativo ou inativo. |
| Histórico do setor | Alterações feitas no setor. |

#### Relações principais

```text
Setor
│
├── pertence a uma Propriedade
├── possui Usuários
├── pode possuir Responsável
├── pode ter Cargos vinculados
└── possui Histórico
```

### 6.6 Cargo

O Cargo representa a função ocupada por um usuário dentro da estrutura organizacional.

O documento de casos de uso contempla ações de cargos, como listar, consultar, cadastrar, editar, ativar/inativar, excluir, consultar ocupantes do cargo e vincular cargo ao setor.

#### Representa

Uma função ou posição ocupacional dentro da empresa.

#### Informações conceituais principais

| Informação | Descrição |
| --- | --- |
| Nome do cargo | Identificação do cargo. |
| Setor vinculado | Setor ao qual o cargo pode estar associado. |
| Ocupantes do cargo | Usuários associados ao cargo. |
| Status do cargo | Ativo ou inativo. |
| Histórico do cargo | Alterações realizadas no cargo. |

#### Relações principais

```text
Cargo
│
├── pode estar vinculado a um Setor
├── pode possuir Usuários ocupantes
└── possui Histórico
```

### 6.7 Gestor Responsável

O Gestor Responsável representa o usuário que responde por outro usuário, setor, propriedade ou vínculo dentro da hierarquia organizacional.

O Mapa do Módulo já prevê vínculo com gestor responsável no cadastro efetivo do usuário, enquanto os casos de uso de hierarquia e vínculos organizacionais incluem visualizar subordinados de um gestor, consultar cadeia de gestão, vincular usuário ao gestor e alterar gestor do usuário.

#### Representa

Um usuário com responsabilidade de gestão sobre outro usuário ou estrutura.

#### Informações conceituais principais

| Informação | Descrição |
| --- | --- |
| Usuário gestor | Usuário que atua como gestor. |
| Usuários subordinados | Usuários vinculados ao gestor. |
| Setor ou propriedade relacionada | Estrutura onde a relação de gestão ocorre. |
| Histórico de alterações | Mudanças de gestor ou cadeia de gestão. |

#### Relações principais

```text
Gestor Responsável
│
├── é um Usuário
├── pode possuir Usuários subordinados
├── pode estar relacionado a Setor
├── pode estar relacionado a Propriedade
└── participa da Hierarquia Organizacional
```

### 6.8 Vínculo Organizacional

O Vínculo Organizacional representa a associação entre um usuário e elementos da estrutura organizacional, como propriedade, setor, cargo e gestor.

O documento de casos de uso traz ações específicas para vínculos organizacionais, como vincular usuário à propriedade, transferir usuário de propriedade, vincular usuário ao setor, transferir usuário de setor, vincular usuário ao cargo, alterar cargo do usuário, vincular usuário ao gestor, alterar gestor do usuário, encerrar vínculo organizacional, consultar vínculo do usuário, gerenciar múltiplos vínculos e validar compatibilidade dos vínculos.

#### Representa

A ligação formal entre um usuário e sua posição dentro da estrutura organizacional.

#### Informações conceituais principais

| Informação | Descrição |
| --- | --- |
| Usuário vinculado | Usuário associado à estrutura. |
| Propriedade | Propriedade relacionada ao vínculo. |
| Setor | Setor relacionado ao vínculo. |
| Cargo | Cargo relacionado ao vínculo. |
| Gestor | Gestor responsável pelo usuário. |
| Status do vínculo | Ativo, encerrado ou alterado. |
| Histórico do vínculo | Alterações, transferências e encerramentos. |
| Compatibilidade do vínculo | Validação entre propriedade, setor, cargo e gestor. |

#### Relações principais

```text
Usuário
│
└── possui
    │
    └── Vínculo Organizacional
        │
        ├── com Propriedade
        ├── com Setor
        ├── com Cargo
        ├── com Gestor Responsável
        └── com Histórico/Auditoria
```

### 6.9 Hierarquia Organizacional

A Hierarquia Organizacional representa a estrutura de relações entre propriedades, setores, cargos, gestores e usuários.

O documento de casos de uso contempla visualização de hierarquia geral, por propriedade, por setor, por cargo, visualização de subordinados de um gestor, consulta da cadeia de gestão, exportação de organograma e validação de hierarquia.

#### Representa

A organização das relações hierárquicas dentro do S.U.R.A.

#### Informações conceituais principais

| Informação | Descrição |
| --- | --- |
| Propriedade | Unidade analisada na hierarquia. |
| Setor | Setor analisado na hierarquia. |
| Cargo | Cargo analisado na hierarquia. |
| Gestor | Pessoa responsável por uma cadeia de usuários. |
| Subordinados | Usuários relacionados a um gestor. |
| Cadeia de gestão | Relação entre gestores e subordinados. |
| Organograma | Representação visual da hierarquia. |
| Validação de hierarquia | Verificação de consistência das relações. |

#### Relações principais

```text
Hierarquia Organizacional
│
├── organiza Propriedades
├── organiza Setores
├── organiza Cargos
├── relaciona Gestores
├── relaciona Usuários subordinados
└── pode gerar Organograma
```

### 6.10 Perfil de Acesso

O Perfil de Acesso representa um conjunto de permissões atribuídas a um usuário.

O Mapa do Módulo define que a área de Perfis e Permissões controla quem pode visualizar, criar, editar, excluir, aprovar, anexar, baixar ou consultar informações. Também prevê lista de perfis, cadastro, detalhe, edição, matriz de permissões, usuários vinculados ao perfil e histórico de alterações de permissões.

#### Representa

Um agrupamento de permissões que define o que o usuário pode acessar e executar no sistema.

#### Informações conceituais principais

| Informação | Descrição |
| --- | --- |
| Nome do perfil | Identificação do perfil. |
| Descrição | Explicação do uso do perfil. |
| Permissões vinculadas | Conjunto de permissões associadas. |
| Usuários vinculados | Usuários que utilizam o perfil. |
| Histórico de alterações | Mudanças realizadas no perfil. |

#### Relações principais

```text
Perfil de Acesso
│
├── possui Permissões
├── pode estar vinculado a vários Usuários
└── possui Histórico de alterações
```

### 6.11 Permissão

A Permissão representa uma ação autorizada ou restrita dentro do sistema.

No Mapa do Módulo, as permissões são organizadas por módulo, funcionalidade e ação, e controlam acessos como visualizar, criar, editar, excluir, aprovar, anexar, baixar e consultar.

#### Representa

Uma autorização de uso dentro do S.U.R.A.

#### Informações conceituais principais

| Informação | Descrição |
| --- | --- |
| Módulo | Área do sistema à qual a permissão pertence. |
| Funcionalidade | Recurso específico controlado pela permissão. |
| Ação | Ação permitida ou bloqueada. |
| Perfil associado | Perfil que contém essa permissão. |
| Histórico | Registro de alterações na permissão. |

#### Exemplos de ações

- Visualizar;
- Criar;
- Editar;
- Excluir;
- Aprovar;
- Devolver;
- Reprovar;
- Anexar arquivo;
- Baixar arquivo;
- Exportar;
- Inativar;
- Reativar.

### 6.12 Arquivo

O Arquivo representa um documento ou anexo relacionado a um usuário, propriedade, setor ou processo interno. A foto de perfil do usuário também é um arquivo, mas não aparece em pastas nem em listagens.

O Mapa do Módulo define que o Controle de Arquivos centraliza documentos vinculados a usuários, propriedades, setores ou processos internos, podendo contemplar arquivos por usuário e por propriedade, além de categorias, controle de acesso e histórico do arquivo.

#### Representa

Um documento armazenado ou controlado pelo módulo.

#### Informações conceituais principais

| Informação | Descrição |
| --- | --- |
| Nome do arquivo | Nome ou identificação do documento. |
| Tipo de arquivo | Formato ou tipo documental. |
| Categoria | Classificação do arquivo. |
| Responsável pelo envio | Usuário que realizou o upload. |
| Data de envio | Data do envio do arquivo. |
| Vínculo | Entidade à qual o arquivo está associado. |
| Permissão de visualização | Quem pode acessar o arquivo. |
| Histórico do arquivo | Ações realizadas sobre o arquivo. |

#### Categorias previstas

- Documento pessoal;
- Documento admissional;
- Contrato;
- Comprovante;
- Evidência;
- Arquivo jurídico;
- Arquivo operacional;
- Outros.

#### Relações principais

```text
Arquivo
│
├── pode estar vinculado a Usuário
├── pode estar vinculado a Propriedade
├── pode estar vinculado a Setor
├── possui Controle de Acesso
└── possui Histórico
```

### 6.13 Histórico e Auditoria

O Histórico/Auditoria representa o registro das ações realizadas no módulo.

O histórico deve registrar as movimentações do convite e do cadastro do usuário, além de alterações e movimentações. O documento de casos de uso também prevê consultar histórico do cargo, histórico organizacional do usuário, histórico do setor, histórico da propriedade e auditar alterações de vínculo.

#### Representa

A rastreabilidade das ações realizadas no sistema.

#### Informações conceituais principais

| Informação | Descrição |
| --- | --- |
| Entidade afetada | Convite, usuário, propriedade, setor, cargo, vínculo, perfil ou arquivo. |
| Ação realizada | Tipo de ação executada. |
| Responsável pela ação | Usuário que executou a ação. |
| Data e hora | Momento da ação. |
| Situação anterior | Informação antes da alteração, quando aplicável. |
| Situação posterior | Informação depois da alteração, quando aplicável. |
| Motivo | Justificativa em ações como inativação ou alteração sensível. |

#### Relações principais

```text
Histórico/Auditoria
│
├── registra ações de Convite
├── registra ações de Usuário
├── registra ações de Vínculo Organizacional
├── registra ações de Propriedade
├── registra ações de Setor
├── registra ações de Cargo
├── registra ações de Perfil/Permissão
└── registra ações de Arquivo
```

### 6.14 Consulta e Relatório

A entidade conceitual Consulta/Relatório representa as formas de busca, filtragem, visualização e exportação de informações do módulo.

O Mapa do Módulo prevê consultas de usuários, propriedades, cargos, setores, perfis e arquivos, com filtros como nome, CPF, e-mail, status, propriedade, setor, cargo, perfil de acesso, tipo de arquivo, responsável pelo envio e data de cadastro/upload.

O documento de casos de uso também prevê relatórios por propriedade, setor, cargo, gestores, consulta de vínculos inconsistentes e exportação de dados organizacionais.

#### Representa

A recuperação, análise e exportação de dados do módulo.

#### Informações conceituais principais

| Informação | Descrição |
| --- | --- |
| Tipo de consulta | Convite, usuário, propriedade, setor, cargo, perfil, arquivo ou vínculo. |
| Filtros aplicados | Critérios utilizados na busca. |
| Resultado | Registros encontrados. |
| Exportação | Geração de arquivo ou relatório, quando permitido. |
| Responsável pela consulta | Usuário que realizou a consulta, se necessário para auditoria. |

## 7. Relacionamentos conceituais principais

### 7.1 Fluxo do convite até o usuário ativo

```text
Colaborador com a permissão de convite
│
└── envia
    │
    └── Convite
        │
        ├── informa E-mail
        ├── informa Propriedade
        ├── informa Setor
        ├── informa Cargo
        ├── informa Data de admissão
        ├── possui Situação
        └── possui Histórico
              │
              └── gera
                    │
                    └── Usuário convidado
                        │
                        ├── recebe a senha temporária por e-mail
                        └── faz o primeiro acesso e troca a senha
```

Depois do primeiro acesso:

```text
Usuário em cadastro pendente
│
└── faz o autocadastro
    │
    └── Usuário ativo
        │
        ├── mantém Propriedade, Setor e Cargo do convite
        ├── recebe Gestor Responsável, derivado da estrutura
        ├── recebe Perfil de Acesso
        ├── pode receber Arquivos
        └── passa a possuir Histórico do Usuário
```

### 7.2 Relação entre usuário e estrutura organizacional

```text
Usuário
│
└── possui Vínculo Organizacional
    │
    ├── Propriedade
    ├── Setor
    ├── Cargo
    └── Gestor Responsável
```

Esse vínculo pode ser alterado ao longo do tempo por ações como transferência de propriedade, transferência de setor, alteração de cargo, alteração de gestor, encerramento de vínculo ou gerenciamento de múltiplos vínculos, conforme previsto nos casos de uso de vínculos organizacionais.

### 7.3 Relação entre estrutura e hierarquia

```text
Propriedade
│
└── possui Setores
    │
    └── possuem Cargos
        │
        └── possuem Usuários
            │
            └── podem estar ligados a Gestores
```

A hierarquia pode ser visualizada de forma geral, por propriedade, por setor, por cargo, por subordinados de um gestor ou por cadeia de gestão.

### 7.4 Relação entre usuário, perfil e permissão

```text
Usuário
│
└── possui Perfil de Acesso
    │
    └── contém Permissões
        │
        ├── por módulo
        ├── por funcionalidade
        └── por ação
```

Essa relação é importante porque o convite depende da permissão de convite, com escopo de propriedade ou de setor, e não de um perfil fixo como gerente ou RH (ADR-007).

### 7.5 Relação entre arquivos e entidades

```text
Arquivo
│
├── pode pertencer a Usuário
├── pode pertencer a Propriedade
├── pode pertencer a Setor
└── possui Histórico de ações
```

Essa estrutura acompanha o Controle de Arquivos descrito no Mapa do Módulo, onde arquivos podem estar vinculados a usuário, propriedade, setor ou processos internos.

## 8. Diagrama conceitual simplificado

```text
[Colaborador com a permissão de convite]
    │
    └── envia
        │
        ▼
[Convite] ─────── possui ───────► [Situação do Convite]
    │
    ├── informa ──────► [Propriedade]
    ├── informa ──────► [Setor]
    ├── informa ──────► [Cargo]
    ├── informa ──────► [Data de admissão]
    └── gera ─────────► [Histórico/Auditoria]
        │
        ▼
[Primeiro acesso e autocadastro pelo próprio usuário]
        │
        ▼
[Usuário]
    │
    ├── possui ───────► [Vínculo Organizacional]
    │                       │
    │                       ├── [Propriedade]
    │                       ├── [Setor]
    │                       ├── [Cargo]
    │                       └── [Gestor Responsável]
    │
    ├── possui ───────► [Perfil de Acesso]
    │                       │
    │                       └── contém ─► [Permissão]
    │
    ├── pode ter ─────► [Arquivo]
    └── gera ─────────► [Histórico/Auditoria]
```

## 9. Lista consolidada de entidades

| Entidade | Descrição |
| --- | --- |
| Convite | Registro do novo funcionário feito por quem tem a permissão de convite, com e-mail, vínculo oficial e data de admissão. |
| Usuário | Pessoa cadastrada oficialmente no sistema. |
| Propriedade | Unidade/hotel vinculada a usuários e setores. |
| Setor | Área/departamento da estrutura organizacional. |
| Cargo | Função ocupada por um usuário. |
| Gestor Responsável | Usuário responsável por outro usuário ou estrutura. |
| Vínculo Organizacional | Relação entre usuário, propriedade, setor, cargo e gestor. |
| Hierarquia Organizacional | Organização das relações entre usuários, gestores, setores, cargos e propriedades. |
| Perfil de Acesso | Conjunto de permissões associado ao usuário. |
| Permissão | Ação autorizada ou restringida no sistema. |
| Arquivo | Documento vinculado a usuário, propriedade, setor ou processo. |
| Histórico/Auditoria | Registro das ações e alterações realizadas. |
| Consulta/Relatório | Estrutura de busca, filtros, relatórios e exportações. |

## 10. Regras conceituais iniciais

### 10.1 Convite

| Regra | Descrição |
| --- | --- |
| O convite inicia o cadastro | O usuário é registrado no envio do convite, na situação convidado. |
| Quem tem a permissão de convite inicia o processo | O escopo da permissão define as propriedades e os setores permitidos. |
| Não há aprovação | O convite não passa por análise do RH. |
| O próprio funcionário completa os dados | Os dados pessoais vêm do autocadastro, depois da troca da senha temporária. |
| O convite expira | A senha temporária vale 24 horas; quem convidou pode reenviar ou cancelar. |
| Convite possui histórico | Envio, reenvio, cancelamento e expiração devem ser registrados. |

Fonte: decisão de Eduardo Kipper de 2026-10-06, registrada na [TASK-DOC-041](../../09-tasks/documentacao/task-doc-041-atualizar-acervo-para-cadastro-por-convite.md).

### 10.2 Usuário

| Regra | Descrição |
| --- | --- |
| Usuário nasce do convite | O usuário é registrado no envio do convite e passa a ativo ao concluir o autocadastro. |
| Usuário precisa de vínculo organizacional | O usuário deve estar relacionado a propriedade, setor, cargo e gestor. |
| Usuário precisa de perfil de acesso | O perfil define suas permissões dentro do sistema. |
| Usuário tem situação | Convidado, cadastro pendente, ativo, convite expirado, convite cancelado, inativo ou bloqueado, conforme a seção 6.3. |
| Usuário possui histórico | Alterações, ativações, inativações e vínculos devem ser rastreados. |

### 10.3 Estrutura Organizacional

| Regra | Descrição |
| --- | --- |
| Propriedade pode ter setores | Uma propriedade pode concentrar diferentes setores. |
| Setor pode ter cargos | Um setor pode estar relacionado a diferentes cargos. |
| Cargo pode ter usuários ocupantes | Um ou mais usuários podem ocupar o mesmo cargo. |
| Usuário pode mudar de propriedade, setor, cargo ou gestor | Essas alterações geram histórico. |
| Vínculos precisam ser compatíveis | O sistema deve validar a compatibilidade entre propriedade, setor, cargo e gestor. |

### 10.4 Perfil e Permissão

| Regra | Descrição |
| --- | --- |
| Perfil agrupa permissões | O usuário recebe permissões por meio de um perfil. |
| Permissões são organizadas por módulo, funcionalidade e ação | Essa estrutura ajuda a controlar o acesso de forma granular. |
| Alterações em permissões devem gerar histórico | Mudanças de acesso são ações sensíveis. |
| Nem todo usuário pode aprovar ou alterar permissões | Ações sensíveis dependem de perfil autorizado. |

### 10.5 Arquivo

| Regra | Descrição |
| --- | --- |
| Arquivo pode estar vinculado a diferentes entidades | Pode se relacionar a usuário, propriedade ou setor. |
| Arquivo precisa ter categoria | A categoria ajuda na organização e consulta. |
| Arquivo possui controle de acesso | Nem todos os perfis devem visualizar todos os arquivos. |
| Arquivo deve possuir histórico | Upload, substituição, exclusão e download podem exigir registro. |

## 11. Cardinalidades conceituais iniciais

Esta seção não detalha banco de dados, apenas indica relações conceituais prováveis.

| Relação | Cardinalidade conceitual |
| --- | --- |
| Colaborador envia Convite | Um colaborador com a permissão de convite pode enviar vários convites. |
| Convite gera Usuário | Cada convite registra um usuário. |
| Usuário pertence a Propriedade | Um usuário pode estar vinculado a uma ou mais propriedades, conforme regra de múltiplos vínculos. |
| Propriedade possui Usuários | Uma propriedade pode ter vários usuários. |
| Propriedade possui Setores | Uma propriedade pode ter vários setores. |
| Setor possui Usuários | Um setor pode ter vários usuários. |
| Setor possui Cargos | Um setor pode ter vários cargos. |
| Cargo possui Usuários | Um cargo pode ter vários ocupantes. |
| Usuário possui Gestor | Um usuário pode ter um gestor responsável. |
| Gestor possui Subordinados | Um gestor pode ter vários subordinados. |
| Usuário possui Perfil de Acesso | Um usuário pode ter um perfil principal ou mais de um, conforme regra futura. |
| Perfil possui Permissões | Um perfil pode conter várias permissões. |
| Arquivo pertence a uma entidade | Um arquivo pode estar vinculado a usuário, propriedade, setor ou processo interno. |
| Entidade possui Histórico | Convite, usuário, vínculo, propriedade, setor, cargo, perfil e arquivo podem gerar histórico. |

## 12. Pontos ainda dependentes de definição

Algumas decisões ainda precisam ser confirmadas em documentações futuras, porque os documentos-base não detalham esses pontos.

| Ponto | Necessidade de definição |
| --- | --- |
| Dados do autocadastro | Definidos em 2026-10-06 na FEAT-USER-013; continuam pendentes a validação do telefone e a existência de outro dado obrigatório. |
| Múltiplos vínculos | Os casos de uso preveem gerenciar múltiplos vínculos, mas ainda é preciso definir em quais situações isso ocorre. |
| Regras de compatibilidade de vínculo | Existe a validação de compatibilidade dos vínculos, mas as regras específicas ainda precisam ser detalhadas. |
| Regras de arquivos sensíveis | O Mapa do Módulo prevê controle de acesso a arquivos, mas não define níveis de sensibilidade. |
| Quantidade de perfis por usuário | O modelo assume perfil de acesso, mas ainda precisa confirmar se será um perfil principal ou múltiplos perfis. |
| Critérios de ativação do usuário | Definidos em 2026-10-06: o usuário passa a ativo ao concluir o autocadastro (FEAT-USER-013). |
| Regras de exclusão | Os casos de uso mencionam exclusão de propriedade, setor e cargo; é necessário definir se haverá exclusão real ou apenas inativação. |

## 13. Como este modelo apoia o design

Este modelo ajuda o design a entender quais informações precisam estar disponíveis em cada tela e como uma tela se conecta com outra.

Por exemplo:

Na tela de convite, o design precisa considerar:

- e-mail do funcionário;
- propriedade, setor e cargo, travados conforme o escopo da permissão;
- data de admissão, com aviso quando o ano é diferente do atual;
- lista de convites pendentes, com reenvio e cancelamento;
- histórico.

Na tela de primeiro acesso, o design precisa considerar:

- login com a senha temporária;
- troca obrigatória da senha, na mesma tela de nova senha da redefinição;
- senha temporária vencida.

Na tela de autocadastro e de perfil, o design precisa considerar:

- nome, sobrenome, CPF e telefone;
- endereço preenchido pelo CEP, com preenchimento manual;
- foto de perfil opcional;
- dados que o próprio usuário edita e dados somente para leitura;
- vínculo com propriedade, setor, cargo e gestor, somente para leitura;
- arquivos;
- histórico.
Na tela de estrutura organizacional, o design precisa considerar:

- propriedades;
- setores;
- cargos;
- vínculos;
- hierarquia;
- usuários associados;
- consulta de ocupantes;
- consulta de subordinados;
- cadeia de gestão;
- validação de hierarquia.

## 14. Resumo final

O Modelo de Dados Conceitual Inicial do módulo Gestão de Cadastros, Acessos e Arquivos organiza as principais entidades que sustentam o funcionamento do módulo dentro do S.U.R.A.

Desde 2026-10-06, o modelo considera que o cadastro de usuário começa com um convite enviado por quem tem a permissão de convite e é completado pelo próprio funcionário, no primeiro acesso e no autocadastro, sem aprovação do RH. Esse usuário passa a se relacionar com a estrutura organizacional, por meio de propriedade, setor, cargo, gestor e vínculos organizacionais.

O modelo também contempla perfis de acesso, permissões, arquivos, histórico, auditoria, consultas e relatórios, garantindo uma visão inicial clara das informações que precisam existir no sistema e de como elas se conectam.

Essa documentação deve servir como base para os próximos materiais de design, especialmente:

- fluxos detalhados;
- regras de negócio;
- matriz de permissões;
- inventário de campos;
- wireframes;
- estados de tela;
- documentação de histórico/auditoria;
- handoff para desenvolvimento.

## Referências

- [HLD geral do SURA](../hld/hld-geral-sura.md)
- [ADR-001 — Persistência por microsserviço](../adrs/ADR-001-persistencia-por-microsservico.md)
- [Módulo — Autenticação e Acessos](../../00-governanca/areas/modulo-autenticacao-e-acessos.md)
- [Módulo — Estrutura Organizacional](../../00-governanca/areas/modulo-estrutura-organizacional.md)

---

**Área:** [Arquitetura](../../00-governanca/areas/area-arquitetura.md)
