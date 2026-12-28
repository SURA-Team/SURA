/* global __dirname */
// SPEC-014, cenário 4.2 (FR-008, FR-015): as edições de propriedade, setor e
// cargo continuam com "Descartar alterações?" no "Cancelar", e nem elas nem o
// autocadastro leem ou gravam rascunho. A prova é que nenhum módulo do
// rascunho é alcançável pelas importações dessas telas: sem o módulo, não há
// leitura nem gravação. A exceção é a limpeza (draft-cleanup), que chega pelo
// AuthProvider em toda tela e só apaga (D5): a busca para nela.
const fs = require("fs");
const path = require("path");

const SRC = path.resolve(__dirname, "../../..");
const EXTENSIONS = [".js", ".jsx"];
const DRAFT_MODULES = [
  path.join(SRC, "features", "drafts"),
  path.join(SRC, "services", "drafts"),
];

const CLEANUP_MODULE = path.join(SRC, "services", "drafts", "draft-cleanup.js");

const EDIT_SCREENS = {
  propriedade: "app/properties/[id]/edit.jsx",
  setor: "app/sectors/[id]/edit.jsx",
  cargo: "app/job-titles/[id]/edit.jsx",
};
const REGISTRATION_SCREEN = "app/first-access/registration.jsx";

function resolveFile(base) {
  const candidates = [
    base,
    ...EXTENSIONS.map((ext) => base + ext),
    ...EXTENSIONS.map((ext) => path.join(base, `index${ext}`)),
  ];
  return candidates.find((file) => fs.existsSync(file) && fs.statSync(file).isFile());
}

function resolveImport(specifier, fromFile) {
  if (specifier.startsWith("@/")) return resolveFile(path.join(SRC, specifier.slice(2)));
  if (specifier.startsWith(".")) return resolveFile(path.resolve(path.dirname(fromFile), specifier));
  return null; // pacote externo
}

const IMPORT_PATTERN = /(?:from\s+|require\(\s*|import\(\s*|import\s+)["']([^"']+)["']/g;

/** Arquivos do app alcançáveis pelas importações a partir de `entry`. */
function reachableFiles(entry) {
  const seen = new Set();
  const pending = [path.join(SRC, entry)];
  while (pending.length) {
    const file = pending.pop();
    if (seen.has(file) || file === CLEANUP_MODULE) continue;
    seen.add(file);
    const source = fs.readFileSync(file, "utf8");
    for (const [, specifier] of source.matchAll(IMPORT_PATTERN)) {
      const resolved = resolveImport(specifier, file);
      if (resolved) pending.push(resolved);
    }
  }
  return [...seen];
}

function draftModulesIn(files) {
  return files.filter((file) => DRAFT_MODULES.some((dir) => file.startsWith(dir + path.sep)));
}

describe.each(Object.entries(EDIT_SCREENS))("edição de %s", (_name, screen) => {
  const source = fs.readFileSync(path.join(SRC, screen), "utf8");

  it("não alcança nenhum módulo do rascunho", () => {
    const files = reachableFiles(screen);
    expect(files.length).toBeGreaterThan(5);
    expect(draftModulesIn(files)).toEqual([]);
  });

  it('o "Cancelar" com alterações continua abrindo "Descartar alterações?"', () => {
    const match = source.match(/if \(isDirty\) setDialog\((\w+)\(leaveForm\)\)/);
    expect(match).not.toBeNull();

    const dialogs = {
      ...require("@/features/properties/property-dialogs"),
      ...require("@/features/job-titles/job-title-dialogs"),
    };
    expect(dialogs[match[1]](() => {}).title).toBe("Descartar alterações?");
  });
});

describe("autocadastro", () => {
  it("não alcança nenhum módulo do rascunho (FR-015)", () => {
    const files = reachableFiles(REGISTRATION_SCREEN);
    expect(files.length).toBeGreaterThan(5);
    expect(draftModulesIn(files)).toEqual([]);
  });
});

describe("a verificação enxerga o rascunho quando ele está lá", () => {
  it("o formulário de teste alcança useFormDraft e draft-store", () => {
    const found = draftModulesIn(reachableFiles("features/drafts/__fixtures__/DraftTestForm.jsx"));
    const names = found.map((file) => path.basename(file));
    expect(names).toEqual(expect.arrayContaining(["useFormDraft.js", "draft-store.js"]));
  });
});
