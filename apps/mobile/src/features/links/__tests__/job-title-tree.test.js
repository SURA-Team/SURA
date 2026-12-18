// Árvore de cargos da tela do cargo superior (VINC 08.50 e 08.53; D16 da
// pesquisa da SPEC-008).
import { buildJobTitleTree } from "../job-title-tree";

const DIRECTOR = { id: "d", name: "Diretor Financeiro", parentJobTitleId: null };
const MANAGER = { id: "g", name: "Gerente Financeiro", parentJobTitleId: "d" };
const ANALYST = { id: "a", name: "Analista Financeiro", parentJobTitleId: "g" };
const ASSISTANT = { id: "x", name: "Auxiliar Financeiro", parentJobTitleId: "a" };
const TRAINEE = { id: "t", name: "Aprendiz", parentJobTitleId: "a" };
const ALL = [ASSISTANT, TRAINEE, ANALYST, MANAGER, DIRECTOR];

function summary(rows) {
  return rows.map((row) => `${row.depth}:${row.name}${row.isCurrent ? "*" : ""}`);
}

describe("buildJobTitleTree", () => {
  it("mostra os cargos acima, o próprio cargo e os logo abaixo, por nome", () => {
    expect(summary(buildJobTitleTree(ALL, ANALYST, "g"))).toEqual([
      "0:Diretor Financeiro",
      "1:Gerente Financeiro",
      "2:Analista Financeiro*",
      "3:Aprendiz",
      "3:Auxiliar Financeiro",
    ]);
  });

  it("segue a escolha em andamento, e não o cargo superior gravado", () => {
    expect(summary(buildJobTitleTree(ALL, ANALYST, "d")).slice(0, 2)).toEqual([
      "0:Diretor Financeiro",
      "1:Analista Financeiro*",
    ]);
    expect(summary(buildJobTitleTree(ALL, ANALYST, null))[0]).toBe("0:Analista Financeiro*");
  });

  it("não entra em laço com um ciclo nem quebra sem o cargo", () => {
    const loop = [{ ...MANAGER, parentJobTitleId: "d" }, { ...DIRECTOR, parentJobTitleId: "g" }];

    expect(summary(buildJobTitleTree(loop, ANALYST, "g"))).toEqual([
      "0:Diretor Financeiro",
      "1:Gerente Financeiro",
      "2:Analista Financeiro*",
    ]);
    expect(buildJobTitleTree(ALL, null, "g")).toEqual([]);
  });
});
