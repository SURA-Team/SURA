---
tipo: adr
status: aprovado
identificador: ADR-029
decisao: aceito
area: arquitetura
atualizado_em: 2026-12-04
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - area/arquitetura
---

# ADR-029 — Histórico funcional separado da trilha de auditoria

| Campo | Valor |
|---|---|
| Status | Aceito |
| Data | 2026-10-07 |
| Decisores | Tech Lead |

## Contexto

As telas de histórico de Estrutura Organizacional, Usuários e Arquivos — [FEAT-ORG-006](../../03-modulos/estrutura-organizacional/features/feat-org-006-historico-da-estrutura-organizacional.md), [FEAT-USER-007](../../03-modulos/usuarios/features/feat-user-007-historico-de-usuarios-e-perfis.md) e [FEAT-ARQ-006](../../03-modulos/arquivos/features/feat-arq-006-historico-do-arquivo.md) — mostram ao colaborador o que mudou em um registro, quem mudou, quando e por quê. As três trazem a mesma pendência, o conflito C7 do [Inventário de funcionalidades de cadastros, acessos e arquivos](../../01-produto/visao-e-estrategia/inventario-de-funcionalidades-de-cadastros-acessos-e-arquivos.md): o histórico exibido é a trilha de auditoria do [ADR-008](ADR-008-retencao-e-integridade-da-auditoria.md) ou um registro próprio do módulo?

Pesam na decisão:

- o ADR-008 grava a auditoria no serviço de logs centralizado e a arquiva em armazenamento de objetos com retenção imutável. Esses destinos servem à investigação e à prova, mas não a uma tela de produto: a consulta é lenta, cobrada por volume lido e difícil de paginar e filtrar por registro;
- o ADR-008 retém as alterações de cadastro por 5 anos, enquanto `RN-ORG-157` e `RN-ORG-160` exigem que o histórico da Estrutura Organizacional seja preservado por tempo indeterminado;
- o [ADR-022](ADR-022-ambiente-de-desenvolvimento-local.md) não reproduz o serviço de logs nem a retenção imutável no ambiente local. Uma tela que lesse a trilha de auditoria não funcionaria localmente;
- as [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão) já tratam o histórico funcional como algo distinto dos mecanismos transversais de auditoria e segurança, em `RN-ORG-154` e `RN-ORG-156`.

## Decisão

Cada serviço mantém, **no próprio banco PostgreSQL**, o histórico funcional dos registros que lhe pertencem, separado da trilha de auditoria do ADR-008.

| | Histórico funcional | Trilha de auditoria |
|---|---|---|
| Finalidade | Mostrar ao colaborador a evolução de um registro | Investigação, prova e conformidade |
| Destino | PostgreSQL do serviço dono do registro, conforme o [ADR-001](ADR-001-persistencia-por-microsservico.md) | Serviço de logs e armazenamento de objetos com retenção imutável, conforme o ADR-008 |
| Retenção | A das regras de negócio do módulo | A do ADR-008 |
| Quem consulta | Colaboradores, conforme as permissões do módulo | Quem tem a permissão específica de auditoria do ADR-008 |
| Ambiente local | Funciona como na nuvem | Apenas a saída do processo, conforme o ADR-022 |

Regras:

- uma alteração que deva aparecer no histórico grava o item do histórico na **mesma transação** da alteração: não existe alteração sem item, nem item sem alteração;
- a mesma alteração também emite o evento da categoria "Alterações de cadastro" do ADR-008. Os dois registros são independentes, e um não substitui o outro;
- o histórico funcional não é a trilha de auditoria: não substitui o ADR-008 como prova, e a consulta a ele não é consulta à auditoria;
- o item do histórico registra, no mínimo, ação, registro afetado, responsável, data e hora, valores anteriores e novos e motivo, quando houver, conforme `RN-ORG-147` a `RN-ORG-149`;
- o serviço não oferece alteração nem exclusão de itens do histórico, conforme `RN-ORG-151` e `RN-ORG-158`. O usuário de banco da aplicação recebe apenas permissão de inclusão e leitura na tabela do histórico;
- tentativas bloqueadas pelas validações de negócio não entram no histórico funcional, conforme `RN-ORG-155`;
- senha, token bruto, código de recuperação e `resetToken` nunca entram no histórico, assim como não entram na auditoria.

## Consequências

- O C7 fica resolvido: as telas de histórico leem o banco do próprio serviço, com paginação e filtros comuns de banco;
- as telas de histórico podem ser desenvolvidas e testadas no ambiente local;
- cada alteração passa a ser gravada duas vezes, no histórico e na auditoria. É o custo de servir dois públicos com necessidades diferentes;
- o histórico funcional pode ser apagado por quem tiver acesso administrativo ao banco, como prevê `RN-ORG-159`. Por isso ele não serve de prova: em disputa, vale a trilha de auditoria do ADR-008;
- a retenção indeterminada do histórico mantém dado pessoal, como nome do responsável, por prazo maior que o da auditoria. Isso precisa de validação jurídica sob a LGPD; ver [Pendências](#pendências);
- as Tasks de implementação das três Features precisam incluir o modelo de dados e a gravação do histórico em cada serviço;
- o histórico de um registro fica no serviço dono dele. Uma visualização consolidada entre serviços, prevista na seção 9 do [HLD geral do SURA](../hld/hld-geral-sura.md#9-observabilidade-e-auditoria), consulta cada serviço por API, e não os bancos diretamente.

## Alternativas consideradas

- **A tela lê a trilha de auditoria do ADR-008:** rejeitada porque o serviço de logs e o armazenamento de objetos não servem a consulta paginada por registro, a retenção de 5 anos contraria `RN-ORG-157`, e a tela não funcionaria no ambiente local;
- **Tabela de histórico única, compartilhada por todos os serviços:** rejeitada por contrariar o ADR-001, que dá a cada serviço a posse exclusiva dos próprios dados;
- **Histórico funcional como única fonte, sem a trilha de auditoria:** rejeitada porque o ADR-008 rejeita o PostgreSQL como trilha de auditoria, já que o registro ficaria sujeito a `UPDATE` e `DELETE` de quem tivesse acesso ao banco.

## Pendências

> **PENDENTE:** definir a retenção do histórico funcional de Usuários e de Arquivos. `RN-ORG-157` cobre apenas a Estrutura Organizacional.

> **PENDENTE:** validar com o jurídico a retenção indeterminada de dado pessoal no histórico funcional, sob a LGPD. O ADR-008 limita a auditoria a 5 anos, sujeitos à mesma validação.

> **PENDENTE:** definir se a consulta ao histórico funcional gera evento na trilha de auditoria. `RN-ORG-153` impede que gere item no próprio histórico, e `RN-ORG-154` remete o registro de visualizações aos mecanismos transversais, sem dizer se ele é obrigatório.

## Critérios de revisão

Revisar se o volume do histórico tornar o banco de algum serviço desproporcional, se a validação jurídica limitar a retenção, ou se surgir exigência de que o histórico funcional tenha valor probatório.

## Referências

- [ADR-001 — Persistência por microsserviço](ADR-001-persistencia-por-microsservico.md);
- [ADR-008 — Retenção e integridade da auditoria](ADR-008-retencao-e-integridade-da-auditoria.md);
- [ADR-022 — Ambiente de desenvolvimento local](ADR-022-ambiente-de-desenvolvimento-local.md);
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md), `RN-ORG-146` a `RN-ORG-162` (status: em revisão);
- [FEAT-ORG-006 — Histórico de propriedades, setores e cargos](../../03-modulos/estrutura-organizacional/features/feat-org-006-historico-da-estrutura-organizacional.md);
- [FEAT-USER-007 — Histórico de usuários e perfis](../../03-modulos/usuarios/features/feat-user-007-historico-de-usuarios-e-perfis.md);
- [FEAT-ARQ-006 — Histórico do arquivo](../../03-modulos/arquivos/features/feat-arq-006-historico-do-arquivo.md);
- [Inventário de funcionalidades de cadastros, acessos e arquivos](../../01-produto/visao-e-estrategia/inventario-de-funcionalidades-de-cadastros-acessos-e-arquivos.md), conflito C7;
- [HLD geral do SURA](../hld/hld-geral-sura.md), seção 9.
