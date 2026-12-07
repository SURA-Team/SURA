// Mensagens do bloqueio da inativação do cargo (SPEC-007, cenário 2 da história
// 4; seção 6.2 das Mensagens; contracts/regras-do-aplicativo.md, seção 5).
import {
  describeJobTitleInactivationBlock,
  formatJobTitleUpdatedAt,
} from "../job-title-presentation";

// SPEC-007, história 3 (data-model.md, 2.2 Detalhe do cargo.updatedAt).
describe("data da última atualização", () => {
  it("\"Atualizado em DD/MM/AAAA\" no fuso do aparelho", () => {
    const value = "2026-11-04T13:00:00.000Z";
    const local = new Date(value);
    const expected = `Atualizado em ${String(local.getDate()).padStart(2, "0")}/${String(
      local.getMonth() + 1,
    ).padStart(2, "0")}/${local.getFullYear()}`;

    expect(formatJobTitleUpdatedAt(value)).toBe(expected);
  });

  it("sem `updatedAt` ou com valor inválido, nada", () => {
    expect(formatJobTitleUpdatedAt(undefined)).toBe("");
    expect(formatJobTitleUpdatedAt(null)).toBe("");
    expect(formatJobTitleUpdatedAt("ontem")).toBe("");
  });
});

function block(linkedUsersCount, pendingInvitationsCount = 0, subordinatesCount = 0, options) {
  return describeJobTitleInactivationBlock(
    { linkedUsersCount, effects: { pendingInvitationsCount, subordinatesCount } },
    options,
  ).split("\n\n");
}

describe("bloqueio da inativação do cargo", () => {
  it("mensagem com n = 1 e n = 15", () => {
    expect(block(1)).toEqual([
      "Este cargo ainda tem 1 colaborador. Transfira esse colaborador para outro cargo antes de inativá-lo.",
    ]);
    expect(block(15)).toEqual([
      "Este cargo ainda tem 15 colaboradores. Transfira esses colaboradores para outro cargo antes de inativá-lo.",
    ]);
  });

  it("complemento dos convites com 0, 1 e 4", () => {
    expect(block(2, 0)).toHaveLength(1);
    expect(block(2, 1)[1]).toBe(
      "Na inativação, 1 convite pendente para o cargo será cancelado, e quem o enviou será avisado.",
    );
    expect(block(2, 4)[1]).toBe(
      "Na inativação, 4 convites pendentes para o cargo serão cancelados, e quem enviou cada um será avisado.",
    );
  });

  it("complemento dos cargos inferiores com 0, 1 e 2, com cargo superior e no topo", () => {
    expect(block(2, 0, 0, { hasParent: true })).toHaveLength(1);
    expect(block(2, 0, 1, { hasParent: true })[1]).toBe(
      "Na inativação, 1 cargo diretamente abaixo deste passa a ficar abaixo do cargo superior dele.",
    );
    expect(block(2, 0, 2, { hasParent: true })[1]).toBe(
      "Na inativação, 2 cargos diretamente abaixo deste passam a ficar abaixo do cargo superior dele.",
    );
    expect(block(2, 0, 1)[1]).toBe(
      "Na inativação, 1 cargo diretamente abaixo deste passa ao topo da hierarquia.",
    );
    expect(block(2, 0, 2)[1]).toBe(
      "Na inativação, 2 cargos diretamente abaixo deste passam ao topo da hierarquia.",
    );
  });

  it("os dois complementos juntos, na ordem da seção 6.2", () => {
    expect(block(3, 2, 1, { hasParent: true })).toHaveLength(3);
  });
});
