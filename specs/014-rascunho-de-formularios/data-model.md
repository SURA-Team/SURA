# Modelo de dados: Rascunho dos formulários

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md)

Tudo fica no aparelho. Nenhum dado vai ao servidor nem muda contrato (FR-001).

## Tipo de cadastro

Lista fechada em `features/drafts/draft-form-types.js` (FR-004 e FR-015):

| Valor | Cadastro | Frames |
| --- | --- | --- |
| `property` | Cadastro de propriedade (com foto) | PROP 14.01 a 14.11 |
| `sector` | Cadastro de setor | SET 14.01 |
| `jobTitle` | Cadastro de cargo | CARG 14.01 |
| `fileUpload` | Envio de arquivo (um ou vários arquivos) | ARQ 14.01, 14.02 e 14.03 |
| `invitation` | Convite de colaborador | USR 14.01 |

Não há tipo para edições nem para o autocadastro (SPEC-017). O gancho recusa (erro de programação) um tipo fora da lista. Um tipo da lista que não esteja em `DRAFT_CONFIG.enabledFormTypes` (D12) deixa o gancho inerte: nada é lido nem gravado. A lista de tipos ligados começa vazia e só recebe um tipo depois do parecer do Jurídico (FR-013).

## Rascunho

Um por usuário e por tipo. JSON gravado em partes (D1).

| Campo | Tipo | Regra |
| --- | --- | --- |
| `version` | número | Versão do formato, começa em 1. Versão desconhecida = rascunho inexistente e apagado |
| `formType` | texto | Um dos tipos acima |
| `userId` | texto | Id do usuário da sessão (`session.user.id`) |
| `updatedAt` | número | Milissegundos do relógio do aparelho na última gravação; base da validade (FR-009, D10) |
| `label` | texto ou nulo | Nome mostrado no aviso, tirado do campo que o formulário indica (por exemplo, "Hotel Joinville" no PROP 14.01 e "ana.souza@email.com" no USR 14.01). No envio de arquivo, o aviso mostra a quantidade de arquivos, e não um nome (ARQ 14.01). O texto completo de cada aviso está em [contracts/use-form-draft.md](contracts/use-form-draft.md) |
| `values` | objeto | Só os campos preenchidos, como o formulário os tem (sem validação, FR-014). Campo vazio não entra |
| `attachments` | lista | Cópias guardadas (abaixo). Vazia quando não há arquivo |

**Validação na leitura**: JSON inválido, parte faltando, `version` desconhecida, `userId` ou `formType` diferente da chave, ou vencido (D10) → o rascunho é tratado como inexistente e apagado com as cópias.

**Valor vazio** (`draft-policy.isEmptyValue`): `null`, `undefined`, texto só com espaços, lista vazia e objeto sem valor preenchido. Um rascunho sem nenhum valor e sem anexo não é gravado (cenário 1.2).

## Cópia de arquivo (`attachments[]`)

| Campo | Tipo | Regra |
| --- | --- | --- |
| `field` | texto | Campo do formulário a que pertence (por exemplo, `photo` ou `files`) |
| `localUri` | texto ou nulo | `Paths.cache/sura-drafts/<userId>/<tipo>/<uuid>.<ext>` (D2). Nulo quando não há cópia (web ou `keepFileCopies` em `false`; D3 e D12) |
| `fileName` | texto | Nome original, só para mostrar |
| `contentType` | texto | Tipo informado pelo seletor |
| `sizeBytes` | número ou nulo | Tamanho informado |

Na web, e no celular com `DRAFT_CONFIG.keepFileCopies` em `false` (D12), não há cópia (D3): `attachments` guarda só os metadados, com `localUri` nulo. Ao restaurar, o arquivo conta como sumido, e aparece o aviso do FR-018 (DEC-103 q6).

## Índice

Chave `sura.drafts.index` no mesmo armazenamento: lista de `{ userId, formType, parts, updatedAt }`. Atualizado depois que as partes foram gravadas e antes de as partes serem apagadas. Serve para apagar tudo (logout, reinstalação), apagar os de outro usuário (login) e varrer os vencidos (D4).

## Chaves

| Chave | Conteúdo |
| --- | --- |
| `sura.drafts.index` | Índice |
| `sura.draft.<userId>.<formType>.<n>` | Parte `n` (0, 1, ...) do JSON do rascunho, até 2.000 bytes em UTF-8 |

As chaves do SecureStore só aceitam letras, números, `.`, `-` e `_`; o `userId` é um UUID.

## Estados do rascunho no formulário

```text
            abrir o cadastro
                  │
             [carregando] ── sem rascunho válido ──► [ativo, vazio]
                  │
            rascunho válido
                  │
               [aviso] ── aceitar ──► [ativo, restaurado] (selo ligado; aviso de arquivo que sumiu, se faltar cópia; no envio de arquivo, se faltar cópia, selo desligado)
                  │
     primeira mudança com valor
                  │
   descarta o anterior e as cópias ──► [ativo] (aviso flutuante "O rascunho anterior foi descartado.")

[ativo] ── sair de campo preenchido ──► grava (selo ligado) │ falha ──► saveFailed (PROP 14.09)
[ativo] ── falha só na cópia do arquivo ──► campos guardados, selo ligado, fileSaveFailed (FR-019)
[ativo] ── servidor confirma o cadastro ──► apaga o rascunho e as cópias (FR-010)
[ativo] ── envio falha ──► nada muda (PROP 14.08)
[ativo] ── Cancelar ──► sai, rascunho mantido (FR-008)
```

Fora do formulário: validade vencida, logout, expiração da sessão, troca de usuário e reinstalação apagam o rascunho e as cópias (FR-009, FR-016, T13).
