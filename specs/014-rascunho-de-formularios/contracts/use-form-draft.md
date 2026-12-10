# Interface interna: `useFormDraft`

**Não é contrato de API.** Esta spec não muda nenhum contrato de `docs/04-contratos/` (FR-001). Este arquivo descreve a interface que os formulários de cadastro usam para ligar o rascunho, nas specs de cada módulo. Nomes e formas podem ser ajustados na implementação, com este arquivo atualizado na mesma branch.

## Entrada

```js
const draft = useFormDraft({
  formType,      // um de DRAFT_FORM_TYPES (data-model.md); outro valor lança erro
  userId,        // session.user.id; sem usuário, o gancho fica inerte (não lê nem grava)
  labelField,    // opcional: campo cujo valor aparece no aviso ("Hotel Joinville")
});
```

## Saída

| Nome | Tipo | Uso |
| --- | --- | --- |
| `status` | `"loading"` \| `"offer"` \| `"active"` | `loading`: lendo o rascunho (PROP 14.02); `offer`: há rascunho válido, formulário vazio com o aviso (PROP 14.01); `active`: sem aviso |
| `offerLabel` | texto ou nulo | Nome para o texto do aviso |
| `savedBadgeVisible` | booleano | Liga o selo "Rascunho salvo" (FR-003, PROP 14.05, 14.06; D11) |
| `notice` | `null` \| `{ kind, message }` | `kind`: `"discarded"` (DEC-071 q1, PROP 14.04), `"missingFile"` (DEC-071 q2, PROP 14.11, ARQ 14.02), `"saveFailed"` (PROP 14.09). O formulário decide como mostrar, conforme o frame |
| `dismissNotice()` | função | Fecha o aviso |
| `accept()` | função assíncrona → `{ values, files }` | Aceita o aviso; devolve os valores e, por campo, os arquivos que ainda existem (D8). O formulário aplica os valores |
| `fieldChanged(field, value)` | função | Chamar a cada mudança. Com `status = "offer"` e valor não vazio, descarta o rascunho anterior (FR-007, D7) |
| `fieldLeft(field, value)` | função | Chamar ao sair do campo. Valor não vazio: grava o campo e liga o selo (FR-002) |
| `attachFiles(field, files)` | função assíncrona | Chamar ao escolher foto ou arquivos (`toSelectedFile`). Copia para o cache e grava os metadados; falha na cópia não apaga os campos (D9) |
| `clearAfterSuccess()` | função assíncrona | Chamar **só** depois que o servidor confirmou o cadastro (FR-010). Falha no envio: não chamar |
| `cancel()` | função | Não apaga nada; existe para o formulário deixar explícito que "Cancelar" mantém o rascunho (FR-008) |

## Textos (`draft-messages.js`)

| Chave | Texto | Origem |
| --- | --- | --- |
| `OFFER_TITLE` | "Continuar de onde parou?" | FR-006 |
| `DISCARDED` | "O rascunho anterior foi descartado." | DEC-071 q1, PROP 14.04 |
| `MISSING_FILE` | "O arquivo escolhido antes não está mais no aparelho. Escolha de novo." (proposta) | DEC-071 q2, PROP 14.11, ARQ 14.02 |
| `SAVE_FAILED` | texto do PROP 14.09 (proposta da UX/UI, copiado do frame na implementação) | PROP 14.09 |

## O que o formulário continua fazendo

- desenhar o aviso, o selo e os avisos, conforme os frames de cada cadastro;
- não mostrar "Descartar alterações?" no "Cancelar" do cadastro (FR-008) e continuar mostrando na edição, que não usa o gancho;
- validar e enviar como hoje; o rascunho não valida nada (FR-014).
