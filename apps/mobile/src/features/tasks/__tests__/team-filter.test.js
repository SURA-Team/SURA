// Filtro por propriedade e setor do Painel da equipe (SPEC-038, T034): quem vê o filtro
// (cenários 4.1 e 4.3), os números que mudam com ele (4.2; TAR 38.08 a 38.10) e a unidade
// que deixou de ser do gestor.
const {
  act,
  apiError,
  button,
  contextOf,
  createTask,
  press,
  pressable,
  render,
  screen,
  setUp,
  tasksMock,
  tasksService,
  tearDown,
  texts,
} = require("@/features/tasks/test-support/task-screens");
const {
  BEATRIZ,
  CARLOS,
  FERNANDA,
  linkOf,
  MANAGER,
  SECTOR_MANAGER,
} = require("@/features/tasks/test-support/team-fixtures");
const BottomSheet = require("@/components/ui/BottomSheet").default;
const InlineSelect = require("@/components/ui/InlineSelect").default;
const TeamFilter = require("@/features/tasks/components/TeamFilter").default;
const TeamMemberRow = require("@/features/tasks/components/TeamMemberRow").default;

const PANEL = "/tasks/team";
const HOTEL = linkOf(FERNANDA).property;
const OTHER_HOTEL = linkOf(BEATRIZ).property;
const ROOMS = linkOf(FERNANDA).sector;
const RELOAD_ERROR = "Não foi possível atualizar o painel.";

const memberIds = () =>
  screen()
    .findAllByType(TeamMemberRow)
    .map((node) => node.props.member.id);

/** Escolhe a opção num dos seletores da folha. */
async function select(field, label) {
  await press(pressable(field));
  const options = screen()
    .findAllByType(InlineSelect)
    .find((node) => node.props.label === field);
  await press(
    options.findAll(
      (node) =>
        Boolean(node.props.onPress) &&
        node.props.accessibilityState?.selected !== undefined &&
        node.findAll((child) => child.props.children === label).length > 0,
    )[0],
  );
}

/** Abre a folha e escolhe a propriedade e, se houver, o setor. */
async function choose({ property, sector }) {
  await press(pressable("Filtrar por propriedade"));
  if (property) await select("Propriedade", property);
  if (sector) await select("Setor", sector);
}

beforeEach(setUp);
afterEach(tearDown);

describe("quem vê o filtro", () => {
  it("com uma unidade só, ele não aparece (cenário 4.3)", async () => {
    await render(SECTOR_MANAGER, [PANEL]);

    expect(memberIds().length).toBeGreaterThan(0);
    expect(screen().findAllByType(TeamFilter)).toHaveLength(0);
    expect(pressable("Filtrar por")).toBeUndefined();
  });

  it("com mais de uma, aparece com todas as pessoas (cenário 4.1; TAR 38.08)", async () => {
    await render(MANAGER, [PANEL]);

    expect(pressable("Filtrar por propriedade")).toBeDefined();
    expect(pressable("Filtrar por setor")).toBeDefined();
    expect(memberIds()).toEqual(expect.arrayContaining([CARLOS.id, FERNANDA.id, BEATRIZ.id]));
    expect(texts().some((text) => /^\d equipes · 2 propriedades · \d+ pessoas$/.test(text))).toBe(
      true,
    );
  });
});

describe("com o filtro (cenário 4.2)", () => {
  it("os indicadores e a lista são só da equipe escolhida (TAR 38.09 e 38.10)", async () => {
    await createTask({ title: "Trocar as cortinas", assigneeId: FERNANDA.id }, MANAGER);
    await createTask({ title: "Levar as malas", assigneeId: CARLOS.id }, MANAGER);
    await render(MANAGER, [PANEL]);
    const getTeamPanel = jest.spyOn(tasksService, "getTeamPanel");

    await choose({ property: HOTEL.name, sector: ROOMS.name });
    // Só muda ao aplicar.
    expect(getTeamPanel).not.toHaveBeenCalled();
    await press(button("Aplicar filtros"));

    expect(getTeamPanel).toHaveBeenLastCalledWith(
      { propertyId: HOTEL.id, sectorId: ROOMS.id },
      contextOf(MANAGER),
    );
    expect(screen().findAllByType(BottomSheet)).toHaveLength(0);
    expect(memberIds()).toContain(FERNANDA.id);
    expect(memberIds()).not.toContain(CARLOS.id);
    const count = memberIds().length;
    expect(texts()).toContain(
      `${ROOMS.name} · ${HOTEL.name} · ${count} ${count === 1 ? "pessoa" : "pessoas"}`,
    );
    expect(
      screen().findAll(
        (node) => typeof node.type === "string" && node.props.accessibilityLabel === "Abertas: 1",
      ),
    ).toHaveLength(1);
    expect(pressable(`Remover o filtro ${HOTEL.name}`)).toBeDefined();
    expect(pressable(`Remover o filtro ${ROOMS.name}`)).toBeDefined();
    expect(texts().some((text) => text.startsWith("Atualizado"))).toBe(false);
  });

  it("tirar o setor fica na propriedade, e limpar volta a todas", async () => {
    await render(MANAGER, [PANEL]);
    const everyone = memberIds();
    await choose({ property: HOTEL.name, sector: ROOMS.name });
    await press(button("Aplicar filtros"));

    await press(pressable(`Remover o filtro ${ROOMS.name}`));
    expect(memberIds()).toEqual(expect.arrayContaining([CARLOS.id, FERNANDA.id]));
    expect(memberIds()).not.toContain(BEATRIZ.id);

    const clear = screen().findAll(
      (node) =>
        Boolean(node.props.onPress) &&
        node.findAll((child) => child.props.children === "Limpar filtros").length > 0,
    );
    await press(clear.at(-1));
    expect(memberIds()).toEqual(everyone);
    expect(pressable("Filtrar por propriedade")).toBeDefined();
  });

  it("o setor escolhido sem a propriedade leva a propriedade junto", async () => {
    await render(MANAGER, [PANEL]);
    const getTeamPanel = jest.spyOn(tasksService, "getTeamPanel");

    await choose({ sector: `${linkOf(BEATRIZ).sector.name} · ${OTHER_HOTEL.name}` });
    await press(button("Aplicar filtros"));

    expect(getTeamPanel).toHaveBeenLastCalledWith(
      { propertyId: OTHER_HOTEL.id, sectorId: linkOf(BEATRIZ).sector.id },
      contextOf(MANAGER),
    );
    expect(memberIds()).toContain(BEATRIZ.id);
    expect(memberIds()).not.toContain(CARLOS.id);
  });

  it("fechar a folha descarta a escolha", async () => {
    await render(MANAGER, [PANEL]);
    const everyone = memberIds();

    await choose({ property: HOTEL.name });
    await act(async () => screen().findByType(BottomSheet).props.onClose());

    expect(memberIds()).toEqual(everyone);
    expect(pressable("Filtrar por propriedade")).toBeDefined();
  });
});

describe("falha ao filtrar", () => {
  it("mantém os números anteriores e tenta o mesmo filtro de novo", async () => {
    await render(MANAGER, [PANEL]);
    const everyone = memberIds();
    const getTeamPanel = jest
      .spyOn(tasksService, "getTeamPanel")
      .mockRejectedValueOnce(apiError(503, "SERVICE_UNAVAILABLE"));

    await choose({ property: OTHER_HOTEL.name });
    await press(button("Aplicar filtros"));
    expect(memberIds()).toEqual(everyone);
    expect(texts()).toContain(RELOAD_ERROR);
    expect(pressable("Filtrar por propriedade")).toBeDefined();

    await press(button("Tentar novamente"));
    expect(getTeamPanel).toHaveBeenLastCalledWith(
      { propertyId: OTHER_HOTEL.id },
      contextOf(MANAGER),
    );
    expect(memberIds()).toContain(BEATRIZ.id);
    expect(memberIds()).not.toContain(CARLOS.id);
  });

  it("a unidade que deixou de ser do gestor volta a todas (400)", async () => {
    await render(MANAGER, [PANEL]);
    const everyone = memberIds();
    jest
      .spyOn(tasksService, "getTeamPanel")
      .mockImplementation((params, context) =>
        params.propertyId
          ? Promise.reject(
              apiError(400, "VALIDATION_ERROR", { field: "propertyId", reason: "invalid_format" }),
            )
          : tasksMock.getTeamPanel(params, context),
      );

    await choose({ property: OTHER_HOTEL.name });
    await press(button("Aplicar filtros"));

    expect(memberIds()).toEqual(everyone);
    expect(pressable("Filtrar por propriedade")).toBeDefined();
    expect(texts()).not.toContain(RELOAD_ERROR);
  });
});
