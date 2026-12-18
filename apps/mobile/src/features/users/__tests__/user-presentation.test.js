// Nome e iniciais de quem ainda não tem nome, com o e-mail completo ou só o
// mascarado (SPEC-015, FR-025 e FR-026).
const { getDisplayName, getInitials } = require("../user-presentation");

describe("getDisplayName", () => {
  it("usa o nome, depois o e-mail e por fim o e-mail mascarado", () => {
    const email = "joao.pereira@exemplo.com";
    const maskedEmail = "j***@exemplo.com";

    expect(getDisplayName({ name: "João Pereira", email, maskedEmail })).toBe("João Pereira");
    expect(getDisplayName({ email, maskedEmail })).toBe(email);
    expect(getDisplayName({ maskedEmail })).toBe(maskedEmail);
    expect(getDisplayName({})).toBe("");
    expect(getDisplayName(undefined)).toBe("");
  });
});

describe("getInitials", () => {
  it("usa o nome e, sem ele, as duas primeiras letras do e-mail", () => {
    expect(getInitials({ name: "João Pereira", maskedEmail: "x***@exemplo.com" })).toBe("JP");
    expect(getInitials({ email: "bia.ramos@exemplo.com" })).toBe("BI");
    // A máscara só deixa ver a primeira.
    expect(getInitials({ maskedEmail: "b***@exemplo.com" })).toBe("B");
    expect(getInitials({})).toBe("?");
  });
});
