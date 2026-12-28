// Escopo do convite pelas permissões e pelo vínculo próprio (SPEC-015, cenário
// 2.2; research D6).
const { PERMISSIONS } = require("@/services/permissions/permissions-service");
const { resolveInvitationScope } = require("../invitation-scope");

const LINK = Object.freeze({ propertyId: "property-4", sectorId: "sector-recepcao" });
const invite = (scope) => ({ code: PERMISSIONS.USERS_INVITATIONS_CREATE, scope });

describe("resolveInvitationScope", () => {
  it("sem escopo, nada fica travado, com ou sem vínculo próprio", () => {
    expect(resolveInvitationScope([invite()], LINK)).toEqual({});
    expect(resolveInvitationScope([invite()], null)).toEqual({});
  });

  it("`property` trava a propriedade do vínculo", () => {
    expect(resolveInvitationScope([invite("property")], LINK)).toEqual({
      propertyId: "property-4",
    });
  });

  it("`sector` trava a propriedade e o setor do vínculo", () => {
    expect(resolveInvitationScope([invite("sector")], LINK)).toEqual(LINK);
  });

  it("soma as concessões: vale a mais ampla, em qualquer ordem", () => {
    expect(resolveInvitationScope([invite("sector"), invite("property")], LINK)).toEqual({
      propertyId: "property-4",
    });
    expect(resolveInvitationScope([invite("sector"), invite()], LINK)).toEqual({});
  });

  it("ignora o escopo das outras permissões", () => {
    const grants = [{ code: PERMISSIONS.USERS_READ }, invite("sector")];

    expect(resolveInvitationScope(grants, LINK)).toEqual(LINK);
  });

  it("só com escopo e sem vínculo próprio, nenhuma concessão vale", () => {
    expect(resolveInvitationScope([invite("property"), invite("sector")], null)).toBeNull();
  });

  it("sem a permissão ou com um escopo que a tela não avalia, nenhuma concessão vale", () => {
    expect(resolveInvitationScope([{ code: PERMISSIONS.USERS_READ }], LINK)).toBeNull();
    expect(resolveInvitationScope([invite("team")], LINK)).toBeNull();
  });

  it("o escopo das opções prevalece quando vem preenchido", () => {
    const optionsScope = { propertyId: "property-1", sectorId: "sector-financeiro" };

    expect(resolveInvitationScope([invite("property")], LINK, optionsScope)).toEqual(optionsScope);
    expect(resolveInvitationScope([invite()], null, optionsScope)).toEqual(optionsScope);
    expect(resolveInvitationScope([invite("property")], LINK, {})).toEqual({
      propertyId: "property-4",
    });
  });
});
