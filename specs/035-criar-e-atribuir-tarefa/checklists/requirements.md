# Checklist de qualidade da especificação: Criar e atribuir tarefa

**Finalidade**: validar a completude e a qualidade da spec antes do planejamento
**Criada em**: 2026-12-02
**Funcionalidade**: [spec.md](../spec.md)

## Qualidade do conteúdo

- [x] Sem detalhe de implementação (linguagens, frameworks, APIs)
- [x] Foco no valor para o usuário e na necessidade do negócio
- [x] Escrita para quem não é técnico
- [x] Todas as seções obrigatórias preenchidas

## Completude dos requisitos

- [x] Nenhum marcador [NEEDS CLARIFICATION] restante: resolvidos com a PO em 2026-12-02. Três dessas respostas são de mão única (guarda, inativação e transferência) e estão na DEC-024, confirmada em 2026-12-04 e registrada no ADR-046, conforme as Premissas.
- [x] Requisitos testáveis e sem ambiguidade
- [x] Critérios de sucesso mensuráveis
- [x] Critérios de sucesso sem tecnologia
- [x] Cenários de aceite definidos
- [x] Casos de borda identificados
- [x] Escopo delimitado
- [x] Dependências e premissas identificadas

## Prontidão da funcionalidade

- [x] Requisitos funcionais com critério de aceite
- [x] Cenários cobrem os fluxos principais
- [x] Estados das telas e frames do Figma registrados (constituição, princípio VII): cada linha da tabela "Estados das telas" tem o link do frame, na página SPEC 035 do arquivo WIREFRAME (2026-12-04). Os pedidos para a UX/UI têm proposta nos frames e esperam a validação da UX/UI
- [x] Permissões decididas: FR-005 a FR-008 seguem a DEC-023, de mão única, confirmada em 2026-12-04 e registrada no ADR-045
- [x] Sem detalhe de implementação na spec

## Notas

- As decisões usadas vêm da aba Decisões do Suricato, citadas pelo identificador: a DEC-022, decidida pela PO em 2026-12-02, e a DEC-023 e a DEC-024, decididas pelo Tech Lead com as respostas sugeridas pela PO e confirmadas em 2026-12-04.
- Está registrado no `spec.md` o pedido para a UX/UI decidir onde o módulo entra no app.
