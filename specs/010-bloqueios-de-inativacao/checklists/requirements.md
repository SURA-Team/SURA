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

- [ ] Sem marcadores [NEEDS CLARIFICATION] (3 em aberto, ver "Dúvidas em aberto" do spec.md)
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

- Os 3 marcadores em aberto (notificação, consulta prévia de convites, cargos retirados do setor no 409) precisam de decisão antes do `/speckit-plan`.
- Os frames PROP 03.1, SET 03.1, CARG 03.1 e VINC 14 ainda não tiveram o link identificado; a retirada de cargo da lista do setor não tem frame.
