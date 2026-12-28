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

- [x] Sem marcadores [NEEDS CLARIFICATION]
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
- DEC-048 decidida pela PO em 2026-12-07: o aviso a quem convidou sai desta spec (q1; hoje é da SPEC-040, pela DEC-060), e a exibição dos convites a cancelar nas cinco confirmações do aplicativo fica nesta spec (q2). Spec pronta para o `/speckit-plan`.
- Todas as telas têm frame com link na página da spec (PROP, SET, CARG e VINC 10.x), e os últimos pontos foram respondidos na DEC-083 (2026-12-10).
