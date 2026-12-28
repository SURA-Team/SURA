// Resultado do lote (SPEC-018, T033 e T048; cenários 3.1, 3.2, 5.1 e 5.2; PROP
// 18.20 a 18.23), com o hook de verdade e o `transferUser` controlado.
const React = require("react");
const { act, create } = require("react-test-renderer");
const { ApiRequestError } = require("@/services/http/errors");
const usersService = require("@/services/users/users-service");

const { default: TransferBatchResult } = require("../components/TransferBatchResult");
const Button = require("@/components/ui/Button").default;
const {
  default: useCollaboratorTransfer,
  TRANSFER_STEP,
} = require("../use-collaborator-transfer");

jest.mock("expo-image", () => ({ Image: "ExpoImage" }));

const CONTEXT = {};
const DESTINATION = { id: "destino", name: "Hotel Centro" };
const MARINA = person("marina", "Marina Souza", "Administrativo", "Gerente");
const CARLOS = person("carlos", "Carlos Lima", "Recepção", "Recepcionista");
const RICARDO = person("ricardo", "Ricardo Alves", "Recepção", "Recepcionista");

let renderer;
let flow;
let transfer;
const onBackToProperty = jest.fn();

function person(id, name, sector, jobTitle) {
  return {
    id,
    name,
    sector: { id: `setor-${sector}`, name: sector },
    jobTitle: jobTitle ? { id: `cargo-${jobTitle}`, name: jobTitle } : undefined,
  };
}

function refusal(status, code, field) {
  return new ApiRequestError("Texto técnico do servidor", {
    status,
    code,
    details: field ? { field } : undefined,
  });
}

/** Só a etapa do resultado é mostrada; as outras têm os próprios testes. */
function Host() {
  const transferFlow = useCollaboratorTransfer("origem", CONTEXT);
  React.useEffect(() => {
    flow = transferFlow;
  });
  if (transferFlow.step !== TRANSFER_STEP.RESULT) return null;

  return React.createElement(TransferBatchResult, {
    batch: transferFlow.batch,
    results: transferFlow.results,
    originName: "Hotel Praia Grande",
    onRetry: transferFlow.retry,
    onChangeDestination: transferFlow.changeDestination,
    onBackToProperty,
  });
}

/** Respostas das próximas chamadas de `transferUser`: erro ou `warnings`. */
function answer(...answers) {
  for (const value of answers) {
    if (value instanceof Error) transfer.mockRejectedValueOnce(value);
    else transfer.mockResolvedValueOnce({ warnings: value ?? [] });
  }
}

async function chooseAndConfirm(destination) {
  act(() => flow.chooseDestination(destination));
  act(() => flow.askConfirmation());
  await act(async () => flow.confirm());
}

async function send(people, ...answers) {
  answer(...answers);
  await act(async () => {
    renderer = create(React.createElement(Host));
  });
  for (const item of people) act(() => flow.toggle(item));
  act(() => flow.openDestination());
  await chooseAndConfirm(DESTINATION);
}

function texts() {
  return renderer.root
    .findAll((node) => typeof node.type === "string" && typeof node.props.children === "string")
    .map((node) => node.props.children);
}

function button(prefix) {
  return renderer.root.findAll(
    (node) => node.type === Button && String(node.props.label).startsWith(prefix),
  )[0];
}

async function press(label) {
  await act(async () => {
    await button(label).props.onPress();
  });
}

function sentIds() {
  return transfer.mock.calls.map(([id]) => id);
}

beforeEach(() => {
  transfer = jest.spyOn(usersService, "transferUser");
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.restoreAllMocks();
  jest.clearAllMocks();
});

describe("resultado parcial (cenário 3.1; PROP 18.21)", () => {
  it("separa pelo nome quem foi de quem não foi, com o motivo e sem código técnico", async () => {
    await send([MARINA, CARLOS], null, refusal(403, "FORBIDDEN"));

    const shown = texts();
    expect(shown).toEqual([
      "Parte da transferência não foi feita",
      "1 colaborador foi transferido. Quem não foi continua em Hotel Praia Grande.",
      "TRANSFERIDOS (1)",
      "MS",
      "Marina Souza",
      "Agora em Hotel Centro",
      "NÃO TRANSFERIDOS (1)",
      "CL",
      "Carlos Lima",
      "Seu perfil não permite transferir este colaborador.",
      "Tentar novamente (1)",
      "Voltar para a propriedade",
    ]);
    expect(shown.join(" ")).not.toMatch(/FORBIDDEN|403|técnico/);

    await press("Voltar para a propriedade");
    expect(onBackToProperty).toHaveBeenCalledTimes(1);
  });

  it("um motivo desconhecido tem texto próprio", async () => {
    await send([MARINA, CARLOS], null, refusal(409, "CODIGO_NOVO"));

    expect(texts()).toContain("Não foi possível transferir este colaborador.");
    expect(texts().join(" ")).not.toContain("CODIGO_NOVO");
  });

  it("não diz que continua na origem quem já pode ter saído dela (cenário 2.2)", async () => {
    await send([MARINA, CARLOS], null, refusal(409, "TRANSFER_SAME_DESTINATION"));

    expect(texts()).toEqual(
      expect.arrayContaining([
        "1 colaborador foi transferido.",
        "Este colaborador já está na propriedade de destino.",
      ]),
    );
  });

  it("quem ainda não tem nome aparece com o cargo e o setor (DEC-109 q4)", async () => {
    const unnamed = person("debora", undefined, "Recepção", "Recepcionista");
    await send([MARINA, unnamed], null, refusal(403, "FORBIDDEN"));

    expect(texts()).toEqual(
      expect.arrayContaining(["Cadastro pendente", "Recepcionista · Recepção"]),
    );
  });

  it("o aviso de limite de responsáveis fica com o transferido, e não é recusa (DEC-109 q2)", async () => {
    await send([MARINA], [
      { code: "PROPERTY_MANAGERS_LIMIT_REACHED", propertyId: "destino", propertyName: "Hotel Centro" },
    ]);

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Colaborador transferido",
        "TRANSFERIDOS (1)",
        "Marina Souza passou para a propriedade Hotel Centro, mas não virou responsável por ela: a propriedade Hotel Centro já tem 5 responsáveis.",
      ]),
    );
    expect(texts().some((text) => text.startsWith("NÃO TRANSFERIDOS"))).toBe(false);
    expect(button("Tentar novamente")).toBeUndefined();
  });
});

describe("\"Tentar novamente\" (DEC-075 q1)", () => {
  it("envia só os recusados e mantém os transferidos no resultado", async () => {
    await send([MARINA, CARLOS, RICARDO], null, refusal(403, "FORBIDDEN"), null);
    expect(sentIds()).toEqual(["marina", "carlos", "ricardo"]);

    transfer.mockClear();
    answer(null);
    await press("Tentar novamente (1)");

    expect(sentIds()).toEqual(["carlos"]);
    expect(transfer.mock.calls[0][1].propertyId).toBe("destino");
    expect(texts()).toEqual(
      expect.arrayContaining([
        "Colaboradores transferidos",
        "TRANSFERIDOS (3)",
        "Marina Souza",
        "Carlos Lima",
        "Ricardo Alves",
      ]),
    );
  });

  it("recusado de novo, continua com o motivo e pode ser tentado outra vez", async () => {
    await send([MARINA, CARLOS], null, refusal(403, "FORBIDDEN"));

    answer(refusal(409, "USER_LINK_CHANGED"));
    await press("Tentar novamente");
    expect(texts()).toEqual(
      expect.arrayContaining([
        "TRANSFERIDOS (1)",
        "Os dados deste colaborador mudaram. Atualize a lista e confira.",
      ]),
    );

    answer(null);
    await press("Tentar novamente");
    expect(texts()).toContain("TRANSFERIDOS (2)");
  });

  it("o toque duplo envia uma vez só", async () => {
    await send([MARINA, CARLOS], null, refusal(403, "FORBIDDEN"));
    transfer.mockClear();
    answer(null);
    const { onPress } = button("Tentar novamente").props;

    await act(async () => {
      onPress();
      onPress();
    });
    await act(async () => onPress());

    expect(sentIds()).toEqual(["carlos"]);
  });
});

describe("lote interrompido (cenário 3.2; PROP 18.22)", () => {
  it("sem conexão, diferencia os transferidos dos não processados", async () => {
    await send([MARINA, CARLOS, RICARDO], null, refusal(0, "NETWORK_ERROR"));

    expect(sentIds()).toEqual(["marina", "carlos"]);
    expect(texts()).toEqual([
      "A transferência foi interrompida",
      "A internet caiu no meio da transferência. Confira quem foi transferido antes de tentar novamente.",
      "TRANSFERIDOS (1)",
      "MS",
      "Marina Souza",
      "Agora em Hotel Centro",
      "AINDA NÃO TRANSFERIDOS (2)",
      "CL",
      "Carlos Lima",
      // Sem resposta, a tela não afirma que ele não foi.
      "A resposta não chegou. Tente novamente para confirmar.",
      "RA",
      "Ricardo Alves",
      "Não foi transferido: a internet caiu antes.",
      "Tentar novamente (2)",
      "Voltar para a propriedade",
    ]);
  });

  it.each([
    // O cliente HTTP desiste sem `status`, mas a internet não caiu.
    [0, "REQUEST_TIMEOUT"],
    [503, "SERVICE_UNAVAILABLE"],
  ])("falha do serviço (%i %s): a causa é a do PROP 18.09 (DEC-109 q3)", async (status, code) => {
    await send([MARINA, CARLOS], refusal(status, code));

    expect(texts()).toEqual(
      expect.arrayContaining([
        "A transferência foi interrompida",
        "Serviço indisponível no momento. Confira quem foi transferido antes de tentar novamente em alguns instantes.",
        "AINDA NÃO TRANSFERIDOS (2)",
        "Não foi transferido: o serviço ficou indisponível antes.",
      ]),
    );
    expect(texts().some((text) => text.startsWith("TRANSFERIDOS"))).toBe(false);
    expect(texts().join(" ")).not.toContain("internet");
  });

  it("excesso de pedidos (429): não aparece como serviço indisponível", async () => {
    await send([MARINA, CARLOS], refusal(429, "RATE_LIMITED"));

    expect(texts()).toEqual(
      expect.arrayContaining([
        "A transferência foi interrompida",
        "Aguarde alguns minutos e tente novamente.",
        "AINDA NÃO TRANSFERIDOS (2)",
        "Não foi transferido.",
      ]),
    );
    expect(texts().join(" ")).not.toContain("indisponível");
    expect(texts().join(" ")).not.toContain("internet");
  });

  it("sessão encerrada (401): não aparece como serviço indisponível", async () => {
    await send([MARINA, CARLOS], refusal(401, "SESSION_ENDED"));

    expect(texts()).toEqual(
      expect.arrayContaining(["A transferência foi interrompida", "Não foi transferido."]),
    );
    expect(texts().join(" ")).not.toContain("indisponível");
  });

  it("na nova tentativa, quem já está no destino conta como transferido (D7)", async () => {
    await send([MARINA, CARLOS], null, refusal(0, "NETWORK_ERROR"));

    answer(refusal(409, "TRANSFER_SAME_DESTINATION"));
    await press("Tentar novamente");

    expect(texts()).toEqual(
      expect.arrayContaining(["Colaboradores transferidos", "TRANSFERIDOS (2)"]),
    );
  });
});

describe("destino sem o setor ou o cargo (cenários 5.1 e 5.2)", () => {
  const SECTOR = "A propriedade de destino não tem o setor deste colaborador.";
  const JOB_TITLE = "O cargo deste colaborador não está disponível na propriedade de destino.";

  it("a pessoa é recusada com o motivo, e o setor enviado é sempre o atual", async () => {
    const withoutJobTitle = person("ricardo", "Ricardo Alves", "Recepção");
    await send(
      [MARINA, CARLOS, withoutJobTitle],
      null,
      refusal(400, "VALIDATION_ERROR", "sectorId"),
    );

    expect(texts()).toEqual(expect.arrayContaining(["TRANSFERIDOS (1)", SECTOR, JOB_TITLE]));

    // Nem na nova tentativa o setor muda; sem cargo, não há chamada.
    answer(refusal(400, "VALIDATION_ERROR", "jobTitleId"));
    await press("Tentar novamente (2)");
    expect(sentIds()).toEqual(["marina", "carlos", "carlos"]);
    expect(transfer.mock.calls.map(([, input]) => input.sectorId)).toEqual([
      "setor-Administrativo",
      "setor-Recepção",
      "setor-Recepção",
    ]);
    expect(texts().filter((text) => text === JOB_TITLE)).toHaveLength(2);
  });

  it("com todos incompatíveis, ninguém é transferido, e a tela explica (PROP 18.23)", async () => {
    await send(
      [MARINA, CARLOS],
      refusal(400, "VALIDATION_ERROR", "sectorId"),
      refusal(400, "VALIDATION_ERROR", "jobTitleId"),
    );

    expect(texts()).toEqual([
      "Nenhum colaborador foi transferido",
      "Os colaboradores escolhidos não podem ir para este destino. Nada mudou.",
      "NÃO TRANSFERIDOS (2)",
      "MS",
      "Marina Souza",
      SECTOR,
      "CL",
      "Carlos Lima",
      JOB_TITLE,
      "Escolher outro destino",
      "Voltar para a propriedade",
    ]);
  });

  it("\"Escolher outro destino\" mantém as pessoas e envia para a nova propriedade", async () => {
    await send([CARLOS], refusal(400, "VALIDATION_ERROR", "sectorId"));
    transfer.mockClear();

    await press("Escolher outro destino");
    expect(flow.step).toBe(TRANSFER_STEP.DESTINATION);
    expect(flow.destination).toBeNull();
    expect(flow.selected.map(({ id }) => id)).toEqual(["carlos"]);

    answer(null);
    await chooseAndConfirm({ id: "outra", name: "Hotel Norte" });
    expect(transfer).toHaveBeenCalledTimes(1);
    expect(transfer.mock.calls[0][1]).toMatchObject({
      propertyId: "outra",
      expectedLink: { propertyId: "origem" },
    });
    expect(texts()).toEqual(
      expect.arrayContaining(["Colaborador transferido", "Agora em Hotel Norte"]),
    );
  });
});
