# Guia de validação: Rascunho dos formulários

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md)

> Este guia vale depois da implementação. Nenhum cadastro real guarda rascunho antes do parecer de LGPD do Jurídico (FR-013, DEC-104 q1): `enabledFormTypes` começa vazia (D12).

## Pré-requisitos

- Node e as dependências de `apps/mobile` instaladas (`npm ci` em `apps/mobile`).
- Nenhum serviço do backend: o rascunho é local.

## Verificações automáticas

Rode em `apps/mobile/`:

```bash
npm test -- draft
npm test
npm run lint
npx tsc --noEmit
```

Esperado:

- `services/__tests__/draft-*.test.js`: regras de validade (D10), valor vazio, divisão em partes, índice, cópia e remoção de arquivos, e varredura dos vencidos;
- `services/__tests__/auth-draft-cleanup.test.js`: logout, 401 depois da renovação, renovação recusada e troca de usuário apagam; desbloqueio cancelado e falta de conexão não apagam;
- `services/__tests__/fresh-install-drafts.test.js`: a reinstalação apaga;
- `features/drafts/__tests__/`: `draft-save`, `draft-resume`, `draft-missing-file`, `draft-cancel`, `draft-states`, `draft-discard`, `draft-submit`, `draft-expiry`, `draft-form-types` e `no-draft-screens`, com ao menos um teste por cenário de aceite da spec, sobre o formulário de teste, com o nome do cenário no título (por exemplo, "cenário 1.3").

## Verificação manual no aparelho (Android e iOS)

Feita por quem ligar o mecanismo num cadastro real (DEC-095 e DEC-099); aqui, com o formulário de teste num build de desenvolvimento, só se houver dúvida sobre o SecureStore ou o cache. Para o formulário de teste guardar rascunho, ligue o tipo dele em `draft-config.js` só na sua máquina, sem commitar, e use dados fictícios:

1. Preencher dois campos, sair do cadastro e voltar: aparece o aviso, sem selo; aceitar devolve os campos e a foto.
2. Com o rascunho guardado, apagar o cache do app nas configurações do Android e voltar: os campos voltam, a foto não, com o aviso do arquivo que sumiu.
3. Sair da conta e entrar de novo: nenhum aviso.
4. Com um rascunho com foto guardado, fechar o app, ligar o modo avião, adiantar o relógio do aparelho em 8 dias e abrir o app: o diretório `sura-drafts` do cache fica vazio (ver o passo 6 para listar). O modo avião é necessário: com rede, a renovação da sessão pode ser recusada e apagar todos os rascunhos (D5), e o passo passaria mesmo com a varredura (D4) quebrada.
5. Modo avião: o rascunho é salvo e restaurado igual.
6. Parte dos arquivos sumiu, 1 arquivo (FR-018): escolher 3 arquivos no campo de arquivos do formulário de teste e sair. Num build de desenvolvimento do Android, apagar só uma das cópias com `adb shell run-as com.anonymous.suraapp ls cache/sura-drafts/<userId>/fileUpload/` e `adb shell run-as com.anonymous.suraapp rm cache/sura-drafts/<userId>/fileUpload/<arquivo>`. Voltar e aceitar o aviso: os 2 arquivos que ficaram voltam na lista, e a faixa amarela diz "1 arquivo escolhido antes não está mais no aparelho. Escolha de novo." (tela do ARQ 14.02).
7. Parte dos arquivos sumiu, 2 ou mais (FR-018): repetir o passo 6 com 4 arquivos, apagando 2 cópias. Os 2 que ficaram voltam na lista, e a faixa amarela diz "2 arquivos escolhidos antes não estão mais no aparelho. Escolha de novo.".
