# Checklist de qualidade da especificação: Bloqueios de inativação e cancelamento de convites

**Finalidade**: validar a completude e a qualidade da spec antes do planejamento
**Criada em**: 2026-11-23
**Funcionalidade**: [spec.md](../spec.md)

## Qualidade do conteúdo

- [x] Sem detalhes de implementação (linguagens, frameworks, APIs novas); as operações citadas já existem no contrato
- [x] Focada no valor para o usuário e na regra de negócio
- [x] Escrita para partes interessadas não técnicas
- [x] Todas as seções obrigatórias preenchidas

## Completude dos requisitos

- [ ] Sem marcadores [NEEDS CLARIFICATION] (2 em aberto, de escopo, na DEC-048; ver "Dúvidas em aberto" do spec.md)
- [x] Requisitos testáveis e sem ambiguidade
- [x] Critérios de sucesso mensuráveis
- [x] Critérios de sucesso sem detalhe de tecnologia
- [x] Cenários de aceite definidos
- [x] Casos de borda identificados
- [x] Escopo delimitado
- [x] Dependências e premissas identificadas

## Prontidão da funcionalidade

- [x] Requisitos funcionais com critério de aceite
- [x] Cenários cobrem os fluxos principais
- [x] Estados e frames do Figma de cada tela registrados
- [x] Sem detalhe de implementação no spec

## Observações

- Sessão de esclarecimento de 2026-12-07: a consulta prévia segue a DOC-066 c5, e os cargos que saem da lista do setor entram no 409 e na consulta prévia (Eduardo Kipper).
- Os 2 marcadores em aberto (aviso a quem convidou e exibição dos convites a cancelar no aplicativo) estão na DEC-048, com a PO. Não impedem o `/speckit-plan`, mas o plano não segue ao `/speckit-tasks` com eles em aberto.
- Os frames PROP 03.1, SET 03.1 e CARG 03.1 têm link; VINC 14 e VINC 12.2 ainda não, e a confirmação da retirada de cargo da lista do setor não tem frame.
