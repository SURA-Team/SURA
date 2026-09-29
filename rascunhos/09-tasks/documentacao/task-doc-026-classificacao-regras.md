---
tipo: referencia
status: rascunho
modulo: estrutura-organizacional
area: documentacao
atualizado_em: 2026-09-29
aprovado_por:
aprovado_em:
tags:
  - tipo/referencia
  - status/rascunho
  - modulo/estrutura-organizacional
  - area/documentacao
---

# TASK-DOC-026 — Classificação das regras e convenção de IDs

Registro de trabalho para revisão humana; não altera regras vigentes nem atribui novos identificadores. Fonte: os 304 títulos de [Regras de negócio de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md), na branch `docs/task-doc-026-taxonomia-identificadores`. Conferir junto ao [inventário](task-doc-026-inventario-referencias.md).

## Critério de classificação

O módulo é o **dono do dado que a regra cria, altera ou protege**, não o nome da tela em que a operação aparece. Isto segue o [ADR-001](../../../docs/02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md). Para lotação, transferência e inativação de colaboradores, prevalece a decisão específica do [ADR-016](../../../docs/02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md): o Serviço de Usuários executa a mutação e Estrutura Organizacional consulta o resultado. Papel, permissão, escopo de acesso, cargo, setor, propriedade, hierarquia e responsabilidade organizacional pertencem a Estrutura Organizacional, conforme o [ADR-007](../../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md). O [ADR-015](../../../docs/02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md) dá ao Serviço de Arquivos o binário e o ciclo de vida da foto; nenhuma das 304 regras governa esses dados.

| Módulo dono | Regras |
| --- | ---: |
| Estrutura Organizacional | 197 |
| Usuários | 107 |
| Arquivos | 0 |
| **Total** | **304** |

Exemplos de fronteira:

- `RB-GCA-107*` valida a lotação oficial do usuário: **Usuários**. `RB-GCA-108*` e `RB-GCA-109*` protegem responsabilidades e mudanças estruturais: **Estrutura Organizacional**.
- `RB-GCA-104-C` e `RB-GCA-104-G` tratam do encerramento e da não restauração de **responsabilidades** após a inativação: **Estrutura Organizacional**. As demais `RB-GCA-104*` governam a inativação/reativação do **usuário**.
- `RB-GCA-110*` trata da inconsistência da lotação oficial: **Usuários**. `RB-GCA-111*` preserva ou regulariza a responsabilidade organizacional: **Estrutura Organizacional**.
- `RB-GCA-106*` fala da abrangência de acesso, mas o ADR-007 põe os vínculos de acesso sob **Estrutura Organizacional**, não sob Auth nem Arquivos.
- Consultas e relatórios de Estrutura Organizacional podem mostrar usuários via API de Usuários sem se tornarem regras do serviço de Usuários. O mesmo vale para pré-condições que consultam contagens de usuários antes de alterar uma propriedade ou setor.

## Convenção proposta para os sufixos

Os 41 IDs sem sufixo, 255 com uma letra, 6 com duas letras e 2 encadeados receberão **um novo número sequencial por módulo, sem sufixo alfabético**. Assim, `-A`, `-AA` e `-D-A` não representam hierarquia no novo ID; cada título continua sendo uma regra independente. O identificador antigo ficará preservado, literalmente, apenas na futura tabela de correspondência. A ordem de numeração deve seguir a ordem dos títulos na fonte e respeitar qualquer numeração `RN-...` já existente; números removidos não podem ser reutilizados.

Para a tabela seguinte, a proposta de siglas é `ORG` (Estrutura Organizacional), `USER` (Usuários) e `ARQ` (Arquivos), com sequência numérica preenchida com zeros até pelo menos três posições, por exemplo `RN-ORG-001`. **Estas são siglas propostas para a conversão, não uma aprovação de governança.** Antes de atribuir números, confirmar as siglas e verificar colisões no acervo e no histórico; a tabela antiga → nova será a etapa seguinte.

## Classificação individual

Uma linha por título, na ordem da fonte. As 304 linhas abaixo têm IDs antigos únicos; nenhuma é um novo ID vigente.

| ID antigo | Título | Módulo dono |
| --- | --- | --- |
| `RB-GCA-070` | Conceito de propriedade | Estrutura Organizacional |
| `RB-GCA-071` | Identificação da propriedade | Estrutura Organizacional |
| `RB-GCA-072` | Status da propriedade | Estrutura Organizacional |
| `RB-GCA-073` | Propriedade em implantação | Estrutura Organizacional |
| `RB-GCA-074` | Propriedade ativa | Estrutura Organizacional |
| `RB-GCA-075` | Propriedade temporariamente suspensa | Estrutura Organizacional |
| `RB-GCA-075-A` | Dados obrigatórios da suspensão | Estrutura Organizacional |
| `RB-GCA-076` | Transições de status da propriedade | Estrutura Organizacional |
| `RB-GCA-077` | Suspensão sem prazo | Estrutura Organizacional |
| `RB-GCA-078` | Reativação da propriedade | Estrutura Organizacional |
| `RB-GCA-079` | Exclusão em produção | Estrutura Organizacional |
| `RB-GCA-079-A` | Exclusão em ambientes de teste | Estrutura Organizacional |
| `RB-GCA-085` | Restrição por usuários ativos | Estrutura Organizacional |
| `RB-GCA-085-A` | Suspensão não exige remoção de usuários | Estrutura Organizacional |
| `RB-GCA-085-B` | Preservação do histórico dos usuários | Estrutura Organizacional |
| `RB-GCA-085-C` | Pré-cadastros em andamento | Estrutura Organizacional |
| `RB-GCA-085-D` | Setores globais não são alterados | Estrutura Organizacional |
| `RB-GCA-085-E` | Demais propriedades não são afetadas | Estrutura Organizacional |
| `RB-GCA-085-F` | Encerramento automático Setor × Propriedade | Estrutura Organizacional |
| `RB-GCA-085-G` | Histórico Setor × Propriedade | Estrutura Organizacional |
| `RB-GCA-085-H` | Encerramento das responsabilidades | Estrutura Organizacional |
| `RB-GCA-085-I` | Outras responsabilidades permanecem | Estrutura Organizacional |
| `RB-GCA-085-J` | Histórico das responsabilidades | Estrutura Organizacional |
| `RB-GCA-085-K` | Bloqueio de novos vínculos em propriedade inativa | Estrutura Organizacional |
| `RB-GCA-085-L` | Indisponibilidade para seleção | Estrutura Organizacional |
| `RB-GCA-085-M` | Consulta histórica | Estrutura Organizacional |
| `RB-GCA-085-N` | Reativação não restaura vínculos | Estrutura Organizacional |
| `RB-GCA-085-O` | Novos vínculos após reativação | Estrutura Organizacional |
| `RB-GCA-085-P` | Pré-cadastros não são reabertos | Estrutura Organizacional |
| `RB-GCA-085-Q` | Histórico preservado após reativação | Estrutura Organizacional |
| `RB-GCA-086` | Responsável obrigatório da propriedade | Estrutura Organizacional |
| `RB-GCA-086-A` | Responsável na criação | Estrutura Organizacional |
| `RB-GCA-086-B` | Múltiplos responsáveis por propriedade | Estrutura Organizacional |
| `RB-GCA-086-C` | Responsável principal da propriedade | Estrutura Organizacional |
| `RB-GCA-086-D` | Único responsável torna-se principal | Estrutura Organizacional |
| `RB-GCA-086-E` | Responsáveis adicionais | Estrutura Organizacional |
| `RB-GCA-086-F` | Alteração do principal | Estrutura Organizacional |
| `RB-GCA-086-G` | Remoção do principal | Estrutura Organizacional |
| `RB-GCA-086-H` | Último responsável | Estrutura Organizacional |
| `RB-GCA-086-I` | Propriedade inativa | Estrutura Organizacional |
| `RB-GCA-087` | Responsabilidade específica de Setor × Propriedade | Estrutura Organizacional |
| `RB-GCA-087-A` | Múltiplos responsáveis específicos | Estrutura Organizacional |
| `RB-GCA-087-B` | Principal do setor | Estrutura Organizacional |
| `RB-GCA-087-C` | Único responsável específico torna-se principal | Estrutura Organizacional |
| `RB-GCA-087-D` | Responsáveis adicionais do setor | Estrutura Organizacional |
| `RB-GCA-087-E` | Ausência de responsável específico | Estrutura Organizacional |
| `RB-GCA-087-F` | Alteração ou encerramento do principal do setor | Estrutura Organizacional |
| `RB-GCA-087-G` | Retorno ao responsável da propriedade | Estrutura Organizacional |
| `RB-GCA-087-H` | Escopo da responsabilidade do setor | Estrutura Organizacional |
| `RB-GCA-088` | Usuário responsável por múltiplos setores | Estrutura Organizacional |
| `RB-GCA-088-A` | Vínculo oficial diferente do escopo de responsabilidade | Estrutura Organizacional |
| `RB-GCA-088-B` | Responsabilidade não cria estrutura | Estrutura Organizacional |
| `RB-GCA-088-C` | Responsabilidade não concede permissão | Estrutura Organizacional |
| `RB-GCA-088-D` | Histórico das responsabilidades | Estrutura Organizacional |
| `RB-GCA-089` | Histórico Setor × Propriedade | Estrutura Organizacional |
| `RB-GCA-089-A` | Usuários ativos impedem encerramento | Estrutura Organizacional |
| `RB-GCA-089-B` | Tratamento dos usuários antes do encerramento | Estrutura Organizacional |
| `RB-GCA-089-C` | Pré-cadastros impedem encerramento | Estrutura Organizacional |
| `RB-GCA-089-D` | Responsabilidades encerradas automaticamente | Estrutura Organizacional |
| `RB-GCA-089-E` | Cadastro global do setor permanece | Estrutura Organizacional |
| `RB-GCA-090` | Inativação global do setor | Estrutura Organizacional |
| `RB-GCA-090-A` | Usuários devem ser tratados antes da inativação | Estrutura Organizacional |
| `RB-GCA-090-B` | Pré-cadastros devem ser tratados | Estrutura Organizacional |
| `RB-GCA-090-C` | Responsabilidades devem estar encerradas | Estrutura Organizacional |
| `RB-GCA-090-D` | Histórico do setor | Estrutura Organizacional |
| `RB-GCA-091` | Código interno do setor | Estrutura Organizacional |
| `RB-GCA-091-A` | Nome único do setor | Estrutura Organizacional |
| `RB-GCA-091-B` | Renomeação do setor | Estrutura Organizacional |
| `RB-GCA-091-C` | Histórico da renomeação | Estrutura Organizacional |
| `RB-GCA-091-D` | Reativação do setor | Estrutura Organizacional |
| `RB-GCA-091-E` | Reativação não restaura vínculos | Estrutura Organizacional |
| `RB-GCA-091-F` | Exclusão em produção | Estrutura Organizacional |
| `RB-GCA-091-G` | Exclusão em teste | Estrutura Organizacional |
| `RB-GCA-092` | Cargo pertence a setor | Estrutura Organizacional |
| `RB-GCA-092-A` | Cargo não pode ser criado sem setor | Estrutura Organizacional |
| `RB-GCA-092-B` | Compatibilidade usuário × setor × cargo | Estrutura Organizacional |
| `RB-GCA-092-C` | Disponibilidade do cargo na propriedade | Estrutura Organizacional |
| `RB-GCA-092-D` | Nome único do cargo | Estrutura Organizacional |
| `RB-GCA-092-E` | Cargo pertence a um único setor | Estrutura Organizacional |
| `RB-GCA-092-F` | Cargo compatível com o setor | Estrutura Organizacional |
| `RB-GCA-092-G` | Duplicidade de nome | Estrutura Organizacional |
| `RB-GCA-093` | Status do cargo | Estrutura Organizacional |
| `RB-GCA-093-A` | Reativação do cargo | Estrutura Organizacional |
| `RB-GCA-093-B` | Ocupantes ativos impedem inativação | Estrutura Organizacional |
| `RB-GCA-093-C` | Tratamento dos ocupantes | Estrutura Organizacional |
| `RB-GCA-093-D` | Histórico de ocupantes | Estrutura Organizacional |
| `RB-GCA-093-E` | Reativação não restaura ocupantes | Estrutura Organizacional |
| `RB-GCA-094` | Código interno do cargo | Estrutura Organizacional |
| `RB-GCA-094-A` | Renomeação do cargo | Estrutura Organizacional |
| `RB-GCA-094-B` | Histórico da renomeação | Estrutura Organizacional |
| `RB-GCA-094-C` | Cargo não muda diretamente de setor | Estrutura Organizacional |
| `RB-GCA-094-D` | Novo cargo em transferência de setor | Estrutura Organizacional |
| `RB-GCA-094-E` | Histórico da transferência | Estrutura Organizacional |
| `RB-GCA-094-F` | Inativação automática por setor | Estrutura Organizacional |
| `RB-GCA-094-G` | Histórico da inativação automática | Estrutura Organizacional |
| `RB-GCA-095` | Exclusão de cargo em produção | Estrutura Organizacional |
| `RB-GCA-095-A` | Exclusão de cargo em teste | Estrutura Organizacional |
| `RB-GCA-095-B` | Cargo inativo não pode ser usado | Estrutura Organizacional |
| `RB-GCA-095-C` | Cargo inativo permanece no histórico | Estrutura Organizacional |
| `RB-GCA-095-D` | Pré-cadastros impedem inativação | Estrutura Organizacional |
| `RB-GCA-095-D-A` | Tratamento dos pré-cadastros | Estrutura Organizacional |
| `RB-GCA-095-D-B` | Histórico do pré-cadastro | Estrutura Organizacional |
| `RB-GCA-095-E` | Renomeação com ocupantes ativos | Estrutura Organizacional |
| `RB-GCA-095-F` | Renomeação não altera vínculo | Estrutura Organizacional |
| `RB-GCA-096` | Cargo somente em setor ativo | Estrutura Organizacional |
| `RB-GCA-096-A` | Status inicial | Estrutura Organizacional |
| `RB-GCA-096-B` | Campos obrigatórios | Estrutura Organizacional |
| `RB-GCA-096-C` | Descrição opcional | Estrutura Organizacional |
| `RB-GCA-096-D` | Geração automática do código | Estrutura Organizacional |
| `RB-GCA-096-E` | Código não reutilizável | Estrutura Organizacional |
| `RB-GCA-097` | Uma única propriedade oficial | Usuários |
| `RB-GCA-097-A` | Responsabilidade não cria vínculo de trabalho | Usuários |
| `RB-GCA-097-B` | Atuação eventual não altera propriedade oficial | Usuários |
| `RB-GCA-097-C` | Extras fora do vínculo organizacional | Usuários |
| `RB-GCA-097-D` | Propriedade oficial prevalece | Usuários |
| `RB-GCA-097-E` | Extra não altera setor ou cargo | Usuários |
| `RB-GCA-098` | Um único setor oficial | Usuários |
| `RB-GCA-098-A` | Atuação eventual em outro setor | Usuários |
| `RB-GCA-098-B` | Transferência encerra o setor anterior | Usuários |
| `RB-GCA-099` | Um único cargo oficial | Usuários |
| `RB-GCA-099-A` | Proibição de múltiplos vínculos oficiais | Usuários |
| `RB-GCA-099-B` | Vínculo completo obrigatório | Usuários |
| `RB-GCA-099-C` | Vínculo incompleto é inválido | Usuários |
| `RB-GCA-099-D` | Compatibilidade mínima | Usuários |
| `RB-GCA-102` | Alteração de cargo no mesmo setor | Usuários |
| `RB-GCA-102-A` | Propriedade e setor permanecem | Usuários |
| `RB-GCA-102-B` | Compatibilidade do novo cargo | Usuários |
| `RB-GCA-102-C` | Histórico do cargo anterior | Usuários |
| `RB-GCA-102-D` | Motivo e responsável | Usuários |
| `RB-GCA-102-E` | Apenas um cargo ativo | Usuários |
| `RB-GCA-100` | Transferência entre propriedades | Usuários |
| `RB-GCA-100-A` | Histórico do vínculo anterior | Usuários |
| `RB-GCA-100-B` | Setor obrigatório no destino | Usuários |
| `RB-GCA-100-C` | Cargo obrigatório no destino | Usuários |
| `RB-GCA-100-D` | Único vínculo ativo após conclusão | Usuários |
| `RB-GCA-101` | Transferência entre setores | Usuários |
| `RB-GCA-101-A` | Propriedade permanece a mesma | Usuários |
| `RB-GCA-101-B` | Histórico do vínculo anterior | Usuários |
| `RB-GCA-101-C` | Novo cargo obrigatório | Usuários |
| `RB-GCA-101-D` | Novo vínculo oficial | Usuários |
| `RB-GCA-101-E` | Origem envia a transferência | Usuários |
| `RB-GCA-101-F` | Aceite obrigatório do destino | Usuários |
| `RB-GCA-101-G` | Vínculo atual permanece enquanto pendente | Usuários |
| `RB-GCA-101-H` | Destino pode revisar o novo vínculo | Usuários |
| `RB-GCA-101-I` | Efetivação somente após aceite | Usuários |
| `RB-GCA-101-J` | Destino pode editar dados de destino | Usuários |
| `RB-GCA-101-K` | Destino pode alterar cargo sugerido | Usuários |
| `RB-GCA-101-L` | Restrição de edição | Usuários |
| `RB-GCA-101-M` | Aceite produz efeito organizacional | Usuários |
| `RB-GCA-101-N` | Rejeição pelo destino | Usuários |
| `RB-GCA-101-O` | Motivo obrigatório na rejeição | Usuários |
| `RB-GCA-101-P` | Rejeição preserva vínculo atual | Usuários |
| `RB-GCA-101-Q` | Rejeição retorna à origem | Usuários |
| `RB-GCA-101-R` | Histórico da rejeição | Usuários |
| `RB-GCA-101-S` | Reenvio após rejeição | Usuários |
| `RB-GCA-101-T` | Ajustes antes do reenvio | Usuários |
| `RB-GCA-101-U` | Histórico do reenvio | Usuários |
| `RB-GCA-101-V` | Novo aceite obrigatório | Usuários |
| `RB-GCA-103` | Solicitação da origem | Usuários |
| `RB-GCA-103-A` | Vínculo permanece ativo enquanto pendente | Usuários |
| `RB-GCA-103-B` | Destino revisa novo vínculo | Usuários |
| `RB-GCA-103-C` | Destino define setor e cargo válidos | Usuários |
| `RB-GCA-103-D` | Destino pode alterar proposta da origem | Usuários |
| `RB-GCA-103-E` | Aceite obrigatório | Usuários |
| `RB-GCA-103-F` | Encerramento do vínculo anterior | Usuários |
| `RB-GCA-103-G` | Rejeição pelo destino | Usuários |
| `RB-GCA-103-H` | Rejeição mantém vínculo atual | Usuários |
| `RB-GCA-103-I` | Reenvio | Usuários |
| `RB-GCA-103-J` | Histórico completo da transferência | Usuários |
| `RB-GCA-103-K` | Cancelamento pela origem antes do aceite | Usuários |
| `RB-GCA-103-L` | Motivo obrigatório no cancelamento da origem | Usuários |
| `RB-GCA-103-M` | Cancelamento não altera vínculo | Usuários |
| `RB-GCA-103-N` | Histórico do cancelamento | Usuários |
| `RB-GCA-103-O` | Tipo de efetivação | Usuários |
| `RB-GCA-103-P` | Transferência imediata | Usuários |
| `RB-GCA-103-Q` | Transferência agendada | Usuários |
| `RB-GCA-103-R` | Efetivação na data programada | Usuários |
| `RB-GCA-103-S` | Datas registradas | Usuários |
| `RB-GCA-103-T` | Revalidação antes da efetivação | Usuários |
| `RB-GCA-103-U` | Impedimentos na data programada | Usuários |
| `RB-GCA-103-V` | Vínculo atual permanece em caso de impedimento | Usuários |
| `RB-GCA-103-W` | Pendência para regularização | Usuários |
| `RB-GCA-103-X` | Cancelamento antes do aceite | Usuários |
| `RB-GCA-103-Y` | Cancelamento após aceite | Usuários |
| `RB-GCA-103-Z` | Motivo obrigatório após aceite | Usuários |
| `RB-GCA-103-AA` | Vínculo permanece inalterado | Usuários |
| `RB-GCA-103-AB` | Histórico de aceite e cancelamento | Usuários |
| `RB-GCA-103-AC` | Origem deve ser informada | Usuários |
| `RB-GCA-103-AD` | Transferência efetivada não é desfeita | Usuários |
| `RB-GCA-103-AE` | Retorno exige nova transferência | Usuários |
| `RB-GCA-103-AF` | Histórico de todas as movimentações | Usuários |
| `RB-GCA-104` | Inativação encerra o vínculo oficial | Usuários |
| `RB-GCA-104-A` | Histórico do vínculo encerrado | Usuários |
| `RB-GCA-104-B` | Usuário deixa de contar como ativo | Usuários |
| `RB-GCA-104-C` | Responsabilidades do usuário inativado | Estrutura Organizacional |
| `RB-GCA-104-D` | Proteção do último responsável obrigatório | Usuários |
| `RB-GCA-104-E` | Reativação não restaura vínculo | Usuários |
| `RB-GCA-104-F` | Novo vínculo obrigatório na reativação | Usuários |
| `RB-GCA-104-G` | Reativação não restaura responsabilidades | Estrutura Organizacional |
| `RB-GCA-105` | Gestor derivado da estrutura | Estrutura Organizacional |
| `RB-GCA-105-A` | Gestor pelo setor | Estrutura Organizacional |
| `RB-GCA-105-B` | Gestor pela propriedade | Estrutura Organizacional |
| `RB-GCA-105-C` | Responsáveis adicionais não substituem o gestor | Estrutura Organizacional |
| `RB-GCA-105-D` | Alteração de principal altera a referência | Estrutura Organizacional |
| `RB-GCA-105-E` | Transferência atualiza a referência do usuário | Estrutura Organizacional |
| `RB-GCA-105-F` | Gestor não depende do cargo | Estrutura Organizacional |
| `RB-GCA-106` | Modalidades de abrangência | Estrutura Organizacional |
| `RB-GCA-106-A` | Propriedades específicas | Estrutura Organizacional |
| `RB-GCA-106-B` | Escopo específico é fixo | Estrutura Organizacional |
| `RB-GCA-106-C` | Todos os hotéis | Estrutura Organizacional |
| `RB-GCA-106-D` | Todas as propriedades | Estrutura Organizacional |
| `RB-GCA-106-E` | Escopos não são propriedades | Estrutura Organizacional |
| `RB-GCA-106-F` | Modalidade única | Estrutura Organizacional |
| `RB-GCA-106-G` | Alteração de abrangência | Estrutura Organizacional |
| `RB-GCA-106-H` | Abrangência não cria responsabilidade | Estrutura Organizacional |
| `RB-GCA-106-I` | Não exibição como responsável local | Estrutura Organizacional |
| `RB-GCA-106-J` | Responsável principal preservado | Estrutura Organizacional |
| `RB-GCA-107` | Compatibilidade do vínculo organizacional | Usuários |
| `RB-GCA-107-A` | Status válido da propriedade | Usuários |
| `RB-GCA-107-B` | Propriedade inativa | Usuários |
| `RB-GCA-107-C` | Setor ativo | Usuários |
| `RB-GCA-107-D` | Setor × Propriedade ativo | Usuários |
| `RB-GCA-107-E` | Cargo ativo | Usuários |
| `RB-GCA-107-F` | Cargo pertence ao setor | Usuários |
| `RB-GCA-107-G` | Bloqueio da operação inválida | Usuários |
| `RB-GCA-108` | Elegibilidade para nova responsabilidade | Estrutura Organizacional |
| `RB-GCA-108-A` | Usuários não elegíveis | Estrutura Organizacional |
| `RB-GCA-108-B` | Responsabilidade de setor exige estrutura válida | Estrutura Organizacional |
| `RB-GCA-109` | Preservação da compatibilidade estrutural | Estrutura Organizacional |
| `RB-GCA-109-A` | Validação prévia de impactos | Estrutura Organizacional |
| `RB-GCA-109-B` | Usuários ativos bloqueiam alterações incompatíveis | Estrutura Organizacional |
| `RB-GCA-109-C` | Processos pendentes bloqueiam alterações incompatíveis | Estrutura Organizacional |
| `RB-GCA-109-D` | Regularização obrigatória | Estrutura Organizacional |
| `RB-GCA-109-E` | Proibição de inconsistência automática | Estrutura Organizacional |
| `RB-GCA-109-F` | Informação do impedimento | Estrutura Organizacional |
| `RB-GCA-109-G` | Aplicação transversal | Estrutura Organizacional |
| `RB-GCA-110` | Identificação de vínculo inconsistente | Usuários |
| `RB-GCA-110-A` | Visibilidade da inconsistência | Usuários |
| `RB-GCA-110-B` | Não correção automática | Usuários |
| `RB-GCA-110-C` | Responsável pela regularização | Usuários |
| `RB-GCA-110-D` | Autocorreção quando o próprio usuário for responsável | Usuários |
| `RB-GCA-110-E` | Formas de regularização | Usuários |
| `RB-GCA-110-F` | Preservação histórica da correção | Usuários |
| `RB-GCA-110-G` | Encerramento da sinalização | Usuários |
| `RB-GCA-110-H` | Manutenção da conta ativa | Usuários |
| `RB-GCA-110-I` | Restrição das operações dependentes | Usuários |
| `RB-GCA-110-J` | Proibição de inferência automática | Usuários |
| `RB-GCA-110-K` | Acesso durante a inconsistência | Usuários |
| `RB-GCA-111` | Independência entre vínculo e responsabilidade | Estrutura Organizacional |
| `RB-GCA-111-A` | Validação independente | Estrutura Organizacional |
| `RB-GCA-111-B` | Inconsistência da própria responsabilidade | Estrutura Organizacional |
| `RB-GCA-111-C` | Inativação continua tendo efeito | Estrutura Organizacional |
| `RB-GCA-112` | Rastreabilidade das alterações | Estrutura Organizacional |
| `RB-GCA-112-A` | Identificação da operação | Estrutura Organizacional |
| `RB-GCA-112-B` | Antes e depois | Estrutura Organizacional |
| `RB-GCA-112-C` | Motivo | Estrutura Organizacional |
| `RB-GCA-112-D` | Operações abrangidas | Estrutura Organizacional |
| `RB-GCA-112-E` | Histórico imutável funcionalmente | Estrutura Organizacional |
| `RB-GCA-112-F` | Encerramento em vez de sobrescrita | Estrutura Organizacional |
| `RB-GCA-112-G` | Consultas comuns | Estrutura Organizacional |
| `RB-GCA-112-H` | Separação de logs de segurança | Estrutura Organizacional |
| `RB-GCA-112-I` | Operações bloqueadas | Estrutura Organizacional |
| `RB-GCA-112-J` | Log técnico de bloqueios | Estrutura Organizacional |
| `RB-GCA-112-K` | Retenção por tempo indeterminado | Estrutura Organizacional |
| `RB-GCA-112-L` | Ausência de exclusão funcional | Estrutura Organizacional |
| `RB-GCA-112-M` | Exclusão técnica excepcional | Estrutura Organizacional |
| `RB-GCA-112-N` | Histórico permanente como regra de negócio | Estrutura Organizacional |
| `RB-GCA-113` | Priorização da situação atual | Estrutura Organizacional |
| `RB-GCA-113-A` | Histórico separado | Estrutura Organizacional |
| `RB-GCA-113-B` | Consulta de propriedade | Estrutura Organizacional |
| `RB-GCA-113-C` | Consulta de Setor × Propriedade | Estrutura Organizacional |
| `RB-GCA-113-D` | Consulta de cargo | Estrutura Organizacional |
| `RB-GCA-113-E` | Consulta de setor global | Estrutura Organizacional |
| `RB-GCA-113-F` | Registros inativos nas listagens | Estrutura Organizacional |
| `RB-GCA-113-G` | Filtro por situação | Estrutura Organizacional |
| `RB-GCA-113-H` | Propriedades operacionais por padrão | Estrutura Organizacional |
| `RB-GCA-113-I` | Setores e cargos operacionais por padrão | Estrutura Organizacional |
| `RB-GCA-113-J` | Vínculos encerrados | Estrutura Organizacional |
| `RB-GCA-114` | Relatórios organizacionais | Estrutura Organizacional |
| `RB-GCA-114-A` | Usuários por propriedade | Estrutura Organizacional |
| `RB-GCA-114-B` | Usuários por setor | Estrutura Organizacional |
| `RB-GCA-114-C` | Usuários por cargo | Estrutura Organizacional |
| `RB-GCA-114-D` | Setores por propriedade | Estrutura Organizacional |
| `RB-GCA-114-E` | Responsáveis por propriedade | Estrutura Organizacional |
| `RB-GCA-114-F` | Responsáveis por Setor × Propriedade | Estrutura Organizacional |
| `RB-GCA-114-G` | Inconsistências organizacionais | Estrutura Organizacional |
| `RB-GCA-114-H` | Filtros | Estrutura Organizacional |
| `RB-GCA-114-I` | Situação atual por padrão | Estrutura Organizacional |
| `RB-GCA-114-J` | Exportação | Estrutura Organizacional |
| `RB-GCA-114-K` | Respeito às autorizações | Estrutura Organizacional |
| `RB-GCA-114-L` | Consulta histórica por data | Estrutura Organizacional |
| `RB-GCA-114-M` | Reconstrução temporal | Estrutura Organizacional |
| `RB-GCA-114-N` | Elementos da fotografia histórica | Estrutura Organizacional |
| `RB-GCA-114-O` | Separação da situação atual | Estrutura Organizacional |
| `RB-GCA-114-P` | Exportação histórica | Estrutura Organizacional |
| `RB-GCA-114-Q` | Nomenclatura histórica | Estrutura Organizacional |
| `RB-GCA-115` | Formação da hierarquia | Estrutura Organizacional |
| `RB-GCA-115-A` | Responsável principal da propriedade | Estrutura Organizacional |
| `RB-GCA-115-B` | Responsável principal do setor | Estrutura Organizacional |
| `RB-GCA-115-C` | Setor sem responsável específico | Estrutura Organizacional |
| `RB-GCA-115-D` | Responsáveis adicionais | Estrutura Organizacional |
| `RB-GCA-115-E` | Cargo não determina hierarquia | Estrutura Organizacional |
| `RB-GCA-115-F` | Precedência do responsável principal da propriedade | Estrutura Organizacional |
| `RB-GCA-115-G` | Prevenção de ciclos | Estrutura Organizacional |

## Pontos para revisão

- `RB-GCA-112-D` enumera, no mesmo texto, operações estruturais e de usuários. Ficou classificada em Estrutura Organizacional por pertencer à seção de auditoria funcional da Estrutura, mas a futura separação de regras por módulo precisa preservar também o histórico das transferências no Serviço de Usuários. Esta classificação **não transfere a escrita de dados de Usuários** para Estrutura Organizacional.
- A atribuição de IDs e a movimentação de regras entre arquivos ainda não foram feitas. A revisão humana pode ajustar esta classificação antes da tabela de correspondência.
- Não há regra de binário, metadados ou ciclo de vida de arquivo nesta fonte; por isso o total de Arquivos é zero, e não uma omissão de módulo.

## Verificação

304 títulos lidos; 304 IDs antigos distintos; 197 atribuídos a Estrutura Organizacional, 107 a Usuários e 0 a Arquivos. O conteúdo funcional das regras não foi modificado.
