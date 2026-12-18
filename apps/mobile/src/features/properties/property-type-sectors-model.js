// Textos da alteração dos setores do tipo de propriedade (seção 5.6 da
// especificação de UX/UI de Estrutura Organizacional, seção 4.5 das Mensagens e
// ADR-017), usados em Vínculos → Propriedades (TASK-ORG-018). Sem estado e sem
// chamadas: a tela usa estas funções e os testes as exercitam direto.

/** Aviso na tela para as recusas que não têm pop-up (seção 4.5 das Mensagens). */
export function typeSectorsErrorMessage(error) {
  if (error?.code === "VALIDATION_ERROR" || error?.status === 400) {
    return "Um dos setores selecionados não existe mais. Nenhuma alteração foi feita. Atualize a lista e tente de novo.";
  }

  if (error?.code === "FORBIDDEN" || error?.status === 403) {
    return "Você não tem permissão para um dos setores selecionados. Nenhuma alteração foi feita.";
  }

  return "Não foi possível salvar os setores do tipo. Tente novamente em instantes.";
}

export const EMPTY_SELECTION_MESSAGE = "Selecione ao menos um setor para o tipo.";
