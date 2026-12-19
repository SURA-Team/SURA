// Configuração do rascunho dos formulários (SPEC-014, D12).
//
// Pela DEC-104 q1, o mecanismo é feito antes do parecer de LGPD do Jurídico,
// mas nenhum cadastro real guarda rascunho antes dele (FR-013). Por isso
// `enabledFormTypes` começa vazia: quem ligar um cadastro acrescenta o tipo
// aqui, com o parecer registrado. Prazo e cópia de arquivos ficam aqui para o
// parecer poder mudá-los sem mexer no restante do código.
export const DRAFT_CONFIG = Object.freeze({
  validityDays: 7,
  keepFileCopies: true,
  enabledFormTypes: Object.freeze([]),
});
