# Tarefas: Rascunho no cadastro de propriedade

**Entrada**: [spec.md](spec.md), com as respostas da DEC-129 (2026-12-19).

**Formato**: entrega simples aprovada pela DEC-129: sem `plan.md`; o mecanismo e a interface do gancho são os da [SPEC-014](../014-rascunho-de-formularios/contracts/use-form-draft.md).

## Implementação

- [X] T001 Ligar `property` em `enabledFormTypes` (`apps/mobile/src/services/drafts/draft-config.js`) e ajustar o teste da configuração (FR-001)
- [X] T002 Texto do aviso sem nome em `OFFER_BODY.property` (`apps/mobile/src/features/drafts/draft-messages.js`) (FR-012)
- [X] T003 Componentes reutilizáveis em `apps/mobile/src/features/drafts/components/`: `DraftOfferCard` (PROP 14.01), `DraftSavedBadge` (PROP 14.06) e `DraftOfflineBanner` (PROP 14.10), e o gancho `useIsOffline`
- [X] T004 `PropertyForm`: `useFormDraft` com `draftUserId`; grava só `PROPERTY_DRAFT_FIELDS` ao sair do campo, o tipo e o estado ao escolher e os campos da busca do CEP ao chegar; qualquer campo descarta o rascunho com o aviso aberto (FR-002 a FR-006)
- [X] T005 `PropertyDataStep` e `PropertyAddressStep`: `onFieldBlur` nos campos de texto, sem importar o rascunho (a edição continua sem ele, FR-009)
- [X] T006 `PropertyForm`: aviso, selo, faixas dos PROP 14.08, 14.09 e 14.10 e aviso flutuante do PROP 14.04; restauração na etapa Dados (FR-005, FR-007)
- [X] T007 `PropertyForm` e `app/properties/new.jsx`: o rascunho só é apagado com a confirmação do servidor (`onSubmit` devolve `true`); "Cancelar" pergunta só com campos fora do rascunho preenchidos (FR-008, FR-011)
- [X] T008 Testes em `apps/mobile/src/features/properties/__tests__/property-create-draft.test.js` (FR-010)
- [X] T009 Documentação do app: `docs/architecture.md`, `docs/security-and-data.md` e `docs/product-status.md`

## Verificação

- [ ] T010 Teste manual do `quickstart.md` da SPEC-014 no cadastro de propriedade, em Android e iOS, com a medição da gravação (abaixo de 100 ms) e da leitura (abaixo de 300 ms) (SC-003)
  - Parcial (2026-12-19): os 11 passos do roteiro do PR #221 passaram no Android, pelo Expo Go no modo mock. Faltam o iOS e a medição dos tempos.
- [ ] T011 Conferência da tela com os PROP 14.01 a 14.10, salvo as divergências registradas na spec (SC-004)
