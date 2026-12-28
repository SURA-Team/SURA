---
tipo: adr
status: aprovado
identificador: ADR-059
decisao: aceito
modulo: chat
area: arquitetura
atualizado_em: 2026-12-10
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - modulo/chat
  - area/arquitetura
---

# ADR-059 — Retenção e exclusão das mensagens do Chat

| Campo | Valor |
| --- | --- |
| Status | Aceito |
| Data | 2026-12-10 |
| Decisores | Tech Lead (Eduardo Kipper) |
| Decisão no Suricato | `DEC-007` (q1 e q3, confirmada em reunião em 2026-11-13) e `DEC-004` (q2 a q4), na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes). A forma de guardar e de apagar é resposta do Tech Lead de 2026-12-10 à brecha T8 do planejamento do Chat (SPEC-026, SPEC-029 e SPEC-031) |

## Contexto

As mensagens do Chat ficam guardadas no servidor, sem criptografia ponta a ponta, e o [HLD geral do SURA](../hld/hld-geral-sura.md) não define a retenção delas. A `DEC-007` q1 decidiu 5 anos para mensagens, anexos e versões anteriores, com exclusão automática depois desse prazo, num armazenamento que permita apagar. A `DEC-004` decidiu que a mensagem editada guarda a versão anterior no banco do Chat, com o mesmo prazo, e que a excluída deixa o aviso "mensagem apagada" ou "removida pela moderação", com a auditoria registrando só o fato, sem o texto. A `DEC-007` registrou que isso vira ADR, e ele ainda não existia.

As specs que dependem disso são a SPEC-026 — Histórico persistente e rolagem (PR #163), que traz o expurgo aos 5 anos, a SPEC-031 — Edição e exclusão de mensagens (PR #168) e a SPEC-029 — Envio de arquivos (PR #166). Outras specs do Chat guardam dados ligados à mensagem: recibos de entrega e leitura (SPEC-025), reações e respostas (SPEC-030), prévias de link (SPEC-032), índice de busca (SPEC-033) e fixadas e favoritas (SPEC-034).

No Serviço de Arquivos, o anexo é ligado à mensagem pelo `linkFile`, e o arquivo sem vínculo é removido pela rotina de órfãos do [ADR-015 — Fotos pelo Serviço de Arquivos](ADR-015-fotos-pelo-servico-de-arquivos.md), 24 horas depois do último desvínculo. O planejamento da SPEC-001 deixou o prazo de guarda dos arquivos da biblioteca como configuração, sem expurgo, até o parecer do jurídico.

A decisão é de mão única pelo [ADR-032 — Quem decide e como se aprova](ADR-032-quem-decide-e-como-se-aprova.md): define o que se apaga de dados já salvos e toca em LGPD.

## Decisão

1. **Prazo contado do envio.** A mensagem, as versões anteriores dela e os anexos ficam guardados por 5 anos a partir do envio da mensagem (`DEC-007` q1). A versão anterior sai junto com a mensagem, e não 5 anos depois da edição.
2. **Expurgo físico por rotina diária.** Uma rotina diária do Serviço de Chat (`chat-api`) apaga, com `DELETE` e em lotes, as mensagens que passaram do prazo. O prazo é configuração do serviço, com padrão de 5 anos, e pode ser trocado sem mudar código quando o jurídico ou o DPO se manifestarem. O banco do Chat não usa gravação que impeça a exclusão.
3. **O que sai junto.** O expurgo de uma mensagem apaga, na mesma transação, tudo o que o Chat guarda ligado a ela: versões anteriores, recibos de entrega e leitura, reações, respostas que apontam para ela (a resposta fica, sem a citação), prévia de link, entrada no índice de busca, fixação e favorito. Cada spec que cria um desses dados inclui no `plan.md` dela a remoção pelo expurgo.
4. **Anexos.** Depois de apagar a mensagem, o `chat-api` chama `unlinkFile` para cada anexo, e a rotina de órfãos do Serviço de Arquivos remove o arquivo 24 horas depois. Se a chamada falhar, a rotina do Chat tenta de novo na execução seguinte, a partir de uma lista de desvínculos pendentes que ela mesma guarda. O Serviço de Arquivos não tem um segundo prazo para anexos.
5. **Exclusão pelo autor e pela moderação.** Excluir uma mensagem (`DEC-004` q2 e q4) é exclusão lógica: os participantes passam a ver só o aviso, com autor e hora, e a API deixa de devolver o texto, os anexos e a prévia. O texto, as versões anteriores e o vínculo dos anexos ficam guardados no banco do Chat até o prazo do item 1, como a versão anterior da mensagem editada (`DEC-004` q3). O `chat-api` deixa de emitir URL de leitura para o anexo da mensagem excluída, e o `unlinkFile` só acontece no expurgo.
6. **Nenhuma rota lê o que foi apagado.** Nenhuma operação da API devolve versão anterior, texto de mensagem excluída nem anexo de mensagem excluída, nem para o `admin`. Um pedido do titular dos dados ou de uma autoridade é atendido caso a caso pelo encarregado (DPO), com intervenção técnica registrada, sem fluxo no produto (`DEC-007` q3).
7. **Auditoria só do fato.** Editar e excluir mensagem, pelo autor ou pela moderação, geram evento na categoria "Alterações de cadastro" do [ADR-008 — Retenção e integridade da auditoria](ADR-008-retencao-e-integridade-da-auditoria.md), com quem fez, a mensagem, a conversa, a ação e a hora, sem o texto (`DEC-004` q3). O expurgo gera um evento técnico por execução, com a quantidade apagada, sem identificar as mensagens.
8. **Colaborador inativado.** A inativação não apaga nada: as conversas continuam, com o nome marcado como "(inativo)", e as mensagens seguem o prazo do item 1 (`DEC-007` q2).

## Consequências

- Cada tabela nova do Chat ligada a uma mensagem precisa de chave para a mensagem e de remoção no expurgo. Quem revisa o `plan.md` de cada spec do Chat confere isso.
- Quem exclui uma mensagem não a apaga do servidor antes de 5 anos. A tela não promete exclusão definitiva, e a política de privacidade do SURA precisa dizer isso. Fica a ressalva da `DEC-007`: o prazo depende do parecer do jurídico ou do DPO, que segue `PENDENTE`.
- A busca da SPEC-033 só alcança o texto atual de mensagens não excluídas. As versões anteriores e o texto excluído ficam fora do índice.
- Mudar o prazo para menos de 5 anos é só configuração, mas apaga de vez o que já passou do novo prazo na execução seguinte. Mudar para mais de 5 anos não recupera o que já foi apagado.
- Para desfazer a exclusão lógica (apagar o texto na hora da exclusão), basta passar a limpar o texto na mesma transação. O que já foi guardado continua até o expurgo, ou é limpo por uma migração.

## Alternativas consideradas

| Alternativa | Por que não |
| --- | --- |
| Apagar o texto na hora em que o autor exclui | Contraria a `DEC-004` q3, que guarda a versão anterior da mensagem editada: editar para outro texto preservaria o original, e excluir não. A moderação também perderia a prova do conteúdo removido |
| Prazo contado da última edição | A `DEC-007` q1 trata a versão anterior junto com a mensagem. Contar da edição deixaria versões mais velhas que a própria mensagem |
| Prazo de anexo controlado pelo Serviço de Arquivos | Duplicaria a regra em dois serviços e poderia apagar o anexo antes da mensagem. O vínculo já resolve: sem mensagem, não há vínculo |
| Auditoria com o texto da mensagem | A auditoria do ADR-008 é imutável por 5 anos e não pode ser apagada nem a pedido do titular. O texto não deve ir para lá (minimização da LGPD, `DEC-004` q3) |
| Sem expurgo até o parecer do jurídico, como na biblioteca de Arquivos | A `DEC-007` q1 já decidiu os 5 anos com exclusão automática. O parecer pode mudar o prazo, que é configuração |

## Referências

- [ADR-008 — Retenção e integridade da auditoria](ADR-008-retencao-e-integridade-da-auditoria.md);
- [ADR-015 — Fotos pelo Serviço de Arquivos](ADR-015-fotos-pelo-servico-de-arquivos.md), rotina de órfãos;
- [ADR-029 — Histórico funcional separado da auditoria](ADR-029-historico-funcional-separado-da-auditoria.md);
- [ADR-042 — Canais automáticos e participação no Chat](ADR-042-canais-automaticos-e-participacao-no-chat.md);
- [ADR-054 — Modelo de acesso às pastas de Arquivos](ADR-054-modelo-de-acesso-as-pastas-de-arquivos.md), item 6 (anexo do Chat segue a autorização do Chat);
- [Contrato OpenAPI de Arquivos](../../04-contratos/openapi/arquivos.openapi.yaml), `linkFile` e `unlinkFile`;
- SPEC-026 — Histórico persistente e rolagem (PR #163), SPEC-029 — Envio de arquivos (PR #166) e SPEC-031 — Edição e exclusão de mensagens (PR #168).
