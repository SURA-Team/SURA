# Checklist de qualidade da especificação: Usuários — lista, convite, detalhe e inativação

**Finalidade**: validar a completude e a qualidade da especificação antes do planejamento
**Criada em**: 2026-11-23
**Funcionalidade**: [spec.md](../spec.md)

## Qualidade do conteúdo

- [x] Sem detalhes de implementação (linguagens, frameworks, APIs)
- [x] Focada no valor para o usuário e nas necessidades do negócio
- [x] Escrita para quem não é técnico
- [x] Todas as seções obrigatórias preenchidas

## Completude dos requisitos

- [ ] Nenhum marcador [NEEDS CLARIFICATION] restante (3 em aberto: FR-022, FR-025 e FR-026)
- [x] Requisitos testáveis e sem ambiguidade
- [x] Critérios de sucesso mensuráveis
- [x] Critérios de sucesso sem dependência de tecnologia
- [x] Todos os cenários de aceite definidos
- [x] Casos de borda identificados
- [x] Escopo claramente delimitado
- [x] Dependências e premissas identificadas

## Prontidão da funcionalidade

- [x] Todos os requisitos funcionais têm critério de aceite
- [x] Os cenários cobrem os fluxos principais
- [x] A funcionalidade atende aos resultados mensuráveis dos critérios de sucesso
- [x] Nenhum detalhe de implementação vaza para a especificação
- [x] Cada tela tem os estados aplicáveis e o frame do Figma (constituição, princípio VII)

## Observações

- Os 3 marcadores em aberto dependem de decisão (reativação, usuários sem nome na lista e máscara do CPF) e devem ser resolvidos pelo `/speckit-clarify` antes do `/speckit-plan`.
