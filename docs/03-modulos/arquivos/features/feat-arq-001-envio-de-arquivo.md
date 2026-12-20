---
tipo: feature
status: aprovado
identificador: FEAT-ARQ-001
modulo: arquivos
area: produto
atualizado_em: 2026-12-09
tags:
  - tipo/feature
  - status/aprovado
  - modulo/arquivos
  - area/produto
---

# FEAT-ARQ-001 — Envio de arquivo com detalhes

## Objetivo

Permitir que um colaborador anexe um arquivo ao SURA, informando os detalhes que identificam o arquivo, e que o arquivo só fique disponível depois de verificado.

## Atores

- Colaborador autenticado que envia o arquivo.
- Serviço de Arquivos, que registra, verifica e libera o arquivo.

## Pré-condições

- O colaborador está autenticado e tem permissão para enviar arquivos no contexto em que está.

## Fluxo principal

1. O colaborador escolhe o arquivo e informa os detalhes.
2. O sistema registra o arquivo e autoriza o envio do conteúdo, conforme o envio em duas etapas do [ADR-015](../../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md).
3. O conteúdo é enviado, e o arquivo entra em verificação.
4. O sistema confere o conteúdo real, os limites e a ausência de código malicioso, conforme o [ADR-023](../../../02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md).
5. Aprovado na verificação, o arquivo é liberado e pode ser vinculado e visualizado.

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| Tipo de arquivo não aceito | O envio é recusado, e o colaborador é informado do motivo |
| Arquivo acima do tamanho máximo | O envio é recusado, e o colaborador é informado do motivo |
| Conteúdo real diferente do tipo declarado | O arquivo é removido, e o colaborador é informado da recusa |
| Código malicioso encontrado | O arquivo é removido e é registrado evento de segurança, conforme o ADR-023 e o [ADR-008](../../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md) |
| Verificação sem resultado no prazo do ADR-023 | O arquivo é removido, sem liberação por omissão |
| Foto ou anexo enviado e não vinculado a nenhum registro | É removido pela rotina de órfãos depois de 24 horas, conforme o ADR-015 |
| Arquivo da biblioteca cujo conteúdo nunca chegou | O registro é removido pela rotina de órfãos depois de 24 horas; o arquivo da biblioteca liberado não é removido por ela, conforme o ADR-015 |

## Regras relacionadas

| Regra | Aplicação nesta feature |
| --- | --- |
| ADR-003 | O conteúdo fica em armazenamento privado, e a autorização e os metadados ficam no Serviço de Arquivos |
| ADR-015 | Envio em duas etapas e vínculo do arquivo ao registro pelo identificador |
| ADR-023 | Quarentena, verificação de conteúdo e antimalware antes da liberação |

## Estados e validações

| Elemento | Comportamento |
| --- | --- |
| Situação do arquivo | Em verificação, liberado ou removido. O arquivo em verificação é distinguível de um arquivo enviado e ainda não vinculado |
| Detalhes do arquivo | O Mapa do Módulo prevê nome, tipo, categoria, responsável pelo envio, data de envio, vínculo e permissão de visualização (status: em revisão) |
| Tipos e tamanho | Para fotos: JPEG, PNG, WebP e HEIC, até 10 MB, com HEIC convertido para JPEG, conforme o ADR-015. Para os demais usos, ver pendência |
| Conteúdo servido | É o arquivo reprocessado na verificação, e não necessariamente idêntico ao enviado |

## Critérios de aceite

- [ ] Um arquivo de tipo aceito e dentro do tamanho máximo é registrado e entra em verificação.
- [ ] Um arquivo em verificação não pode ser visualizado nem baixado.
- [ ] Um arquivo aprovado na verificação passa à situação liberado.
- [ ] Um arquivo de tipo não aceito é recusado no envio, com mensagem que indica o motivo.
- [ ] Um arquivo cujo conteúdo real não corresponde ao tipo declarado é removido.
- [ ] Um arquivo reprovado na varredura antimalware é removido e gera evento de segurança.
- [ ] Um arquivo sem resultado de verificação no prazo do ADR-023 é removido.
- [ ] O responsável pelo envio e a data de envio ficam registrados no arquivo.

## Referências

- [ADR-003 — Armazenamento de arquivos em buckets privados](../../../02-arquitetura/adrs/ADR-003-armazenamento-de-arquivos-em-buckets-privados.md)
- [ADR-015 — Fotos pelo Serviço de Arquivos](../../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md)
- [ADR-023 — Verificação de conteúdo e antimalware dos arquivos](../../../02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md)
- [ADR-008 — Retenção e integridade da auditoria](../../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md)
- [TASK-ARQ-001 — Envio e ciclo de vida no Serviço de Arquivos](../../../09-tasks/backend/task-arq-001-servico-de-arquivos-envio-e-ciclo-de-vida.md)
- [TASK-ARQ-002 — Quarentena e verificação de conteúdo dos arquivos](../../../09-tasks/backend/task-arq-002-quarentena-e-verificacao-de-conteudo.md)
- [Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../../../05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md), seções 6.3, 9.4 e 11.6 (status: em revisão)
- [TASK-DOC-032 — Definir as funcionalidades de Usuários, Estrutura Organizacional e Arquivos, incluindo a busca](../../../09-tasks/documentacao/task-doc-032-definir-funcionalidades-de-usuarios-estrutura-e-arquivos.md), item "Anexar arquivo, com detalhes"

## Pendências

> **PENDENTE:** definir tipos, tamanhos e retenção para arquivos que não são fotos, como documentos pessoais, admissionais e contratos. Item `INV-001` do [Inventário de anotações da TASK-DOC-027](../../../09-tasks/documentacao/inventario-task-doc-027.md). O ADR-023 exige que cada tipo novo defina sua própria validação.

> **PENDENTE:** confirmar quais detalhes são obrigatórios no envio. O Mapa do Módulo os lista, mas está em revisão.

> **PENDENTE:** definir se o envio de vários arquivos de uma vez faz parte desta feature.
