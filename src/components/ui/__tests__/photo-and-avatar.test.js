jest.mock("expo-image", () => ({ Image: () => null }));

const { formatFileSize } = require("../PhotoField");
const { getInitials } = require("../Avatar");

describe("formatFileSize", () => {
  it("mostra MB com vírgula, como no PROP 02.5", () => {
    expect(formatFileSize(1.8 * 1024 * 1024)).toBe("1,8 MB");
  });

  it("mostra KB abaixo de 1 MB e nada sem tamanho", () => {
    expect(formatFileSize(820 * 1024)).toBe("820 KB");
    expect(formatFileSize(null)).toBe("");
  });
});

describe("getInitials", () => {
  it("usa o primeiro e o último nome", () => {
    expect(getInitials("Julio Souza")).toBe("JS");
    expect(getInitials("Marcos Vinícius Alencar")).toBe("MA");
    expect(getInitials("Ana")).toBe("A");
    expect(getInitials("")).toBe("");
  });
});
