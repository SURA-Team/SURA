# Guia de validação: Rascunho dos formulários

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md)

> O código só começa depois do parecer de LGPD do Jurídico (FR-013). Este guia vale depois da implementação.

## Pré-requisitos

- Node e as dependências de `apps/mobile` instaladas (`npm ci` em `apps/mobile`).
- Nenhum serviço do backend: o rascunho é local.

## Verificações automáticas

Rode em `apps/mobile/`:

```bash
npm test -- drafts
npm test
npm run lint
npx tsc --noEmit
```

Esperado:

- `services/__tests__/draft-*.test.js`: regras de validade (D10), valor vazio, divisão em partes, índice, cópia e remoção de arquivos, varredura dos vencidos e limpeza por usuário;
- `services/__tests__/auth-draft-cleanup.test.js`: logout, 401 depois da renovação, renovação recusada, troca de usuário e reinstalação apagam; desbloqueio cancelado e falta de conexão não apagam;
- `features/drafts/__tests__/use-form-draft.test.js` e `draft-acceptance.test.js`: um teste por cenário de aceite da spec, sobre o formulário de teste, com o nome do cenário no título (por exemplo, "cenário 1.3").

## Verificação manual no aparelho (Android e iOS)

Feita por quem liga o mecanismo num cadastro real (specs de cada módulo); aqui, com o formulário de teste num build de desenvolvimento, só se houver dúvida sobre o SecureStore ou o cache:

1. Preencher dois campos, sair do cadastro e voltar: aparece o aviso, sem selo; aceitar devolve os campos e a foto.
2. Com o rascunho guardado, apagar o cache do app nas configurações do Android e voltar: os campos voltam, a foto não, com o aviso do arquivo que sumiu.
3. Sair da conta e entrar de novo: nenhum aviso.
4. Adiantar o relógio do aparelho em 8 dias e abrir o app: nenhum aviso, e o diretório `sura-drafts` do cache fica vazio.
5. Modo avião: o rascunho é salvo e restaurado igual.
