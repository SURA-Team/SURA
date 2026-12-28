# Guia de validação: Envio de arquivos — imagens, documentos e áudio

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-17

Como conferir, no ambiente local, que a SPEC-029 funciona de ponta a ponta. As regras estão na [pesquisa](research.md) e no [modelo de dados](data-model.md); os contratos, em [contracts/README.md](contracts/README.md).

## Pré-requisitos

- Ambiente local do ADR-022 de pé (`infra/compose`), com o `chat-api` e o `files-api`, as migrações até `20261217_chat029_anexos` aplicadas e a varredura simulada do Serviço de Arquivos ligada (ADR-053, item 2).
- Três colaboradores ativos no Chat (A, B e C), todos com `files.chatAttachments.create`; um grupo "Escala" de A, B e C, e uma conversa 1 pra 1 entre A e B.
- A rotina `verify_attachments` em execução (no Compose, `chat-attachments`).

## Verificações automatizadas

```bash
python -m ruff check services/chat-api/src services/chat-api/tests services/files-api/src services/files-api/tests
python -m pytest services/chat-api services/files-api
npm --prefix apps/mobile run lint
npm --prefix apps/mobile test
npx --yes @redocly/cli@latest lint docs/04-contratos/openapi/chat.openapi.yaml docs/04-contratos/openapi/arquivos.openapi.yaml
```

Esperado: tudo verde. Os testes de contrato conferem `sendMessage` com anexo, `getMessageAttachmentUrl` e as operações de Arquivos contra os contratos oficiais; os de integração cobrem o envio, a verificação, a leitura por período, a compensação do vínculo e o expurgo.

## Cenários de ponta a ponta

| # | Passos | Resultado esperado | Cenário da spec |
| --- | --- | --- | --- |
| 1 | A escolhe uma foto JPEG, vê a prévia, escreve uma legenda e envia no grupo | B e C veem a imagem com a legenda, o autor e a hora (CHAT 29.06) | História 1, cenários 1 e 2 |
| 2 | A envia uma foto acima do teto do ADR-015 | O envio é recusado, com aviso do tamanho máximo | História 1, cenário 3 |
| 3 | Segurar a verificação simulada e enviar a foto | B e C veem "em verificação"; nenhuma URL é emitida (`getMessageAttachmentUrl` responde 409); liberada a foto, chega `message.updated` e a imagem aparece em até 10 s (CHAT 29.04 e 29.05) | História 1, cenário 4; SC-001 e SC-002 |
| 4 | Fazer a verificação simulada reprovar a foto | A vê o aviso de que não pôde ser enviada (CHAT 29.07); B e C não recebem o anexo | História 1, cenário 5 |
| 5 | B toca na imagem | Abre em tela cheia (CHAT 29.08) | História 1, cenário 6 |
| 6 | D, que nunca participou do grupo, chama `getMessageAttachmentUrl` direto na API | 404, igual ao de mensagem inexistente | História 1, cenário 7; SC-004 |
| 7 | A escolhe 10 fotos e envia; depois tenta 11 | As 10 aparecem num álbum de uma mensagem, com uma legenda opcional (CHAT 29.03); a 11ª é recusada com aviso do limite | História 1, cenários 8 e 9 |
| 8 | Num álbum de 3, reprovar a segunda | O álbum mostra as duas aprovadas a B e C; A vê o aviso da reprovada | História 1, cenário 10 |
| 9 | Com a varredura simulada ligada, A envia um PDF de 5 MB; depois um ZIP e um PDF de 26 MB | O PDF abre para B e C com nome, tipo e tamanho; o ZIP e o de 26 MB são recusados com aviso (CHAT 29.07) | História 2, cenários 2 a 4 |
| 10 | Num ambiente sem varredura configurada, A procura anexar um documento e chama `createFile` direto | A opção aparece como "Em breve" (CHAT 29.01); o servidor recusa o tipo | História 2, cenário 1; História 3, cenário 1 |
| 11 | Renomear um executável para `.pdf` e enviar | O arquivo é recusado pela verificação do conteúdo | História 2, cenário 5; SC-003 |
| 12 | A grava 30 s de áudio e envia; B ouve | B ouve na conversa, com a duração indicada (CHAT 29.09 e 29.06) | História 3, cenário 2 |
| 13 | A grava até 5 minutos | A gravação para sozinha; A envia ou descarta (CHAT 29.11) | História 3, cenário 3 |
| 14 | A cancela uma gravação em andamento; depois nega a permissão do microfone | Nada é enviado; o aviso mostra o caminho para conceder (CHAT 29.13) | História 3, cenários 4 e 5 |
| 15 | Cair a conexão durante o envio de uma foto; voltar | A mensagem fica "não enviada", com tentar de novo; a nova tentativa usa o mesmo `fileId` e não duplica (CHAT 29.07) | Casos de borda |
| 16 | A apaga a mensagem com a foto | B e C veem só o aviso; `getMessageAttachmentUrl` responde 404 | Casos de borda |
| 17 | C sai do grupo; A envia outra foto; C abre as duas | C vê só a anterior à saída | Casos de borda |
| 18 | Esperar a URL vencer e voltar à imagem | O aplicativo pede outra sem aviso | Casos de borda |
| 19 | Ligar o expurgo com prazo de 1 mês numa mensagem antiga com foto | A mensagem, o anexo e o vínculo saem; `pending_file_unlinks` esvazia e o arquivo vira órfão do Serviço de Arquivos | FR-008 |
| 20 | Anexar sem conexão | A opção fica indisponível, e os anexos já carregados continuam visíveis (CHAT 29.14) | Casos de borda |

Os cenários 1 a 11 e 15 a 19 também são testes automatizados de integração ou de contrato; os de tela (1, 5, 12 a 14, 18 e 20) têm teste do aplicativo e conferência com o Figma, e o resultado, tela por tela, vai na descrição do PR.
