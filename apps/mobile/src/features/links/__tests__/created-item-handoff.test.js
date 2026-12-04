// Item recém-cadastrado que volta para a seleção de Vínculos (SPEC-008, D6;
// seção 5 de contracts/regras-do-aplicativo.md).
import {
  CREATED_ITEM_KINDS,
  offerCreatedItem,
  resetCreatedItemHandoff,
  startCreatedItemHandoff,
  takeCreatedItem,
} from "../created-item-handoff";

const { SECTOR, JOB_TITLE } = CREATED_ITEM_KINDS;

afterEach(() => {
  resetCreatedItemHandoff();
});

describe("created-item-handoff", () => {
  it("entrega o item à seleção que o esperava, uma única vez", () => {
    startCreatedItemHandoff(SECTOR);

    expect(offerCreatedItem(SECTOR, { id: "s-new", name: "Spa", status: "active" })).toBe(true);
    expect(takeCreatedItem(SECTOR)).toEqual({ id: "s-new", name: "Spa" });
    expect(takeCreatedItem(SECTOR)).toBeNull();
  });

  it("ignora a oferta sem seleção esperando o mesmo tipo", () => {
    expect(offerCreatedItem(SECTOR, { id: "s-new", name: "Spa" })).toBe(false);
    expect(takeCreatedItem(SECTOR)).toBeNull();

    startCreatedItemHandoff(JOB_TITLE);
    expect(offerCreatedItem(SECTOR, { id: "s-new", name: "Spa" })).toBe(false);
    expect(takeCreatedItem(SECTOR)).toBeNull();
    expect(takeCreatedItem(JOB_TITLE)).toBeNull();
  });

  it("encerra a espera ao voltar sem item, como no cadastro cancelado", () => {
    startCreatedItemHandoff(JOB_TITLE);

    expect(takeCreatedItem(JOB_TITLE)).toBeNull();
    // Um cadastro concluído depois, por outro caminho, não marca nada.
    expect(offerCreatedItem(JOB_TITLE, { id: "j-new", name: "Sommelier" })).toBe(false);
  });

  it("recomeça a espera a cada abertura do cadastro", () => {
    startCreatedItemHandoff(SECTOR);
    offerCreatedItem(SECTOR, { id: "s-1", name: "Spa" });
    startCreatedItemHandoff(SECTOR);

    expect(takeCreatedItem(SECTOR)).toBeNull();
  });
});
