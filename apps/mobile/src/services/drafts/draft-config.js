// Configuração do rascunho dos formulários (SPEC-014, D12).
//
// Pela DEC-104 q1, o mecanismo é feito antes do parecer de LGPD do Jurídico,
// mas nenhum cadastro real guarda rascunho antes dele (FR-013). Por isso
// `enabledFormTypes` começou vazia: quem ligar um cadastro acrescenta o tipo
// aqui, com o parecer ou a decisão registrados. Prazo e cópia de arquivos ficam aqui para o
// parecer poder mudá-los sem mexer no restante do código.
export const DRAFT_CONFIG = Object.freeze({
  validityDays: 7,
  keepFileCopies: true,
  // Propriedade ligada só com os dados da empresa, antes do parecer do
  // Jurídico (DEC-127 e DEC-129; SPEC-041). Para desligar, tire "property".
  enabledFormTypes: Object.freeze(["property"]),
});
