---
tipo: ux
status: em-revisao
modulo: estrutura-organizacional
area: ux-ui
atualizado_em: 2026-09-21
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

- Pré-cadastro e aprovação de usuários;
- Cadastro efetivo de usuários;
- Perfis e permissões gerais;
- Controle de arquivos;
- Fluxos de acesso ao sistema.

## 2. Perfis envolvidos

| Perfil | Participação |
| --- | --- |
| Recursos Humanos | Gerencia propriedades, setores, cargos e vínculos. |
| Administrador | Realiza cadastros, alterações, ativações, inativações e validações. |
| Gestor | Consulta estrutura, e subordinados conforme permissão. |
| Usuário | Consulta informações organizacionais permitidas. |
| Suporte | Apoia consultas e verificações operacionais. |
| Coordenação e Direção | Consultam, vínculos e relatórios. |
| Sistema | Valida vínculos, identifica inconsistências e registra históricos. |

## 3. Visão geral

| Área | Principais ações |
| --- | --- |
| Propriedades | Consultar, cadastrar, editar, ativar/inativar e visualizar usuários vinculados. |
| Setores | Consultar, cadastrar, editar, vincular à propriedade, definir responsável e visualizar usuários. |
| Cargos | Consultar, cadastrar, editar, vincular ao setor e visualizar ocupantes. |
| Vínculos organizacionais | Criar, atualizar, transferir, alterar, encerrar e validar vínculos. |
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
- Cargo: setor e usuários ocupantes.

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

- Vincular o setor a uma propriedade.
- Definir ou alterar o responsável pelo setor.
- Consultar os usuários vinculados.

Antes de salvar, o sistema deve validar a compatibilidade da associação.

### Cargo

Recursos Humanos ou Administrador pode:

- Vincular o cargo a um setor.
- Alterar o setor vinculado.
- Consultar os usuários que ocupam o cargo.

## 7. Vínculos organizacionais

O vínculo organizacional relaciona o usuário à propriedade, ao setor, ao cargo e ao gestor responsável.

### Criar ou atualizar vínculo

1. Localizar o usuário.
2. Abrir seus vínculos organizacionais.
3. Informar ou atualizar propriedade, setor, cargo e gestor.
4. O sistema valida a compatibilidade.
5. Confirmar a alteração.
6. O sistema salva o vínculo e registra o histórico.

### Transferir usuário

1. Abrir o vínculo atual.
2. Selecionar a transferência.
3. Informar a nova propriedade ou setor.
4. O sistema valida a compatibilidade.
5. Confirmar a transferência.
6. O sistema atualiza o vínculo e registra o histórico.

### Alterar cargo ou gestor

1. Abrir o vínculo atual.
2. Selecionar a alteração desejada.
3. Informar o novo cargo ou gestor.
4. O sistema valida a compatibilidade.
5. Confirmar a alteração.
6. O sistema atualiza o vínculo e registra o histórico.

### Encerrar vínculo

1. Abrir o vínculo organizacional.
2. Selecionar a opção de encerramento.
3. Informar o motivo, quando obrigatório.
4. Confirmar a ação.
5. O sistema encerra o vínculo e registra o histórico.

### Gerenciar múltiplos vínculos

Quando permitido pelas regras vigentes, Recursos Humanos ou Administrador pode visualizar, adicionar, editar ou encerrar os vínculos de um usuário.

Todas as alterações devem passar pela validação de compatibilidade e gerar histórico.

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
