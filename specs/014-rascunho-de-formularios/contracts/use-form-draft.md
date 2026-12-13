# Interface interna: `useFormDraft`

**Não é contrato de API.** Esta spec não muda nenhum contrato de `docs/04-contratos/` (FR-001). Este arquivo descreve a interface que os formulários de cadastro usam para ligar o rascunho, nas specs de cada módulo. Nomes e formas podem ser ajustados na implementação, com este arquivo atualizado na mesma branch.

## Entrada

```js
const draft = useFormDraft({
  formType,      // um de DRAFT_FORM_TYPES (data-model.md); outro valor lança erro
  userId,        // session.user.id; sem usuário ou com o tipo desligado em DRAFT_CONFIG (D12), o gancho fica inerte (não lê nem grava)
  labelField,    // opcional: campo cujo valor aparece no aviso ("Hotel Joinville")
});
```

## Saída

| Nome | Tipo | Uso |
| --- | --- | --- |
| `status` | `"loading"` \| `"offer"` \| `"active"` | `loading`: lendo o rascunho (PROP 14.02); `offer`: há rascunho válido, formulário vazio com o aviso (PROP 14.01); `active`: sem aviso |
| `offerLabel` | texto ou nulo | Nome para o texto do aviso (`Rascunho.label`) |
| `offerSavedAt` | número ou nulo | `Rascunho.updatedAt` do rascunho oferecido, para a data e a hora do aviso ("salvo neste celular em 07/12/2026, às 15:40", PROP 14.01) |
| `offerFileCount` | número | Quantidade de arquivos guardados no rascunho oferecido, para o aviso do envio de arquivo ("Encontramos um envio com 3 arquivos", ARQ 14.01) |
| `savedBadgeVisible` | booleano | Liga o selo "Rascunho salvo" (FR-003, PROP 14.05, 14.06; D11). Ao restaurar um envio de arquivo em que algum arquivo sumiu, fica desligado até a próxima gravação (FR-018, ARQ 14.02) |
| `notice` | `null` \| `{ kind, message, count? }` | `kind`: `"discarded"` (DEC-071 q1, PROP 14.04), `"missingFile"` (DEC-071 q2, PROP 14.11, ARQ 14.02; `count` é o número de arquivos que sumiram; quando outros arquivos voltaram, a mensagem é `MISSING_FILES_ONE` ou `MISSING_FILES_MANY`, FR-018), `"saveFailed"` (PROP 14.09, nada foi guardado; selo desligado), `"fileSaveFailed"` (FR-019: os campos foram guardados e só a cópia da foto ou dos arquivos falhou; selo ligado; mesma faixa do PROP 14.09). O formulário decide como mostrar, conforme o frame |
| `dismissNotice()` | função | Fecha o aviso. Não há botão de fechar (FR-020): o gancho fecha sozinho `discarded` 5 segundos depois de ligar, `missingFile` quando `attachFiles` recebe arquivos para o mesmo campo, `saveFailed` na próxima gravação bem-sucedida, e `fileSaveFailed` quando a cópia dá certo ou quando `attachFiles` recebe uma lista vazia para o campo (D9). O formulário chama `dismissNotice()` ao sair da tela |
| `accept()` | função assíncrona → `{ values, files }` | Aceita o aviso; devolve os valores e, por campo, os arquivos que ainda existem (D8). O formulário aplica os valores |
| `fieldChanged(field, value)` | função | Chamar a cada mudança. Com `status = "offer"` e valor não vazio, descarta o rascunho anterior (FR-007, D7) |
| `fieldLeft(field, value)` | função | Chamar ao sair do campo. Valor não vazio: grava o campo e liga o selo (FR-002). Se a cópia de um arquivo falhou antes, tenta de novo (D9) |
| `attachFiles(field, files)` | função assíncrona | Chamar ao escolher foto ou arquivos (`toSelectedFile`). Copia para o cache e grava os metadados; falha na cópia não apaga os campos e liga `fileSaveFailed` (FR-019, D9). O arquivo da lista que já é a cópia do rascunho (por exemplo, o devolvido por `accept`) é reaproveitado, sem nova cópia. Se só o arquivo foi escolhido, sem nenhum campo, e a cópia falhou, nada é gravado e `fileSaveFailed` liga do mesmo jeito. Na web, ou com `keepFileCopies` em `false`, grava só os metadados (D3, D12) |
| `clearAfterSuccess()` | função assíncrona | Chamar **só** depois que o servidor confirmou o cadastro (FR-010). Falha no envio: não chamar |
| `cancel()` | função | Não apaga nada; existe para o formulário deixar explícito que "Cancelar" mantém o rascunho (FR-008) |

## Textos (`draft-messages.js`)

| Chave | Texto | Origem |
| --- | --- | --- |
| `OFFER_TITLE` | "Continuar de onde parou?" | FR-006; PROP 14.01, SET 14.01, CARG 14.01, ARQ 14.01, USR 14.01 |
| `OFFER_BODY.property` | "Encontramos um rascunho da propriedade "{nome}", salvo neste celular em {dd/mm/aaaa}, às {hh:mm}." | PROP 14.01 |
| `OFFER_BODY.sector` | "Encontramos um rascunho do setor "{nome}", salvo neste celular em {dd/mm/aaaa}, às {hh:mm}." | SET 14.01 |
| `OFFER_BODY.jobTitle` | "Encontramos um rascunho do cargo "{nome}", salvo neste celular em {dd/mm/aaaa}, às {hh:mm}." | CARG 14.01 |
| `OFFER_BODY.fileUpload` | "Encontramos um envio com {n} arquivos, salvo neste celular em {dd/mm/aaaa}, às {hh:mm}." | ARQ 14.01 |
| `OFFER_BODY.invitation` | "Há um rascunho do convite para "{e-mail}" salvo neste celular em {dd/mm/aaaa}, {hh:mm}." | USR 14.01 |
| `OFFER_ACTION` | "Continuar de onde parou" | PROP 14.01, SET 14.01, CARG 14.01, ARQ 14.01, USR 14.01 |
| `OFFER_FOOTER` | "Se você começar do zero, o rascunho é apagado. Rascunhos ficam guardados por 7 dias." O número vem de `DRAFT_CONFIG.validityDays` (D12) | PROP 14.01, SET 14.01, CARG 14.01, ARQ 14.01, USR 14.01 |
| `SAVED_BADGE` | "Rascunho salvo" | FR-003; PROP 14.03, 14.06, ARQ 14.03 |
| `DISCARDED` | "O rascunho anterior foi descartado." | DEC-071 q1, PROP 14.04 |
| `MISSING_FILE` | "O arquivo escolhido antes não está mais no aparelho. Escolha de novo." (proposta) | DEC-071 q2, PROP 14.11, ARQ 14.02 |
| `MISSING_FILES_ONE` | "1 arquivo escolhido antes não está mais no aparelho. Escolha de novo." | FR-018; DEC-103 q1 (envio de arquivo: parte voltou e 1 arquivo sumiu; tela do ARQ 14.02) |
| `MISSING_FILES_MANY` | "{n} arquivos escolhidos antes não estão mais no aparelho. Escolha de novo." | FR-018; DEC-103 q1 (envio de arquivo: parte voltou e 2 ou mais sumiram; tela do ARQ 14.02) |
| `SAVE_FAILED` | "Não foi possível guardar o rascunho neste celular. Você pode continuar o cadastro normalmente." (proposta da UX/UI, nota da página) | PROP 14.09 |
| `FILE_SAVE_FAILED_PHOTO` | "Não foi possível guardar a foto neste celular. Os outros dados do rascunho foram salvos." (proposta) | FR-019; DEC-103 q3 (faixa do PROP 14.09) |
| `FILE_SAVE_FAILED_FILES` | "Não foi possível guardar os arquivos neste celular. Os outros dados do rascunho foram salvos." (proposta) | FR-019; DEC-103 q3 (faixa do PROP 14.09) |
| `SUBMIT_FAILED` | "Não foi possível cadastrar. Seu rascunho continua salvo neste celular." | PROP 14.08 |
| `OFFLINE` | "Sem internet. O rascunho continua sendo salvo neste celular." | PROP 14.10 |

Os textos entre chaves são preenchidos pelo formulário com `offerLabel`, `offerSavedAt` e `offerFileCount`. O botão "Tentar novamente" do PROP 14.08 é o do envio de cada cadastro e não está nesta lista.

PENDENTE (UX/UI): o modelo do USR 14.01 ("Há um rascunho… salvo neste celular em {data}, {hora}") é diferente do dos outros quatro avisos ("Encontramos um rascunho…, salvo neste celular em {data}, às {hora}"), e o ARQ 14.01 só mostra o plural ("3 arquivos"), sem o texto para 1 arquivo nem para o rascunho do envio sem arquivo, só com os detalhes. Vale o texto de cada frame até a UX/UI responder. Propostas: "Encontramos um rascunho do convite para "{e-mail}", salvo neste celular em {dd/mm/aaaa}, às {hh:mm}."; "Encontramos um envio com 1 arquivo, salvo neste celular em…"; e "Encontramos um rascunho do envio, salvo neste celular em…".

## O que o formulário continua fazendo

- desenhar o aviso, o selo e os avisos, conforme os frames de cada cadastro, sem botão de fechar (FR-020);
- tirar o aviso de envio que falhou (`SUBMIT_FAILED`, PROP 14.08) ao tocar em "Tentar novamente" ou ao sair da tela, e o de sem internet (`OFFLINE`, PROP 14.10) quando a conexão volta (FR-020);
- não mostrar "Descartar alterações?" no "Cancelar" do cadastro (FR-008) e continuar mostrando na edição, que não usa o gancho;
- validar e enviar como hoje; o rascunho não valida nada (FR-014).
