---
tipo: ux
status: aprovado
modulo: estrutura-organizacional
area: ux-ui
atualizado_em: 2026-10-08
aprovado_por: Bianca Volpato
aprovado_em: 2026-10-08
tags:
  - tipo/ux
  - status/aprovado
  - modulo/estrutura-organizacional
  - area/ux-ui
---

# Conteúdo e Mensagens — Estrutura Organizacional

**S.U.R.A. — Estrutura Organizacional**

## 1. Objetivo e escopo

Este documento define os textos das mensagens das telas de propriedades, setores e cargos que a [Especificação de UX/UI — Estrutura Organizacional](../especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md) deixou sem fonte: sucesso, duplicidade, validação, bloqueios de inativação, conflito de edição, falha de serviço e falta de permissão.

Os textos são uma proposta de redação. Eles seguem as decisões já aprovadas e não criam regras novas. Onde o texto depende de uma decisão ainda em aberto, a seção 7 registra a pendência.

### Incluído

- Mensagens de sucesso, validação e falha das ações de cadastro, edição e inativação;
- mensagens de duplicidade de CNPJ, de nome de setor e de nome de cargo;
- mensagens de bloqueio da inativação e da retirada de setor;
- mensagem do conflito de edição concorrente;
- mensagens de falta de permissão e de indisponibilidade de serviço vizinho;
- textos dos pop-ups de confirmação.

### Fora do escopo

- Textos que já estão nos frames do Figma, como títulos, rótulos, placeholders e os estados de lista vazia, sem resultados e erro de carregamento. A especificação os transcreve e eles não são repetidos aqui;
- propriedades visuais, posicionamento e componentes, que pertencem ao Figma e ao Design System;
- mensagens do histórico, da hierarquia e das transferências de usuários, cujo recorte é `posterior`.

## 2. Princípios obrigatórios

1. Mensagens de erro descrevem a regra não atendida e nunca repetem o valor digitado, conforme o [ADR-011 — Validação HTTP 400 segura e estrita](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md). O único valor que as telas repetem é o termo de busca nos estados de nenhum resultado, que já estão nos frames.
2. A falta de permissão não revela o nome da permissão exigida. A tela mostra uma mensagem genérica, mesmo que o servidor informe `details.requiredPermission` ([ADR-019 — Respostas e erros de autorização](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md)).
3. Bloqueios dizem o que impede a ação e o que fazer em seguida.
4. Mensagens de bloqueio informam quantidades quando o servidor as devolve, em `details.linkedUsersCount` e em `details`.
5. Uma operação recusada não altera nada, e a mensagem diz isso quando a operação é em lote, como a troca dos setores de um tipo.

### Padrão de UX Writing

- Usar frases curtas e voz ativa.
- Falar diretamente com o usuário, sem culpá-lo pelo erro.
- Explicar o que aconteceu e indicar como continuar.
- Usar sempre os termos "propriedade", "setor", "cargo" e "colaboradores", como nos frames.
- Concordar a situação com o gênero: "Ativa" e "Inativa" para propriedade, "Ativo" e "Inativo" para setor e cargo.
- Não usar ponto de exclamação em erros ou bloqueios.
- Em mensagens com número, usar o singular quando for 1.

## 3. Mensagens comuns

### 3.1 Acesso

| Situação | Mensagem |
| --- | --- |
| Sem permissão de leitura da área (título) | **Você não tem acesso a esta área** |
| Sem permissão de leitura da área (texto) | **Se precisar dela, fale com o administrador.** |
| Ação recusada por falta de permissão (`FORBIDDEN`) | **Você não tem permissão para esta ação.** |

A mensagem de ação recusada é a do exemplo de `FORBIDDEN` do contrato.

### 3.2 Carregamento e falhas

| Situação | Mensagem |
| --- | --- |
| Carregando uma lista | **Carregando propriedades**, **Carregando setores** ou **Carregando cargos** |
| Carregando um detalhe | **Carregando** |
| Envio em andamento | **Salvando…** |
| Falha ao salvar | **Não foi possível salvar. Tente novamente.** |
| Registro não encontrado (título) | **Propriedade não encontrada**, **Setor não encontrado** ou **Cargo não encontrado** |
| Registro não encontrado (texto) | **Não encontramos este registro. Volte à lista e tente de novo.** |

A ação do registro não encontrado é **Voltar à lista**.

### 3.3 Sucesso

| Ação | Mensagem |
| --- | --- |
| Propriedade cadastrada | **Propriedade cadastrada.** |
| Setor cadastrado | **Setor cadastrado.** |
| Cargo cadastrado | **Cargo cadastrado.** |
| Edição salva | **Alterações salvas.** |
| Propriedade inativada | **Propriedade inativada.** |
| Setor inativado | **Setor inativado.** |
| Cargo inativado | **Cargo inativado.** |
| Setores do tipo de propriedade atualizados | **Setores atualizados.** |

### 3.4 Validação de campo

As mensagens aparecem abaixo do campo recusado e nunca repetem o valor digitado.

| Situação | Mensagem |
| --- | --- |
| Campo obrigatório vazio | **Preencha este campo.** |
| Seleção obrigatória vazia | **Selecione uma opção.** |
| E-mail em formato inválido | **Informe um e-mail válido.** |
| CNPJ inválido | **Informe um CNPJ válido.** |
| CEP inválido | **Informe um CEP válido.** |
| Telefone inválido | **Informe um telefone válido.** |
| Descrição da foto acima de 500 caracteres | **A descrição pode ter até 500 caracteres.** |
| Erro de validação do servidor (`VALIDATION_ERROR`) sem campo identificado | **Confira os campos preenchidos e tente de novo.** |

Os campos obrigatórios e os formatos de cada campo dependem da decisão registrada na seção 7.

### 3.5 Conflito de edição concorrente

Aplica-se quando o servidor responde HTTP 412 (`PRECONDITION_FAILED`), conforme o [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md).

| Elemento | Conteúdo |
| --- | --- |
| Título | **Os dados foram alterados** |
| Mensagem | **Outra pessoa alterou este registro enquanto você editava. Mostramos a versão atual para você conferir antes de salvar de novo.** |
| Ação principal | **Ver versão atual** |
| Ação secundária | **Cancelar** |

Nenhuma alteração do colaborador é salva. A mensagem é a mesma para propriedade e para os setores de um tipo de propriedade. No caso dos setores do tipo, o texto troca "este registro" por "a lista de setores".

## 4. Propriedades

### 4.1 Cadastro e edição

| Situação | Mensagem |
| --- | --- |
| CNPJ já cadastrado (`PROPERTY_ALREADY_EXISTS`), no campo CNPJ | **Já existe uma propriedade com este CNPJ.** |
| Formato ou tamanho da foto não aceito | **Use uma foto JPEG, PNG, WebP ou HEIC de até 10 MB.** |
| Falha no envio da foto | **Não foi possível enviar a foto. Tente novamente.** |
| Foto enviada, mas não salva | **A foto foi enviada, mas a propriedade não foi salva. Tente salvar de novo.** |

### 4.2 Foto indisponível e dados de serviços vizinhos

| Situação | Mensagem |
| --- | --- |
| Serviço de Arquivos indisponível, no lugar da foto | **Foto indisponível no momento.** |
| Serviço de Usuários indisponível, no lugar da quantidade de colaboradores | **Quantidade de colaboradores indisponível no momento.** |

### 4.3 Remoção da foto

| Elemento | Conteúdo |
| --- | --- |
| Título | **Remover a foto?** |
| Mensagem | **A propriedade ficará sem foto.** |
| Ação principal | **Remover foto** |
| Ação secundária | **Cancelar** |

### 4.4 Inativação

**Confirmação**

| Elemento | Conteúdo |
| --- | --- |
| Título | **Inativar a propriedade?** |
| Mensagem | **A propriedade deixará de aparecer para seleção em novos vínculos e continuará disponível para consulta.** |
| Ação principal | **Inativar** |
| Ação secundária | **Cancelar** |

**Bloqueios**

| Situação | Título | Mensagem |
| --- | --- | --- |
| Colaboradores com vínculo ativo (`PROPERTY_HAS_LINKED_USERS`), mais de um | **Não foi possível inativar** | **Esta propriedade tem {n} colaboradores com vínculo ativo. Transfira ou inative esses colaboradores antes de inativar a propriedade.** |
| Colaboradores com vínculo ativo, um | **Não foi possível inativar** | **Esta propriedade tem 1 colaborador com vínculo ativo. Transfira ou inative esse colaborador antes de inativar a propriedade.** |
| Propriedade já inativa (`PROPERTY_ALREADY_INACTIVE`) | **Propriedade já inativa** | **Esta propriedade já está inativa. Atualizamos a tela com a situação atual.** |

O valor de `{n}` vem de `details.linkedUsersCount`.

### 4.5 Setores do tipo de propriedade

**Confirmação**

| Elemento | Conteúdo |
| --- | --- |
| Título | **Alterar os setores de {Hotel ou Sede}?** |
| Mensagem | **A mudança vale para todas as propriedades desse tipo.** |
| Ação principal | **Confirmar** |
| Ação secundária | **Cancelar** |

**Recusas**

| Situação | Título | Mensagem |
| --- | --- | --- |
| Setor inexistente (HTTP 400) | **Não foi possível atualizar** | **Um dos setores selecionados não existe mais. Nenhuma alteração foi feita. Atualize a lista e tente de novo.** |
| Setor não permitido ao colaborador (HTTP 403) | **Não foi possível atualizar** | **Você não tem permissão para um dos setores selecionados. Nenhuma alteração foi feita.** |
| Retirada bloqueada (`SECTOR_HAS_LINKED_USERS`) | **Não foi possível retirar o setor** | **O setor {nome do setor} ainda tem colaboradores ativos ou convites pendentes nas propriedades abaixo. Nenhuma alteração foi feita.** |

Na retirada bloqueada, a tela lista cada propriedade que impediu a retirada, com as contagens de `details`:

> **{nome da propriedade}** — {n} colaboradores ativos, {m} convites pendentes

## 5. Setores

### 5.1 Cadastro e edição

| Situação | Mensagem |
| --- | --- |
| Nome já usado (`SECTOR_ALREADY_EXISTS`), no campo Nome | **Já existe um setor com este nome.** |
| Setor sem presença em hotéis ou sedes, no cartão da lista | **Não vinculado a hotéis nem a sedes** |

A mensagem de nome já usado vale para o cadastro e para a troca de nome, e não diferencia maiúsculas e acentos, como a regra.

### 5.2 Inativação

**Confirmação**

| Elemento | Conteúdo |
| --- | --- |
| Título | **Inativar o setor?** |
| Mensagem | **Os cargos ativos deste setor também serão inativados. O setor deixará de aparecer para seleção em novos vínculos e continuará disponível para consulta.** |
| Ação principal | **Inativar** |
| Ação secundária | **Cancelar** |

**Bloqueio**

| Elemento | Conteúdo |
| --- | --- |
| Título | **Não foi possível inativar o setor** |
| Mensagem | **Este setor ainda tem vínculos ativos com hotéis ou sedes, colaboradores ou responsabilidades. Resolva essas pendências antes de inativá-lo.** |

### 5.3 Relatório

| Situação | Mensagem |
| --- | --- |
| Gerando o arquivo | **Gerando o relatório…** |
| Arquivo gerado | **Relatório de setores baixado.** |
| Falha na geração | **Não foi possível gerar o relatório. Tente novamente.** |

O relatório usa os filtros aplicados na lista, e a mensagem de sucesso não repete esses filtros.

## 6. Cargos

### 6.1 Cadastro e edição

| Situação | Mensagem |
| --- | --- |
| Nome já usado, no campo Nome | **Já existe um cargo com este nome.** |
| Setor inativo escolhido | **Escolha um setor ativo.** |

A mensagem de nome já usado vale para o cadastro e para a troca de nome, inclusive quando o outro cargo é de outro setor, conforme `RN-ORG-78` e `RN-ORG-81`. Quando a troca de nome é feita em um cargo com colaboradores ativos, ela é permitida e não gera aviso (`RN-ORG-103`).

### 6.2 Inativação

**Confirmação**

| Elemento | Conteúdo |
| --- | --- |
| Título | **Inativar o cargo?** |
| Mensagem | **O cargo deixará de aparecer para seleção em novos vínculos e continuará nos históricos.** |
| Ação principal | **Inativar** |
| Ação secundária | **Cancelar** |

**Bloqueio**

| Situação | Título | Mensagem |
| --- | --- | --- |
| Colaboradores ativos no cargo, mais de um | **Não foi possível inativar o cargo** | **Este cargo tem {n} colaboradores ativos. Transfira ou inative esses colaboradores antes de inativar o cargo.** |
| Colaboradores ativos no cargo, um | **Não foi possível inativar o cargo** | **Este cargo tem 1 colaborador ativo. Transfira ou inative esse colaborador antes de inativar o cargo.** |

### 6.3 Colaboradores do cargo indisponíveis

| Situação | Mensagem |
| --- | --- |
| Serviço de Usuários indisponível, no lugar dos colaboradores do cargo | **Colaboradores indisponíveis no momento.** |

O restante do detalhe do cargo aparece normalmente.

## 7. Pendências

> **PENDENTE:** os campos obrigatórios e os formatos de propriedade e setor ainda não foram definidos (seção 23.2 das Regras de negócio e FEAT-ORG-001 e FEAT-ORG-003). As mensagens da seção 3.4 só se aplicam aos campos que a decisão tornar obrigatórios ou validados.

> **PENDENTE:** o texto "Use uma foto JPEG, PNG, WebP ou HEIC de até 10 MB." segue o [ADR-015 — Fotos pelo Serviço de Arquivos](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md), e os frames orientam "JPG ou PNG de até 5 MB". O frame precisa ser alinhado ao ADR ou a decisão precisa ser revista.

> **PENDENTE:** as mensagens de bloqueio de inativação de propriedade, de setor e de cargo falam em colaboradores. A FEAT-ORG-001, as FEAT-ORG-002 e 005 e as regras `RN-ORG-16`, `RN-ORG-58`, `RN-ORG-63` e `RN-ORG-100` ainda falam em "pré-cadastros em andamento", e o ADR-017 fala em "convites pendentes" apenas na retirada de setor. Definir se convites pendentes bloqueiam a inativação de propriedade, de setor e de cargo, e com qual código de erro, antes de acrescentar o motivo às mensagens.

> **PENDENTE:** o catálogo de erros do [ADR-019](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) não tem código para nome de cargo duplicado, para inativação de setor bloqueada nem para inativação de cargo bloqueada. As mensagens de 5.2 e 6.2 dependem de os contratos definirem esses códigos.

> **PENDENTE:** a mensagem de remoção de cargo de um setor com colaboradores depende da decisão sobre o modelo do vínculo de cargos (`RN-ORG-79` e `RN-ORG-91` contra o contrato), e por isso não está definida aqui.

> **PENDENTE:** o formato do `details` de `SECTOR_HAS_LINKED_USERS` não está definido no contrato. O texto da seção 4.5 usa "propriedade", "colaboradores ativos" e "convites pendentes" como nomes dos dados esperados.

> **PENDENTE:** definir se a tela de conflito de edição mostra os campos que mudaram. O texto "Ver versão atual" pressupõe o formulário recarregado com os valores atuais.

## 8. Referências

- [Especificação de UX/UI — Estrutura Organizacional](../especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), que usa estas mensagens;
- [TASK-UX-014 — Definir o conteúdo e as mensagens das telas de Estrutura Organizacional](../../09-tasks/ux-ui/task-ux-014-definir-mensagens-de-estrutura-organizacional.md), Task deste documento;
- [TASK-UX-011 — Especificar as telas de Estrutura Organizacional do MVP](../../09-tasks/ux-ui/task-ux-011-especificar-telas-de-estrutura-organizacional.md);
- [ADR-011 — Validação HTTP 400 segura e estrita](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md), [ADR-015 — Fotos pelo Serviço de Arquivos](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md), [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md), [ADR-018 — Exportação CSV direta e localizada](../../02-arquitetura/adrs/ADR-018-exportacao-csv-direta-localizada.md), [ADR-019 — Respostas e erros de autorização](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) e [ADR-020 — Catálogo de cargos em rota própria](../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md);
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md), em revisão;
- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml);
- [Conteúdo e Mensagens — Recuperação e Política de Senha](mensagens-de-recuperacao-e-politica-de-senha.md), modelo de redação e de organização deste documento.
