// Atribuir tarefa pelo Painel da equipe (SPEC-038, T030): o formulário com a pessoa já
// escolhida (cenário 3.1; TAR 38.15), os números na volta (3.2), a pessoa de outra
// propriedade, sem a opção (3.3; TAR 38.16), e a falta de conexão ou de permissão.
const {
  act,
  apiError,
  button,
  buttons,
  contextOf,
  createTask,
  goOffline,
  input,
  path,
  press,
  pressable,
  render,
  screen,
  setUp,
  tasksService,
  tearDown,
  texts,
  titles,
  type,
} = require("@/features/tasks/test-support/task-screens");
const {
  BEATRIZ,
  CARLOS,
  linkOf,
  MANAGER,
} = require("@/features/tasks/test-support/team-fixtures");
const { router } = require("expo-router");
const AssigneePicker = require("@/features/tasks/components/AssigneePicker").default;
const TeamMemberRow = require("@/features/tasks/components/TeamMemberRow").default;
const { currentTaskNotice } = require("@/features/tasks/task-notice");
const { setAssignTarget } = require("@/features/tasks/team/assign-target");
const { PERMISSIONS } = require("@/services/permissions/permissions-service");

const PANEL = "/tasks/team";
const personPath = (person) => `${PANEL}/${person.id}`;
const ASSIGN_CARLOS = `Atribuir tarefa a ${CARLOS.name.split(" ")[0]}`;
const FROM_TEAM = `Para ${CARLOS.name}, da sua equipe.`;
const hasAssignButton = () =>
  buttons().some((node) => node.props.label.startsWith("Atribuir tarefa"));

beforeEach(() => {
  setUp();
  setAssignTarget({ id: "ninguem" });
});
afterEach(tearDown);

describe("pessoa da propriedade do gestor", () => {
  it("abre o formulário com ela como responsável (cenário 3.1; TAR 38.15)", async () => {
    await render(MANAGER, [PANEL, personPath(CARLOS)]);

    await press(button(ASSIGN_CARLOS));

    // A rota leva só o id: nem o nome nem a foto.
    expect(path()).toBe(`/tasks/new?assigneeId=${CARLOS.id}`);
    expect(texts()).toEqual(
      expect.arrayContaining([
        "Nova tarefa",
        FROM_TEAM,
        CARLOS.name,
        `${linkOf(CARLOS).jobTitle.name} · ${linkOf(CARLOS).property.name}`,
        `Só você e ${CARLOS.name} veem esta tarefa.`,
      ]),
    );
    expect(texts()).not.toContain("Eu (lembrete)");
    expect(input("TÍTULO").props.placeholder).toBe("Ex.: Trocar as cortinas do 305");
    expect(button("Criar tarefa")).toBeDefined();
  });

  it("criada a tarefa, a pessoa e o painel já a contam (cenário 3.2)", async () => {
    await createTask({ title: "Levar as malas", assigneeId: CARLOS.id }, MANAGER);
    await render(MANAGER, [PANEL, personPath(CARLOS)]);
    expect(texts()).toContain("1 aberta");
    await press(button(ASSIGN_CARLOS));
    const create = jest.spyOn(tasksService, "createTask");

    await type("TÍTULO", "Trocar as cortinas do 305");
    await press(button("Criar tarefa"));

    expect(create).toHaveBeenCalledWith(
      { title: "Trocar as cortinas do 305", assigneeId: CARLOS.id },
      expect.any(String),
      contextOf(MANAGER),
    );
    expect(path()).toBe(personPath(CARLOS));
    expect(currentTaskNotice()).toBe(`Tarefa enviada para ${CARLOS.name}.`);
    expect(titles()).toEqual(
      expect.arrayContaining(["Levar as malas", "Trocar as cortinas do 305"]),
    );
    expect(texts()).toContain("2 abertas");

    await act(async () => router.back());
    const row = screen()
      .findAllByType(TeamMemberRow)
      .find((node) => node.props.member.id === CARLOS.id);
    expect(row.props.member.openCount).toBe(2);
  });

  it("depois de recarregar a página, abre na escolha do responsável", async () => {
    await render(MANAGER, [`/tasks/new?assigneeId=${CARLOS.id}`]);

    expect(screen().findAllByType(AssigneePicker)).toHaveLength(1);
  });

  it("trocada a pessoa, a frase da equipe sai", async () => {
    setAssignTarget({ id: CARLOS.id, name: CARLOS.name });
    await render(MANAGER, [`/tasks/new?assigneeId=${CARLOS.id}`]);
    expect(texts()).toContain(FROM_TEAM);

    await press(pressable("Trocar o responsável"));
    const picker = screen().findByType(AssigneePicker);
    await act(async () => picker.props.onSelect({ id: "user-6", name: "Outra Pessoa" }));

    expect(texts()).toContain("Outra Pessoa");
    expect(texts().some((text) => text.endsWith("da sua equipe."))).toBe(false);
  });

  it("sem conexão, atribuir fica indisponível (TAR 38.05)", async () => {
    await render(MANAGER, [PANEL, personPath(CARLOS)]);
    goOffline();
    jest.spyOn(tasksService, "getTeamPanel").mockRejectedValue(apiError(0, "NETWORK_ERROR"));
    await act(async () => router.push("/tasks"));
    await act(async () => router.back());

    expect(button(ASSIGN_CARLOS).props.disabled).toBe(true);
    expect(
      texts().some((text) => text.endsWith("Atribuir tarefa volta quando a internet voltar.")),
    ).toBe(true);
  });

  it("sem tasks.tasks.create, a opção não aparece", async () => {
    await render(MANAGER, [PANEL, personPath(CARLOS)], {
      granted: [PERMISSIONS.TASKS_READ, PERMISSIONS.TASKS_UPDATE],
    });

    expect(texts()).toContain(CARLOS.name);
    expect(hasAssignButton()).toBe(false);
  });
});

describe("pessoa de outra propriedade (cenário 3.3; TAR 38.16)", () => {
  it("não oferece atribuir e explica por quê", async () => {
    await render(MANAGER, [PANEL, personPath(BEATRIZ)]);

    expect(texts()).toContain(BEATRIZ.name);
    expect(hasAssignButton()).toBe(false);
    const notice = texts().find((text) => text.startsWith(`${BEATRIZ.name} é d`));
    expect(notice).toContain(linkOf(BEATRIZ).property.name);
    expect(notice).toContain(
      "Você acompanha as tarefas dessa pessoa, mas só atribui tarefas a colegas",
    );
    expect(notice).toContain(linkOf(CARLOS).property.name);
  });

  it("o servidor recusa a tentativa feita direto", async () => {
    await expect(
      tasksService.createTask(
        { title: "Conferir o enxoval", assigneeId: BEATRIZ.id },
        "chave-direta",
        contextOf(MANAGER),
      ),
    ).rejects.toMatchObject({
      status: 400,
      details: { field: "assigneeId", reason: "assignee_not_eligible" },
    });
  });
});
