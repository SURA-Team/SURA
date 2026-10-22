// Perfis (`Role`) do contrato de Usuários, só no mock (ADR-007 e ADR-030). Não
// existem perfis padrão além do `admin`, que é protegido e não pode ser
// vinculado a cargo; os demais são exemplos para exercitar o cadastro de cargo.

export const ROLES_MAX_PAGE_SIZE = 100;

export const MOCK_ROLES = Object.freeze(
  [
    ["admin", "Administrador", "Acesso total ao SURA.", true],
    ["colaborador", "Colaborador", "Acesso básico do funcionário.", false],
    ["gerente-de-hotel", "Gerente de hotel", "Gestão de uma propriedade.", false],
    ["governanca", "Governança", "Rotina da governança dos hotéis.", false],
    ["recepcao", "Recepção", "Rotina da recepção dos hotéis.", false],
    ["recursos-humanos", "Recursos Humanos", "Admissões, transferências e inativações.", false],
  ].map(([code, name, description, isProtected]) =>
    Object.freeze({ code, name, description, protected: isProtected, permissions: [] }),
  ),
);

// Cadastrar o cargo com este nome faz a segunda etapa, `replaceJobTitleRoles`,
// falhar com HTTP 503: o cargo fica criado e sem perfil (ADR-030).
export const MOCK_JOB_TITLE_ROLES_FAILURE_NAME = "falha nos perfis";
