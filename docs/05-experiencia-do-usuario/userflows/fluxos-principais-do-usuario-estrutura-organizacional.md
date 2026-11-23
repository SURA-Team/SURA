---
tipo: ux
status: em-revisao
modulo: estrutura-organizacional
area: ux-ui
atualizado_em: 2026-10-16
aprovado_por:
aprovado_em:
tags:
  - tipo/ux
  - status/em-revisao
  - modulo/estrutura-organizacional
  - area/ux-ui
---

# Fluxos Principais do Usuário — Estrutura Organizacional

**S.U.R.A. — Estrutura Organizacional**

> **Fontes originais:** [Google Docs](https://docs.google.com/document/d/1MUz-zf9qquEKR5baFZ5tsqUNJto_enUQc7M7Z315BK0/edit) e [PDF](https://drive.google.com/file/d/19wVgsVYQFgAzlgEHlCjmbN2CzEWCAren/view)
>
> Este arquivo é uma conversão das fontes originais para Markdown. O conteúdo funcional foi preservado; cabeçalhos, rodapés e quebras de página foram removidos.
>
> **Atualização de 2026-10-07:** o pré-cadastro e o cadastro efetivo pelo RH foram substituídos pelo cadastro por convite, conforme a [TASK-DOC-041](../../09-tasks/documentacao/task-doc-041-atualizar-acervo-para-cadastro-por-convite.md). As fontes originais não refletem essa mudança.

## 1. Objetivo e escopo

Este documento descreve os principais fluxos da área de Estrutura Organizacional.

### Incluído

- Propriedades;
- Setores;
- Cargos;
- Vínculos organizacionais;
- Hierarquia;
- Histórico e auditoria;
- Relatórios e consultas.

### Fora do escopo

- Convite de funcionário, primeiro acesso e autocadastro, descritos no [Fluxo do Usuário — Convite e Primeiro Acesso](fluxo-de-convite-e-primeiro-acesso.md);
- Perfis e permissões gerais;
- Controle de arquivos;
- Fluxos de acesso ao sistema.

## 2. Perfis envolvidos

| Perfil | Participação |
| --- | --- |
| Recursos Humanos | Gerencia propriedades, setores e cargos. Transfere ou inativa usuários quando o perfil recebe essas permissões. |
| Administrador | Realiza cadastros, alterações, ativações, inativações e validações. |
| Gestor | Consulta estrutura, e subordinados conforme permissão. |
| Usuário | Consulta informações organizacionais permitidas. |
| Suporte | Apoia consultas e verificações operacionais. |
| Coordenação e Direção | Consultam, vínculos e relatórios. |
| Sistema | Valida vínculos, identifica inconsistências e registra históricos. |

Recursos Humanos não participa do cadastro de novos usuários. Ele é um perfil configurável, que recebe permissões como transferir ou inativar usuários. Não existem perfis padrão, exceto o `admin`, conforme a decisão de Eduardo Kipper de 2026-10-06 registrada na [TASK-DOC-041](../../09-tasks/documentacao/task-doc-041-atualizar-acervo-para-cadastro-por-convite.md).

## 3. Visão geral

| Área | Principais ações |
| --- | --- |
| Propriedades | Consultar, cadastrar, editar, ativar/inativar e visualizar usuários vinculados. |
| Setores | Consultar, cadastrar, editar, definir responsável e visualizar usuários. Os vínculos ficam no menu Vínculos. |
| Cargos | Consultar, cadastrar, editar e visualizar ocupantes. Os vínculos ficam no menu Vínculos. |
| Vínculos organizacionais | Transferir, encerrar e validar vínculos. O vínculo inicial vem do convite. |
| Histórico e auditoria | Consultar alterações e auditar vínculos organizacionais. |
| Relatórios e consultas | Gerar relatórios, localizar inconsistências e exportar dados. |

## 4. Fluxo padrão de consulta

Aplicável a propriedades, setores e cargos.

1. O usuário autorizado acessa a Estrutura Organizacional.
2. Seleciona a área desejada.
3. Visualiza os registros cadastrados.
4. Utiliza busca ou filtros, se necessário.
5. Seleciona um registro.
6. O sistema apresenta os detalhes e as informações relacionadas permitidas.

### Informações relacionadas

- Propriedade: setores e usuários vinculados.
- Setor: propriedade, responsável, cargos e usuários vinculados.
- Cargo: setores que o listam e usuários ocupantes.

## 5. Fluxo padrão de cadastro e edição

Executado por Recursos Humanos ou Administrador.

### Cadastrar

1. Acessar a área correspondente.
2. Selecionar a opção de cadastro.
3. Preencher os dados obrigatórios.
4. Definir os relacionamentos aplicáveis.
5. Revisar e salvar.
6. O sistema valida os dados, cria o registro e gera histórico.

### Editar

1. Localizar e abrir o registro.
2. Selecionar a opção de edição.
3. Alterar os dados permitidos.
4. Salvar as alterações.
5. O sistema valida, atualiza e registra o histórico.

### Ativar ou inativar

1. Abrir o registro.
2. Selecionar a alteração de status.
3. Confirmar a ação.
4. O sistema atualiza o status e registra o histórico.

## 6. Fluxos específicos de propriedades, setores e cargos

### Propriedade

O usuário autorizado pode consultar todos os usuários vinculados a uma propriedade.

### Setor

Recursos Humanos ou Administrador pode:

- Definir ou alterar o responsável pelo setor.
- Consultar os usuários vinculados.

Os setores de cada tipo de propriedade e os cargos de cada setor são mantidos no menu Vínculos, e não no cadastro do setor, conforme o [Fluxo do Usuário — Vínculos](fluxo-de-vinculos.md).

### Cargo

Recursos Humanos ou Administrador pode:

- Consultar os usuários que ocupam o cargo.

O cargo não tem setor. Os setores escolhem o cargo no catálogo, e os perfis e o cargo superior do cargo são mantidos no menu Vínculos, conforme o Fluxo do Usuário — Vínculos.

> **Atualização de 2026-10-16:** "Vincular o setor a uma propriedade", "Vincular o cargo a um setor" e "Alterar o setor vinculado" saíram desta seção, porque os vínculos passaram para o menu Vínculos por decisão de Eduardo Kipper de 2026-10-09, registrada na [TASK-DOC-043](../../09-tasks/documentacao/task-doc-043-documentar-o-menu-de-vinculos.md). As fontes originais não refletem essa mudança.

## 7. Vínculos organizacionais

O vínculo organizacional relaciona o usuário à propriedade, ao setor, ao cargo e ao gestor responsável.

### Criar vínculo

O vínculo não é criado manualmente nesta área. Ele nasce do convite, que indica propriedade, setor e cargo do novo usuário (FEAT-USER-012).

### Transferir usuário

A transferência é o único caminho para alterar propriedade, setor ou cargo, inclusive para trocar o cargo no mesmo setor ([FEAT-USER-005](../../03-modulos/usuarios/features/feat-user-005-transferencia-de-usuario.md)).

1. Localizar o usuário e abrir o vínculo atual.
2. Selecionar a transferência.
3. Informar o destino: propriedade, setor e cargo.
4. O sistema valida a compatibilidade do destino.
5. Confirmar a transferência.
6. Quando a regra exigir, o destino revisa e aceita a transferência; enquanto ela estiver pendente, o vínculo atual continua ativo (`RN-USER-50` a `RN-USER-57`).
7. Na efetivação, o sistema encerra o vínculo anterior com histórico, ativa o novo vínculo como único vínculo oficial e passa a derivar o gestor da estrutura do destino (`RN-USER-55` e `RN-ORG-118`).

### Gestor do usuário

O gestor não é informado manualmente. Ele é derivado da estrutura: é o responsável principal do Setor × Propriedade ou, quando não houver, o responsável principal da propriedade (`RN-ORG-113` a `RN-ORG-115`). Para mudar o gestor de um grupo de usuários, altera-se o responsável principal correspondente (`RN-ORG-117`).

### Encerrar vínculo

O vínculo não é encerrado isoladamente. Ele é encerrado pela transferência, que ativa o novo vínculo, ou pela inativação do usuário ([FEAT-USER-006](../../03-modulos/usuarios/features/feat-user-006-inativacao-de-usuario.md); `RN-USER-82`). Em ambos os casos, o vínculo encerrado é preservado no histórico.

### Vínculo único

O usuário tem um único vínculo oficial ativo, formado por propriedade, setor e cargo (`RN-USER-11`). Os vínculos anteriores ficam disponíveis no histórico, e responsabilidades e abrangências são conceitos separados do vínculo.

Todas as alterações devem passar pela validação de compatibilidade e gerar histórico.

As regras `RN-USER-*` e `RN-ORG-*` citadas nesta seção estão nas [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md), que ainda estão com `status: em-revisao`.

> **PENDENTE:** o [Modelo de Dados Conceitual Inicial](../../02-arquitetura/diagramas/modelo-de-dados-conceitual-inicial.md), também na versão do PR #49, ainda prevê que o usuário pode ter vínculo com uma ou mais propriedades e mantém os múltiplos vínculos como ponto a definir. Isso conflita com a `RN-USER-11` e com a [FEAT-USER-005](../../03-modulos/usuarios/features/feat-user-005-transferencia-de-usuario.md), que preveem um único vínculo oficial ativo. Este fluxo segue a regra e a feature, e o conflito precisa ser resolvido no modelo de dados.

## 8. Histórico e auditoria

### Consultar histórico

1. Abrir uma propriedade, setor, cargo ou usuário.
2. Acessar o histórico.
3. Aplicar filtros, se necessário.
4. Visualizar as alterações registradas.

Cada registro deve apresentar:

- Ação realizada;
- Responsável;
- Data e hora;
- Informações anteriores e posteriores;
- Motivo, quando aplicável.

### Auditar alterações de vínculo

A auditoria pode ser filtrada por usuário, propriedade, setor, cargo ou gestor. O resultado deve apresentar:

- Vínculo anterior;
- Novo vínculo;
- Responsável pela alteração;
- Data da alteração;
- Motivo, quando aplicável.

## 9. Relatórios e exportações

1. Acessar Relatórios e Consultas.
2. Escolher o relatório:
   - Por propriedade;
   - Por setor;
   - Por cargo;
   - Por gestor;
   - Vínculos inconsistentes.
3. Aplicar os filtros.
4. Gerar o relatório.
5. O sistema apresenta os resultados.

Para exportar dados, o sistema deve verificar a permissão antes de gerar o arquivo.

## 10. Regras gerais

- Todas as ações dependem das permissões do usuário.
- Dados e vínculos devem ser validados antes de serem salvos.
- Ações sensíveis exigem confirmação.
- Alterações relevantes devem gerar histórico.
- Transferências e alterações devem preservar os vínculos anteriores para auditoria.
- Combinações incompatíveis entre propriedade, setor, cargo e gestor devem ser bloqueadas ou sinalizadas.
- Exportações dependem de autorização.

## Referências

- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md)
- [Casos de uso de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/casos-de-uso.md)
- [Matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md)
- [Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md)
- [Módulo — Estrutura Organizacional](../../00-governanca/areas/modulo-estrutura-organizacional.md), com o índice completo do módulo

---

**Área:** [UX/UI](../../00-governanca/areas/area-ux-ui.md) · **Módulo:** [Estrutura Organizacional](../../00-governanca/areas/modulo-estrutura-organizacional.md)
