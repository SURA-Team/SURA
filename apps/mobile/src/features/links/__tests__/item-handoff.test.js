// Passagem do item recém-cadastrado do cadastro para a seleção de Vínculos
// (SPEC-008, D6 revista em 2026-12-09; seção 5 de
// contracts/regras-do-aplicativo.md).
import {
  HANDOFF_KINDS,
  handoffItem,
  offerItemHandoff,
  resetItemHandoff,
  startItemHandoff,
  takeItemHandoff,
} from "../item-handoff";

const { CREATED_SECTOR, CREATED_JOB_TITLE } = HANDOFF_KINDS;

afterEach(() => {
  resetItemHandoff();
});

describe("item-handoff", () => {
  it("entrega o valor a quem o esperava, uma única vez", () => {
    startItemHandoff(CREATED_SECTOR);

    expect(offerItemHandoff(CREATED_SECTOR, { id: "s-new", name: "Spa" })).toBe(true);
    expect(takeItemHandoff(CREATED_SECTOR)).toEqual({ id: "s-new", name: "Spa" });
    expect(takeItemHandoff(CREATED_SECTOR)).toBeNull();
  });

  it("ignora a oferta sem espera do mesmo tipo", () => {
    expect(offerItemHandoff(CREATED_SECTOR, { id: "s-new", name: "Spa" })).toBe(false);
    expect(takeItemHandoff(CREATED_SECTOR)).toBeNull();

    startItemHandoff(CREATED_JOB_TITLE);
    expect(offerItemHandoff(CREATED_SECTOR, { id: "s-new", name: "Spa" })).toBe(false);
    expect(takeItemHandoff(CREATED_SECTOR)).toBeNull();
    expect(takeItemHandoff(CREATED_JOB_TITLE)).toBeNull();
  });

  it("encerra a espera ao voltar sem valor, como no cadastro cancelado", () => {
    startItemHandoff(CREATED_JOB_TITLE);

    expect(takeItemHandoff(CREATED_JOB_TITLE)).toBeNull();
    // Um cadastro concluído depois, por outro caminho, não marca nada.
    expect(offerItemHandoff(CREATED_JOB_TITLE, { id: "j-new", name: "Sommelier" })).toBe(false);
  });

  it("recomeça a espera a cada abertura", () => {
    startItemHandoff(CREATED_SECTOR);
    offerItemHandoff(CREATED_SECTOR, { id: "s-1", name: "Spa" });
    startItemHandoff(CREATED_SECTOR);

    expect(takeItemHandoff(CREATED_SECTOR)).toBeNull();
  });

  it("mantém esperas de tipos diferentes abertas ao mesmo tempo", () => {
    startItemHandoff(CREATED_SECTOR);
    startItemHandoff(CREATED_JOB_TITLE);

    offerItemHandoff(CREATED_SECTOR, { id: "s-new", name: "Spa" });
    expect(takeItemHandoff(CREATED_SECTOR)).toEqual({ id: "s-new", name: "Spa" });

    offerItemHandoff(CREATED_JOB_TITLE, { id: "j-new", name: "Sommelier" });
    expect(takeItemHandoff(CREATED_JOB_TITLE)).toEqual({ id: "j-new", name: "Sommelier" });
  });

  it("só existem as passagens do cadastro", () => {
    expect(Object.values(HANDOFF_KINDS)).toEqual(["createdSector", "createdJobTitle"]);
  });

  it("leva só o id e o nome do item", () => {
    expect(handoffItem({ id: "s-1", name: "Spa", status: "active" })).toEqual({
      id: "s-1",
      name: "Spa",
    });
    expect(handoffItem(null)).toBeNull();
  });
});
