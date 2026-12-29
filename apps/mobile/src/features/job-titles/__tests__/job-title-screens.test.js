// Telas do catálogo de cargos sobre o mock de cliente (TASK-ORG-013): a busca
// por trecho do nome, o cargo cadastrado no catálogo, o nome repetido e a
// ausência do código interno em qualquer tela.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: { roles: ["admin"] }, params: {} };

jest.mock("expo-router", () => {
  const { useEffect } = require("react");
  return {
    router: {
      push: jest.fn(),
      replace: jest.fn(),
      back: jest.fn(),
      dismissTo: jest.fn(),
      canGoBack: () => false,
    },
    useFocusEffect: (effect) => useEffect(effect, [effect]),
    useLocalSearchParams: () => mockSession.params,
  };
});
jest.mock("react-native-safe-area-context", () => ({
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));
jest.mock("@/components/layout/KeyboardAwareScrollView", () => {
  const { View } = require("react-native");
  return ({ children }) => require("react").createElement(View, null, children);
});
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useDebouncedValue", () => (value) => value);
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));

const React = require("react");
const { StyleSheet } = require("react-native");
const { act, create } = require("react-test-renderer");
const {
  HANDOFF_KINDS,
  resetItemHandoff,
  startItemHandoff,
  takeItemHandoff,
} = require("@/features/links/item-handoff");
const { resetJobTitles } = require("@/services/mocks/job-titles-store");
const {
  getJobTitleRoles,
  resetJobTitleRoles,
} = require("@/services/job-title-roles/job-title-roles-service.mock");
const { listJobTitles } = require("@/services/job-titles/job-titles-service");
const KeyboardAwareScrollView = require("@/components/layout/KeyboardAwareScrollView");
const AppModal = require("@/components/ui/AppModal").default;
const JobTitleResultCard = require("@/features/job-titles/components/JobTitleResultCard").default;
const { shadows } = require("@/theme");

// Resultado do cadastro, num cartão da página (CARG 07.18 e 07.23).
function resultCard() {
  return renderer.root.findByType(JobTitleResultCard).props.result;
}
const Chip = require("@/components/ui/Chip").default;
const OptionSheet = require("@/components/ui/OptionSheet").default;
const Card = require("@/components/ui/Card").default;
const SearchFilterBar = require("@/components/ui/SearchFilterBar").default;
const SectionSelect = require("@/components/ui/SectionSelect").default;
const JobTitleDataFields = require("@/features/job-titles/components/JobTitleDataFields").default;
const JobTitlesScreen = require("../../../app/job-titles/index").default;
const NewJobTitleScreen = require("../../../app/job-titles/new").default;
const JobTitleDetailsScreen = require("../../../app/job-titles/[id]/index").default;
const EditJobTitleScreen = require("../../../app/job-titles/[id]/edit").default;

let renderer;

async function render(Screen, { roles = ["admin"], params = {} } = {}) {
  mockSession.user = { roles };
  mockSession.params = params;
  await act(async () => {
    renderer = create(React.createElement(Screen));
  });
}

function texts() {
  return renderer.root
    .findAll((node) => typeof node.props.children === "string")
    .map((node) => node.props.children);
}

function showsInternalCode() {
  return texts().some((text) => /CAR-\d{4}/.test(text));
}

async function pressButton(label) {
  const button = renderer.root.find(
    (node) => node.props.label === label && typeof node.props.onPress === "function",
  );
  await act(async () => {
    await button.props.onPress();
  });
}

async function search(value) {
  await act(async () => {
    renderer.root.findByType(SearchFilterBar).props.onChangeText(value);
  });
}

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  resetJobTitles();
  resetJobTitleRoles();
  resetItemHandoff();
  jest.restoreAllMocks();
  const { router } = require("expo-router");
  router.back.mockClear();
  router.replace.mockClear();
});

describe("catálogo de cargos", () => {
  it("busca por trecho do nome, sem mostrar o código interno", async () => {
    await render(JobTitlesScreen);
    expect(texts()).toContain("Analista Financeiro");
    expect(showsInternalCode()).toBe(false);

    await search("recep");

    expect(texts()).toEqual(expect.arrayContaining(["Gerente de Recepção", "Recepcionista"]));
    expect(texts()).not.toContain("Analista Financeiro");
  });

  it("mostra nenhum resultado com \"Limpar busca\"", async () => {
    await render(JobTitlesScreen);
    await search("zzz");

    expect(texts()).toContain("Nenhum cargo encontrado");
    expect(texts()).toContain("Limpar busca");
  });

  it("mostra \"Você não tem acesso a esta área\" sem `structures.jobTitles.read`", async () => {
    await render(JobTitlesScreen, { roles: ["manager"] });

    expect(texts()).toContain("Você não tem acesso a esta área");
    expect(texts()).toContain("Fale com um administrador para liberar a visualização de cargos.");
  });
});

// SPEC-007, FR-002 e FR-022; contracts/regras-do-aplicativo.md, seção 2.
describe("card do cargo", () => {
  const JobTitleCard = require("@/features/job-titles/components/JobTitleCard").default;
  const { Text } = require("react-native");

  it("nome longo com emoji em até duas linhas, com badge, sem descrição, `CAR-` nem setor (CARG 01)", async () => {
    const name = `${"Coordenador de experiência do hóspede 🌟 ".repeat(3)}`.slice(0, 120);
    await act(async () => {
      renderer = create(
        React.createElement(JobTitleCard, {
          jobTitle: {
            id: "job-title-x",
            code: "CAR-0099",
            name,
            description: "Acolhe os hóspedes.",
            status: "active",
          },
          onPress: () => {},
        }),
      );
    });

    const nameText = renderer.root.findAllByType(Text).find((node) => node.props.children === name);
    expect(nameText.props.numberOfLines).toBe(2);
    expect(texts()).toContain("Ativo");
    expect(texts()).not.toContain("Acolhe os hóspedes.");
    expect(texts()).not.toContain("Ver detalhes");
    expect(showsInternalCode()).toBe(false);
    expect(texts().some((text) => /setor|colaborador/i.test(text))).toBe(false);
  });
});

describe("cadastro de cargo", () => {
  async function fill(name, roleCodes = ["recepcao"]) {
    const fields = renderer.root.findByType(JobTitleDataFields);
    await act(async () => {
      fields.props.onChange("name", name);
      fields.props.onChange("roles", roleCodes);
    });
  }

  async function fillAndSubmit(name, roleCodes) {
    await fill(name, roleCodes);
    await pressButton("Continuar: Revisão");
    await pressButton("Cadastrar cargo");
  }

  // Folha "Perfis do cargo" (CARG 07.15; D16).
  function rolesSheet() {
    return renderer.root.findByType(OptionSheet);
  }

  async function openRoles() {
    const trigger = renderer.root.find(
      (node) =>
        node.props.accessibilityLabel === "Perfis do cargo" &&
        node.props.accessibilityRole === "button" &&
        typeof node.props.onPress === "function",
    );
    await act(async () => trigger.props.onPress());
  }

  function sheetOption(name) {
    return rolesSheet().find(
      (node) =>
        node.props.accessibilityRole === "checkbox" &&
        node.props.accessibilityLabel === name &&
        typeof node.props.onPress === "function",
    );
  }

  function confirmButton() {
    return rolesSheet().find(
      (node) => /^Confirmar \(\d+\)$/.test(node.props.label ?? "") && typeof node.props.onPress === "function",
    );
  }

  async function chooseRoles(...names) {
    await openRoles();
    for (const name of names) {
      await act(async () => sheetOption(name).props.onPress());
    }
    await act(async () => confirmButton().props.onPress());
  }

  function chipLabels() {
    return renderer.root
      .findByType(JobTitleDataFields)
      .findAllByType(Chip)
      .map((chip) => chip.props.label);
  }

  it("\"Perfis do cargo\" abre a folha sem o Administrador, com Confirmar (N), e não tem setor (CARG 07.15)", async () => {
    await render(NewJobTitleScreen);
    await openRoles();

    const sheet = rolesSheet().props;
    expect(sheet.visible).toBe(true);
    expect(sheet.title).toBe("Perfis do cargo");
    expect(sheet.appearance).toBe("checklist");
    expect(sheet.subtitle).toBe("Escolha um ou mais");
    expect(sheet.note).toBe("O perfil Administrador não pode ser dado a um cargo.");
    const options = sheet.options.map((option) => option.label);
    expect(options).toEqual(expect.arrayContaining(["Recepção", "Governança"]));
    expect(options).not.toContain("Administrador");
    expect(confirmButton().props.label).toBe("Confirmar (0)");
    await act(async () => sheetOption("Recepção").props.onPress());
    await act(async () => sheetOption("Governança").props.onPress());
    expect(confirmButton().props.label).toBe("Confirmar (2)");
    // Sem campo de setor: só o subtítulo do CARG 07.14 fala em setor.
    expect(
      texts().some(
        (text) => /setor/i.test(text) && !text.startsWith("O cargo não fica preso a um setor"),
      ),
    ).toBe(false);
  });

  it("os perfis confirmados aparecem em chips; fechar sem confirmar não muda nada (CARG 07.16)", async () => {
    await render(NewJobTitleScreen);
    await chooseRoles("Recepção", "Governança");

    expect(rolesSheet().props.visible).toBe(false);
    expect(chipLabels()).toEqual(expect.arrayContaining(["Recepção", "Governança"]));
    expect(chipLabels()).toHaveLength(2);

    await openRoles();
    await act(async () => sheetOption("Recepção").props.onPress());
    await act(async () => rolesSheet().props.onClose());
    expect(chipLabels()).toHaveLength(2);
  });

  it("nome vazio e nenhum perfil mostram o aviso e as mensagens do frame (cenários 1 e 2; CARG 07.19)", async () => {
    await render(NewJobTitleScreen);
    await pressButton("Continuar: Revisão");

    expect(texts()).toContain("Preencha os campos destacados para continuar.");
    expect(texts()).toContain("Informe o nome do cargo.");
    expect(texts()).toContain("Escolha pelo menos um perfil.");
    expect(texts()).not.toContain("Etapa 2 de 2");
  });

  it("só sem perfil, o aviso no singular", async () => {
    await render(NewJobTitleScreen);
    await fill("Sommelier", []);
    await pressButton("Continuar: Revisão");

    expect(texts()).toContain("Preencha o campo destacado para continuar.");
    expect(texts()).toContain("Escolha pelo menos um perfil.");
  });

  it("cadastra com dois perfis, e o cargo aparece no catálogo com eles", async () => {
    await render(NewJobTitleScreen);
    await fill("Sommelier", []);
    await chooseRoles("Recepção", "Governança");
    await pressButton("Continuar: Revisão");
    // CARG 07.17: o subtítulo da página continua; um card, com o nome e os
    // perfis em chips e as linhas de situação e descrição.
    expect(texts()).toEqual(
      expect.arrayContaining([
        "O cargo não fica preso a um setor. Cada setor escolhe seus cargos em Vínculos.",
        "Revise antes de cadastrar",
        "Confira os dados. Você ainda pode voltar e corrigir.",
        "Sommelier",
        "Recepção",
        "Governança",
        "Situação",
        "Ativo",
        "Descrição",
        "Não informada",
      ]),
    );
    await pressButton("Cadastrar cargo");

    // CARG 07.18: cartão na página, com o texto da seção 3.3 e o resumo dos
    // perfis e da situação; sem pop-up.
    const result = resultCard();
    expect(result.title).toBe("Cargo cadastrado");
    expect(result.description).toBe("Sommelier foi criado e já aparece na lista de cargos.");
    expect(result.summary).toEqual([
      { label: "Perfis", value: expect.stringMatching(/Recepção|Governança/) },
      { label: "Situação", value: "Ativo" },
    ]);
    expect(result.summary[0].value.split(", ").sort()).toEqual(["Governança", "Recepção"]);
    expect(renderer.root.findByType(AppModal).props.visible).toBe(false);
    act(() => renderer.unmount());

    const { items } = await listJobTitles({ search: "somm" }, { roles: ["admin"] });
    const { roles } = await getJobTitleRoles(items[0].id, { roles: ["admin"] });
    expect(roles.map((role) => role.code).sort()).toEqual(["governanca", "recepcao"]);

    await render(JobTitlesScreen);
    await search("somm");
    expect(texts()).toContain("Sommelier");
    expect(showsInternalCode()).toBe(false);
  });

  it("mostra \"Cargo criado sem perfis\" quando os perfis não são gravados (cenário 5; CARG 07.23)", async () => {
    await render(NewJobTitleScreen);
    await fillAndSubmit("Falha nos perfis");

    // Texto do frame, no lugar do da seção 6.3 das Mensagens de Vínculos
    // (resposta da UX/UI de 2026-12-10).
    expect(texts()).toContain("Cargo criado sem perfis");
    expect(texts()).toContain(
      '"Falha nos perfis" foi cadastrado, mas os perfis não foram salvos. Sem perfil, o cargo não pode ser usado em convites.',
    );

    // O cargo ficou criado, sem perfil.
    const { items } = await listJobTitles({ search: "falha nos" }, { roles: ["admin"] });
    expect(items).toHaveLength(1);
    await expect(getJobTitleRoles(items[0].id, { roles: ["admin"] })).resolves.toMatchObject({
      roles: [],
    });

    // "Concluir em Vínculos → Cargos" abre os perfis do cargo em Vínculos → Cargos,
    // e "Ver cargo", o detalhe.
    const { router } = require("expo-router");
    const result = resultCard();
    expect([result.primaryAction.label, result.secondaryAction.label]).toEqual([
      "Concluir em Vínculos → Cargos",
      "Ver cargo",
    ]);
    await pressButton("Concluir em Vínculos → Cargos");
    expect(router.replace).toHaveBeenCalledWith(`/links/job-titles/${items[0].id}`);
    await act(async () => result.secondaryAction.onPress());
    expect(router.replace).toHaveBeenCalledWith(`/job-titles/${items[0].id}`);
  });

  it("aponta o nome repetido no campo", async () => {
    await render(NewJobTitleScreen);
    await fillAndSubmit("recepcionista");

    expect(texts()).toContain("Já existe um cargo com este nome no SURA.");
  });

  it("mostra \"Sem permissão para esta ação\" ao perfil sem a permissão", async () => {
    await render(NewJobTitleScreen, { roles: ["manager"] });

    expect(texts()).toContain("Sem permissão para esta ação");
  });

  // SPEC-007, história 2 (CARG 02.1 a 02.8; D8 e D9).
  describe("SPEC-007", () => {
    const ReviewStepForm = require("@/components/ui/ReviewStepForm").default;
    const jobTitlesService = require("@/services/job-titles/job-titles-service");
    const jobTitleRolesService = require("@/services/job-title-roles/job-title-roles-service");
    const { ApiRequestError } = require("@/services/http/errors");

    afterEach(() => jest.restoreAllMocks());

    function nameValue() {
      return renderer.root.findByType(JobTitleDataFields).props.values.name;
    }

    it("\"Etapa X de 2\" e \"cerca de 1 min\" nas duas etapas, com barras e a barra fixa (FR-007; CARG 07.14)", async () => {
      await render(NewJobTitleScreen);

      const form = renderer.root.findByType(ReviewStepForm).props;
      expect(form.fixedActionBar).toBe(true);
      expect(form.stepperVariant).toBe("bars");
      expect(texts()).toEqual(expect.arrayContaining(["Etapa 1 de 2", "cerca de 1 min"]));
      await fill("Sommelier");
      await pressButton("Continuar: Revisão");
      expect(texts()).toEqual(expect.arrayContaining(["Etapa 2 de 2", "cerca de 1 min"]));
    });

    it.each(["", "   "])("nome %j bloqueia o avanço com o campo indicado (cenário 1)", async (name) => {
      await render(NewJobTitleScreen);
      await fill(name);
      await pressButton("Continuar: Revisão");

      expect(texts()).toContain("Informe o nome do cargo.");
      expect(texts()).toContain("Etapa 1 de 2");
    });

    it("conclusão com Ver cargo, Voltar à lista e Cadastrar outro cargo, que reabre vazio (cenário 3)", async () => {
      await render(NewJobTitleScreen);
      await fillAndSubmit("Sommelier");

      const result = resultCard();
      expect(result.title).toBe("Cargo cadastrado");
      expect([
        result.primaryAction.label,
        result.secondaryAction.label,
        result.tertiaryAction.label,
      ]).toEqual(["Ver cargo", "Voltar à lista", "Cadastrar outro cargo"]);
      // A borda do CARG 07.18 (AJUSTE-034).
      expect(StyleSheet.flatten(actionButton("Voltar à lista").props.style).borderWidth).toBe(1.5);
      expect(texts().some((text) => /setor|CAR-\d{4}/i.test(text))).toBe(false);

      await act(async () => result.tertiaryAction.onPress());
      expect(renderer.root.findAllByType(JobTitleResultCard)).toHaveLength(0);
      expect(nameValue()).toBe("");
      expect(texts()).toContain("Etapa 1 de 2");
    });

    it("nome repetido não chama `replaceJobTitleRoles` (cenário 4)", async () => {
      const replace = jest.spyOn(jobTitleRolesService, "replaceJobTitleRoles");
      await render(NewJobTitleScreen);
      await fillAndSubmit("recepcionista");

      expect(texts()).toContain("Já existe um cargo com este nome no SURA.");
      expect(replace).not.toHaveBeenCalled();
    });

    function actionButton(label) {
      return renderer.root.find(
        (node) => node.props.label === label && typeof node.props.onPress === "function",
      );
    }

    it("falha de rede em `replaceJobTitleRoles` mostra \"Cargo criado sem perfis\" (cenário 5)", async () => {
      jest
        .spyOn(jobTitleRolesService, "replaceJobTitleRoles")
        .mockRejectedValueOnce(new ApiRequestError("Sem rede.", { status: 0, code: "NETWORK_ERROR" }));
      await render(NewJobTitleScreen);
      await fillAndSubmit("Sommelier");

      expect(texts()).toContain("Cargo criado sem perfis");
      expect(texts()).toContain("Concluir em Vínculos → Cargos");
    });

    it("no envio, \"Enviando…\" e Voltar desabilitado, sem segundo envio (cenário 3; CARG 07.20)", async () => {
      let finish;
      const create = jest
        .spyOn(jobTitlesService, "createJobTitle")
        .mockImplementationOnce(() => new Promise((resolve, reject) => { finish = reject; }));
      await render(NewJobTitleScreen);
      await fill("Sommelier");
      await pressButton("Continuar: Revisão");

      act(() => {
        actionButton("Cadastrar cargo").props.onPress();
      });
      await act(async () => {});

      expect(actionButton("Cadastrar cargo").props.loading).toBe(true);
      expect(actionButton("Cadastrar cargo").props.loadingLabel).toBe("Enviando…");
      expect(actionButton("Voltar").props.disabled).toBe(true);
      // O cabeçalho também não volta durante o envio.
      const PageHeading = require("@/components/ui/PageHeading").default;
      const heading = renderer.root.findByType(ReviewStepForm).findByType(PageHeading);
      expect(typeof heading.props.onBack).toBe("function");
      await act(async () => heading.props.onBack());
      expect(texts()).toContain("Etapa 2 de 2");
      act(() => {
        actionButton("Cadastrar cargo").props.onPress();
      });
      expect(create).toHaveBeenCalledTimes(1);

      await act(async () => finish(new ApiRequestError("Erro.", { status: 500, code: "INTERNAL_SERVER_ERROR" })));
    });

    it("falha genérica em `createJobTitle` mostra o aviso na revisão, com Cadastrar cargo disponível (CARG 07.22)", async () => {
      jest
        .spyOn(jobTitlesService, "createJobTitle")
        .mockRejectedValueOnce(new ApiRequestError("Erro.", { status: 500, code: "INTERNAL_SERVER_ERROR" }));
      await render(NewJobTitleScreen);
      await fillAndSubmit("Sommelier");

      expect(texts()).toContain("Não foi possível salvar. Tente novamente.");
      expect(texts()).toContain("Etapa 2 de 2");
      expect(renderer.root.findAllByType(AppModal).every((modal) => !modal.props.visible)).toBe(true);
      expect(actionButton("Cadastrar cargo").props.disabled).toBeFalsy();
      await pressButton("Cadastrar cargo");
      expect(resultCard().title).toBe("Cargo cadastrado");
    });

    it.each(["NETWORK_ERROR", "REQUEST_TIMEOUT"])(
      "%s em `createJobTitle` mostra a faixa sem botão, mantém o preenchido e desabilita Cadastrar cargo até a conexão voltar (CARG 07.26; DEC-096 q3)",
      async (code) => {
        const networkService = require("@/services/network/network-service");
        const { RECONNECT_CHECK_INTERVAL_MS } = require("@/features/job-titles/use-reconnect-watch");
        const online = jest.spyOn(networkService, "isOnline").mockResolvedValue(false);
        const intervals = jest.spyOn(global, "setInterval");
        const create = jest
          .spyOn(jobTitlesService, "createJobTitle")
          .mockRejectedValueOnce(new ApiRequestError("Sem rede.", { status: 0, code }));
        await render(NewJobTitleScreen);
        await fillAndSubmit("Sommelier");

        expect(texts()).toContain("Sem internet. Você pode cadastrar quando a internet voltar.");
        expect(renderer.root.findAll((node) => node.props.label === "Tentar novamente")).toHaveLength(0);
        expect(actionButton("Cadastrar cargo").props.disabled).toBe(true);

        // A tela confere a conexão sozinha enquanto a faixa aparece.
        const check = intervals.mock.calls.find(([, delay]) => delay === RECONNECT_CHECK_INTERVAL_MS)[0];
        await act(async () => {
          await check();
        });
        expect(online).toHaveBeenCalledTimes(1);
        expect(texts()).toContain("Sem internet. Você pode cadastrar quando a internet voltar.");

        // Com conexão: a faixa sai e o botão volta, sem reenviar sozinho.
        online.mockResolvedValue(true);
        await act(async () => {
          await check();
        });
        expect(texts()).not.toContain("Sem internet. Você pode cadastrar quando a internet voltar.");
        expect(actionButton("Cadastrar cargo").props.disabled).toBeFalsy();
        expect(create).toHaveBeenCalledTimes(1);

        await pressButton("Voltar");
        expect(nameValue()).toBe("Sommelier");
      },
    );

    it("falha de rede ao carregar as permissões e os perfis mostra o erro de carregamento (seção 4.1; DEC-096 q3)", async () => {
      jest
        .spyOn(jobTitleRolesService, "listRoles")
        .mockRejectedValueOnce(new ApiRequestError("Sem rede.", { status: 0, code: "NETWORK_ERROR" }));
      await render(NewJobTitleScreen);
      await act(async () => {});

      expect(texts()).toContain("Não foi possível carregar o cadastro");
      expect(texts()).toContain("Verifique sua conexão e tente novamente.");
      await pressButton("Tentar novamente");
      await act(async () => {});
      expect(renderer.root.findAllByType(JobTitleDataFields)).toHaveLength(1);
    });

    it("`FORBIDDEN` do servidor mostra o pop-up da seção 3.1 com Entendi (cenário 7; CARG 07.25)", async () => {
      jest
        .spyOn(jobTitlesService, "createJobTitle")
        .mockRejectedValueOnce(new ApiRequestError("Proibido.", { status: 403, code: "FORBIDDEN" }));
      await render(NewJobTitleScreen);
      await fillAndSubmit("Sommelier");

      const modal = renderer.root.findByType(AppModal).props;
      expect(modal.title).toBe("Sem permissão para esta ação");
      // CARG 07.25: cadeado com fechadura num disco cinza.
      expect(modal.iconName).toBe("lock");
      expect(modal.iconBackground).toBeDefined();
      expect(modal.description).toBe(
        "Seu perfil não permite cadastrar cargos. Fale com o administrador do SURA.",
      );
      expect(modal.primaryAction.label).toBe("Entendi");
    });

    it("Cancelar com o nome preenchido sai sem pop-up e sem rascunho (DEC-099 q2)", async () => {
      await render(NewJobTitleScreen);
      await fill("Sommelier");
      const { router } = require("expo-router");
      router.replace.mockClear();
      await pressButton("Cancelar");

      expect(renderer.root.findAllByType(AppModal).every((modal) => !modal.props.visible)).toBe(
        true,
      );
      expect(router.replace).toHaveBeenCalledWith("/job-titles");
    });
  });
  describe("aberto pela seleção de Vínculos (`origin=links`; SPEC-008, D6 revista pela DEC-045)", () => {
    const { router } = require("expo-router");

    beforeEach(() => {
      jest.spyOn(router, "canGoBack").mockReturnValue(true);
      startItemHandoff(HANDOFF_KINDS.CREATED_JOB_TITLE);
    });

    it("oferece o cargo e volta, sem a confirmação de cadastro concluído", async () => {
      await render(NewJobTitleScreen, { params: { origin: "links" } });
      await fillAndSubmit("Sommelier");

      expect(texts()).not.toContain("Cargo cadastrado");
      expect(router.back).toHaveBeenCalledTimes(1);
      expect(takeItemHandoff(HANDOFF_KINDS.CREATED_JOB_TITLE)).toEqual({
        id: expect.any(String),
        name: "Sommelier",
      });
    });

    // A SPEC-007 trocou o pop-up "Perfis não gravados" pelo cartão "Cargo criado
    // sem perfis" (CARG 07.23). O cargo já existe e já está oferecido à seleção:
    // o voltar do aparelho leva a ela com o cargo marcado, e "Concluir em
    // Vínculos → Cargos" abre os perfis do cargo.
    it("com os perfis não gravados, mostra o cartão e já oferece o cargo à seleção", async () => {
      await render(NewJobTitleScreen, { params: { origin: "links" } });
      await fillAndSubmit("Falha nos perfis");

      expect(texts()).toContain("Cargo criado sem perfis");
      expect(router.back).not.toHaveBeenCalled();
      expect(takeItemHandoff(HANDOFF_KINDS.CREATED_JOB_TITLE)).toMatchObject({
        name: "Falha nos perfis",
      });
    });

    it("sem `origin`, mantém a confirmação e não oferece o cargo à lista completa", async () => {
      await render(NewJobTitleScreen);
      await fillAndSubmit("Sommelier");

      expect(texts()).toContain("Cargo cadastrado");
      expect(router.back).not.toHaveBeenCalled();
      expect(takeItemHandoff(HANDOFF_KINDS.CREATED_JOB_TITLE)).toBeNull();
    });
  });
});

describe("detalhe e edição de cargo", () => {
  it("a edição não oferece setor, perfis nem cargo superior", async () => {
    await render(EditJobTitleScreen, { params: { id: "job-title-receptionist" } });
    const shown = texts();

    expect(shown).toContain("Editar cargo");
    expect(shown.some((text) => /setor|perfis|superior/i.test(text))).toBe(false);
    expect(renderer.root.findAll((node) => node.props.accessibilityRole === "checkbox")).toHaveLength(0);
  });

  it("o detalhe mostra nome e descrição, sem o código interno", async () => {
    await render(JobTitleDetailsScreen, { params: { id: "job-title-receptionist" } });

    expect(texts()).toEqual(
      expect.arrayContaining(["Recepcionista", "Atende hóspedes na recepção."]),
    );
    expect(showsInternalCode()).toBe(false);
  });

  it("a edição mostra \"Sem permissão para esta ação\" ao perfil sem a permissão", async () => {
    await render(EditJobTitleScreen, {
      roles: ["manager"],
      params: { id: "job-title-receptionist" },
    });

    // O perfil não lê o catálogo: a leitura do cargo já é recusada.
    expect(texts()).toContain("Sem permissão para esta ação");
  });
});

// TASK-ORG-044; frames CARG 04, 04.1, 04.3 e 07.2 da página REVIEW TELAS.
describe("edição de cargo revisada", () => {
  it("o resumo mostra o nome e a situação, sem setor nem código interno", async () => {
    await render(EditJobTitleScreen, { params: { id: "job-title-receptionist" } });
    const summary = renderer.root.findByType(Card);
    const summaryTexts = summary
      .findAll((node) => typeof node.type === "string" && typeof node.props.children === "string")
      .map((node) => node.props.children);

    expect(summaryTexts).toEqual(["Recepcionista", "Ativo"]);
    expect(showsInternalCode()).toBe(false);
  });

  it("\"Seção da edição\" começa em Dados gerais, a única seção", async () => {
    await render(EditJobTitleScreen, { params: { id: "job-title-receptionist" } });
    const sectionSelect = renderer.root.findByType(SectionSelect);

    expect(sectionSelect.props.label).toBe("Seção da edição");
    expect(sectionSelect.props.options.map((option) => option.label)).toEqual(["Dados gerais"]);
    expect(texts()).toContain("Dados gerais");
  });

  it("traz os textos do cabeçalho e da seção do CARG 04", async () => {
    await render(EditJobTitleScreen, { params: { id: "job-title-receptionist" } });

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Editar cargo",
        "Atualize as informações e mantenha o cadastro completo.",
        "Dados do cargo",
        "Atualize as informações do cargo.",
      ]),
    );
  });

  it("a barra com Cancelar e Salvar alterações fica fora da rolagem", async () => {
    await render(EditJobTitleScreen, { params: { id: "job-title-receptionist" } });
    const actionBar = renderer.root.findByProps({ testID: "job-title-edit-action-bar" });
    const scroll = renderer.root.findByType(KeyboardAwareScrollView);
    const labels = (node) =>
      node.findAll((child) => typeof child.props.label === "string").map((child) => child.props.label);

    expect(labels(actionBar)).toEqual(
      expect.arrayContaining(["Cancelar", "Salvar alterações"]),
    );
    expect(labels(scroll)).not.toContain("Salvar alterações");
    expect(StyleSheet.flatten(actionBar.props.style)).toMatchObject(shadows.actionBar);
    expect(texts()).toContain("As alterações serão registradas no histórico do cargo.");
  });

  it("salvar mostra \"Alterações salvas\" acima do resumo, com o nome novo", async () => {
    await render(EditJobTitleScreen, { params: { id: "job-title-receptionist" } });
    await act(async () => {
      renderer.root.findByType(JobTitleDataFields).props.onChange("name", "Recepcionista bilíngue");
    });
    await pressButton("Salvar alterações");
    const shown = texts();

    expect(shown).toEqual(
      expect.arrayContaining(["Alterações salvas", "O histórico do cargo foi atualizado."]),
    );
    expect(shown.indexOf("Alterações salvas")).toBeLessThan(
      shown.indexOf("Recepcionista bilíngue"),
    );
    expect(
      renderer.root
        .findByType(Card)
        .findAll((node) => typeof node.type === "string" && node.props.children === "Recepcionista bilíngue"),
    ).toHaveLength(1);
  });

  it("Cancelar sem alterações sai sem perguntar", async () => {
    const { router } = require("expo-router");
    router.replace.mockClear();
    await render(EditJobTitleScreen, { params: { id: "job-title-receptionist" } });
    await pressButton("Cancelar");

    expect(renderer.root.findByType(AppModal).props.visible).toBe(false);
    expect(router.replace).toHaveBeenCalledWith("/job-titles/job-title-receptionist");
  });

  it("Cancelar com alterações pede o \"Descartar alterações?\" do CARG 04.3", async () => {
    const { router } = require("expo-router");
    router.replace.mockClear();
    await render(EditJobTitleScreen, { params: { id: "job-title-receptionist" } });
    await act(async () => {
      renderer.root.findByType(JobTitleDataFields).props.onChange("name", "Recepcionista bilíngue");
    });
    await pressButton("Cancelar");
    const modal = renderer.root.findByType(AppModal);

    expect(modal.props.visible).toBe(true);
    expect(modal.props.title).toBe("Descartar alterações?");
    expect(modal.props.description).toBe(
      "Você fez alterações que ainda não foram salvas. Se sair agora, elas serão perdidas.",
    );
    expect(modal.props.primaryAction.label).toBe("Sim, descartar");
    expect(modal.props.secondaryAction.label).toBe("Continuar editando");
    expect(router.replace).not.toHaveBeenCalled();

    await act(async () => {
      modal.props.primaryAction.onPress();
    });
    expect(router.replace).toHaveBeenCalledWith("/job-titles/job-title-receptionist");
  });

  it("a recusa do servidor ao salvar mostra o \"Sem permissão para esta ação\" do CARG 07.2", async () => {
    const jobTitlesService = require("@/services/job-titles/job-titles-service");
    const update = jest
      .spyOn(jobTitlesService, "updateJobTitle")
      .mockRejectedValue(Object.assign(new Error("Proibido"), { code: "FORBIDDEN" }));

    try {
      await render(EditJobTitleScreen, { params: { id: "job-title-receptionist" } });
      await act(async () => {
        renderer.root.findByType(JobTitleDataFields).props.onChange("name", "Recepcionista bilíngue");
      });
      await pressButton("Salvar alterações");
      const modal = renderer.root.findByType(AppModal);

      expect(modal.props.visible).toBe(true);
      expect(modal.props.title).toBe("Sem permissão para esta ação");
      expect(modal.props.description).toBe(
        "Seu perfil não permite editar cargos. Fale com o administrador do SURA.",
      );
      expect(modal.props.primaryAction.label).toBe("Entendi");
    } finally {
      update.mockRestore();
    }
  });
});

// TASK-ORG-024; seção 7.6 da especificação de UX/UI.
describe("reativação de cargo", () => {
  const INACTIVE_JOB_TITLE = "job-title-night-auditor";

  function dialog() {
    const AppModal = require("@/components/ui/AppModal").default;
    return renderer.root.findByType(AppModal);
  }

  async function pressDialogButton(label) {
    const button = dialog().find(
      (node) => node.props.label === label && typeof node.props.onPress === "function",
    );
    await act(async () => {
      await button.props.onPress();
    });
  }

  it("oferece \"Reativar cargo\" só no cargo inativo", async () => {
    await render(JobTitleDetailsScreen, { params: { id: "job-title-receptionist" } });
    expect(texts()).toContain("Inativar cargo");
    expect(texts()).not.toContain("Reativar cargo");
    act(() => renderer.unmount());

    await render(JobTitleDetailsScreen, { params: { id: INACTIVE_JOB_TITLE } });
    expect(texts()).toContain("Reativar cargo");
    expect(texts()).not.toContain("Inativar cargo");
  });

  it("pede confirmação e reativa o cargo", async () => {
    await render(JobTitleDetailsScreen, { params: { id: INACTIVE_JOB_TITLE } });
    await pressButton("Reativar");

    expect(dialog().props.title).toBe("Reativar cargo?");

    await pressDialogButton("Reativar");

    expect(texts()).toContain("Cargo reativado.");
    expect(texts()).toContain("Inativar cargo");
  });

  it("mostra \"Cargo já ativo\" quando outra pessoa reativou antes", async () => {
    const { activateJobTitle } = require("@/services/job-titles/job-titles-service");
    await render(JobTitleDetailsScreen, { params: { id: INACTIVE_JOB_TITLE } });
    await activateJobTitle(INACTIVE_JOB_TITLE, { roles: ["admin"] });

    await pressButton("Reativar");
    await pressDialogButton("Reativar");

    expect(dialog().props.title).toBe("Cargo já ativo");
    expect(texts()).toContain("Inativar cargo");
  });

  it("mostra \"Sem permissão para esta ação\" quando o servidor recusa", async () => {
    const jobTitlesService = require("@/services/job-titles/job-titles-service");
    const activate = jest.spyOn(jobTitlesService, "activateJobTitle").mockRejectedValue(
      Object.assign(new Error("Proibido"), { status: 403, code: "FORBIDDEN" }),
    );
    await render(JobTitleDetailsScreen, { params: { id: INACTIVE_JOB_TITLE } });

    await pressButton("Reativar");
    await pressDialogButton("Reativar");

    expect(dialog().props.title).toBe("Sem permissão para esta ação");
    activate.mockRestore();
  });

  it("a lista mostra o cargo ativo depois da reativação", async () => {
    await render(JobTitleDetailsScreen, { params: { id: INACTIVE_JOB_TITLE } });
    await pressButton("Reativar");
    await pressDialogButton("Reativar");
    act(() => renderer.unmount());

    await render(JobTitlesScreen);

    expect(texts()).toContain("Auditor Noturno");
  });
});

// SPEC-007, história 4 (CARG 03.1 e 03.2; D8 e D12;
// contracts/regras-do-aplicativo.md, seção 5).
describe("inativação de cargo (SPEC-007)", () => {
  const AppModal = require("@/components/ui/AppModal").default;
  const { router } = require("expo-router");
  const jobTitlesService = require("@/services/job-titles/job-titles-service");
  const { ApiRequestError } = require("@/services/http/errors");
  const mock = require("@/services/job-titles/job-titles-service.mock");
  const {
    setMockJobTitleUsersServiceAvailable,
  } = require("@/services/mocks/fixtures/job-titles-fixtures");

  afterEach(() => {
    jest.restoreAllMocks();
    setMockJobTitleUsersServiceAvailable(true);
  });

  function modal() {
    return renderer.root.findByType(AppModal).props;
  }

  async function openConfirmation(id) {
    await render(JobTitleDetailsScreen, { params: { id } });
    await act(async () => {});
    await pressButton("Inativar");
  }

  async function confirm() {
    await act(async () => {
      await modal().primaryAction.onPress();
    });
    await act(async () => {});
  }

  it("consulta antes, confirma com os convites e os cargos abaixo, inativa e mostra o aviso com os convites cancelados (cenários 1, 4.1 e 4.7; CARG 10.01 e 10.04)", async () => {
    jest.spyOn(jobTitlesService, "getJobTitleInactivationImpact").mockResolvedValue({
      blocked: false,
      code: null,
      details: { effects: { pendingInvitationsCount: 2, subordinatesCount: 3 } },
    });
    await openConfirmation("job-title-reception-manager");

    expect(modal().title).toBe("Inativar cargo?");
    expect(modal().description).toBe(
      "Este cargo sai das listas e não pode ser dado a novos colaboradores. O histórico fica guardado.",
    );
    expect(modal().primaryAction.label).toBe("Sim, inativar cargo");
    expect(modal().primaryAction.closeOnPress).toBe(false);
    expect(modal().secondaryAction.label).toBe("Manter ativo");
    expect(texts()).toEqual(
      expect.arrayContaining([
        "2 convites pendentes serão cancelados.",
        "Histórico mantido · dá para reativar depois.",
      ]),
    );
    expect(texts().some((text) => /^Os 3 cargos logo abaixo passam a responder ao /.test(text))).toBe(true);
    expect(texts().join(" ")).not.toMatch(/avisad/i);
  });

  it("sem convites nem cargos abaixo, a confirmação só traz o histórico; o aviso de sucesso é o curto (cenário 4.1; CARG 10.02)", async () => {
    jest.spyOn(jobTitlesService, "getJobTitleInactivationImpact").mockResolvedValue({
      blocked: false,
      code: null,
      details: { effects: { pendingInvitationsCount: 0, subordinatesCount: 0 } },
    });
    await openConfirmation("job-title-concierge");

    expect(texts().some((text) => /convite|cargos? logo abaixo/i.test(text))).toBe(false);
    expect(texts()).toContain("Histórico mantido · dá para reativar depois.");

    await confirm();

    // CARG 07.38: aviso, selo inativo, só "Reativar cargo" e sem Editar cargo.
    expect(texts().some((text) => text.startsWith("Cargo inativado."))).toBe(true);
    expect(texts()).toContain("Inativo");
    expect(texts()).toContain("Reativar cargo");
    expect(texts()).not.toContain("Editar cargo");
  });

  function modalButton(label) {
    return renderer.root
      .findByType(AppModal)
      .findAll((node) => node.props.label === label && typeof node.props.onPress === "function")[0];
  }

  it("enquanto a resposta não chega: \"Inativando…\" e Manter ativo desabilitados, sem segundo envio (cenário 1; CARG 07.37)", async () => {
    let finish;
    const inactivate = jest
      .spyOn(jobTitlesService, "inactivateJobTitle")
      .mockImplementation(() => new Promise((resolve) => { finish = resolve; }));
    await openConfirmation("job-title-concierge");

    await act(async () => {
      modalButton("Sim, inativar cargo").props.onPress();
    });

    expect(modalButton("Sim, inativar cargo").props.loading).toBe(true);
    expect(modalButton("Sim, inativar cargo").props.loadingLabel).toBe("Inativando…");
    expect(modalButton("Manter ativo").props.disabled).toBe(true);
    expect(texts()).toContain("Inativar cargo?");
    await act(async () => {
      modalButton("Sim, inativar cargo").props.onPress();
    });
    expect(inactivate).toHaveBeenCalledTimes(1);

    const actual = await jobTitlesService.getJobTitle("job-title-concierge", { roles: ["admin"] });
    await act(async () => finish({ ...actual, status: "inactive" }));
    await act(async () => {});
    expect(texts().some((text) => text.startsWith("Cargo inativado."))).toBe(true);
  });

  it("Manter ativo não chama o serviço (cenário 5)", async () => {
    const inactivate = jest.spyOn(jobTitlesService, "inactivateJobTitle");
    await openConfirmation("job-title-concierge");

    await act(async () => modal().secondaryAction.onPress?.());
    await act(async () => modal().onRequestClose());

    expect(inactivate).not.toHaveBeenCalled();
    expect(texts()).toContain("Ativo");
  });

  it("bloqueado, a consulta abre o CARG 10.03 sem a confirmação, com \"O que impede\" e \"Não impedem\"; Ver colaboradores abre a lista (cenários 2 e 4.3)", async () => {
    await openConfirmation("job-title-room-attendant");

    expect(modal().title).toBe("Não é possível inativar");
    expect(modal().description).toBe(
      "12 colaboradores ativos têm este cargo. Passe essas pessoas para outro cargo antes de inativar.",
    );
    expect(texts()).toEqual(
      expect.arrayContaining([
        "O que impede",
        "12 pessoas ativas",
        "Não impedem",
        "1 convite pendente",
      ]),
    );
    expect(modal().primaryAction.label).toBe("Ver colaboradores");
    expect(modal().secondaryAction.label).toBe("Entendi");

    await act(async () => modal().primaryAction.onPress());
    expect(router.push).toHaveBeenCalledWith("/users?jobTitleId=job-title-room-attendant");
  });

  it("ocupante que chega entre a consulta e a confirmação: a ação devolve o bloqueio (cenário 2)", async () => {
    jest.spyOn(jobTitlesService, "inactivateJobTitle").mockRejectedValueOnce(
      new ApiRequestError("Ocupado.", {
        status: 409,
        code: "JOB_TITLE_HAS_LINKED_USERS",
        details: { linkedUsersCount: 1, effects: { pendingInvitationsCount: 0, subordinatesCount: 2 } },
      }),
    );
    await openConfirmation("job-title-reception-manager");
    await confirm();

    expect(modal().title).toBe("Não é possível inativar");
    expect(modal().description).toBe(
      "1 colaborador ativo tem este cargo. Passe essa pessoa para outro cargo antes de inativar.",
    );
    expect(texts()).toContain("2 cargos abaixo passariam a responder ao cargo de cima");
  });

  it("`FORBIDDEN` mostra o texto da seção 3.1 com Entendi (cenário 6; CARG 07.35)", async () => {
    jest
      .spyOn(jobTitlesService, "inactivateJobTitle")
      .mockRejectedValueOnce(new ApiRequestError("Proibido.", { status: 403, code: "FORBIDDEN" }));
    await openConfirmation("job-title-concierge");
    await confirm();

    expect(modal().title).toBe("Sem permissão para esta ação");
    expect(modal().description).toBe(
      "Seu perfil não permite editar ou inativar cargos. Fale com o administrador do SURA.",
    );
    expect(modal().primaryAction.label).toBe("Entendi");
  });

  it("sem a permissão de edição, não há ação de inativar (cenário 6)", async () => {
    await render(JobTitleDetailsScreen, {
      roles: ["employee"],
      params: { id: "job-title-concierge" },
    });
    await act(async () => {});

    expect(texts()).not.toContain("Inativar cargo");
  });

  it("Serviço de Usuários fora do ar na consulta: a confirmação não abre, e \"Tentar novamente\" repete a consulta (cenários 4.8 e 4.9; CARG 10.05)", async () => {
    await render(JobTitleDetailsScreen, { params: { id: "job-title-concierge" } });
    await act(async () => {});
    setMockJobTitleUsersServiceAvailable(false);
    await pressButton("Inativar");

    expect(modal().title).toBe("Não foi possível inativar agora");
    expect(modal().description).toBe(
      "O sistema não respondeu. Nada foi alterado e nenhum convite foi cancelado. Tente novamente.",
    );
    expect([modal().primaryAction.label, modal().secondaryAction.label]).toEqual([
      "Tentar novamente",
      "Fechar",
    ]);
    expect(texts()).toContain("Ativo");

    setMockJobTitleUsersServiceAvailable(true);
    await act(async () => {
      await modal().primaryAction.onPress();
    });
    await act(async () => {});
    expect(modal().title).toBe("Inativar cargo?");
  });

  it.each([
    [
      "503 na ação",
      () =>
        jest
          .spyOn(jobTitlesService, "inactivateJobTitle")
          .mockRejectedValueOnce(new ApiRequestError("Indisponível.", { status: 503, code: "SERVICE_UNAVAILABLE" })),
    ],
    [
      "falha genérica",
      () =>
        jest
          .spyOn(jobTitlesService, "inactivateJobTitle")
          .mockRejectedValueOnce(new ApiRequestError("Erro.", { status: 500, code: "INTERNAL_SERVER_ERROR" })),
    ],
  ])("%s mostra o CARG 10.05, recarrega e continua ativo; Tentar novamente repete a ação (cenário 4.8)", async (_, fail) => {
    const get = jest.spyOn(jobTitlesService, "getJobTitle");
    await openConfirmation("job-title-concierge");
    const loads = get.mock.calls.length;
    fail();

    await confirm();

    expect(modal().title).toBe("Não foi possível inativar agora");
    expect(modal().description).toBe(
      "O sistema não respondeu. Nada foi alterado e nenhum convite foi cancelado. Tente novamente.",
    );
    expect([modal().primaryAction.label, modal().secondaryAction.label]).toEqual([
      "Tentar novamente",
      "Fechar",
    ]);
    expect(get.mock.calls.length).toBeGreaterThan(loads);
    expect(texts()).toContain("Ativo");

    await act(async () => {
      await modal().primaryAction.onPress();
    });
    await act(async () => {});
    expect(texts().some((text) => text.startsWith("Cargo inativado."))).toBe(true);
  });

  it("`JOB_TITLE_ALREADY_INACTIVE` mostra \"Este cargo já foi inativado\", e Ver situação atual recarrega (CARG 07.41)", async () => {
    const get = jest.spyOn(jobTitlesService, "getJobTitle");
    await openConfirmation("job-title-concierge");
    // Outra pessoa inativou o cargo enquanto a confirmação estava aberta.
    await mock.inactivateJobTitle("job-title-concierge", { roles: ["admin"] });
    const loads = get.mock.calls.length;

    await confirm();

    expect(modal().title).toBe("Este cargo já foi inativado");
    expect(modal().primaryAction.label).toBe("Ver situação atual");
    // Sem recarga antes do toque.
    expect(get.mock.calls.length).toBe(loads);
    expect(texts()).toContain("Ativo");

    await act(async () => modal().primaryAction.onPress());
    await act(async () => {});
    expect(get.mock.calls.length).toBeGreaterThan(loads);
    expect(texts()).toContain("Inativo");
  });

  it.each(["NETWORK_ERROR", "REQUEST_TIMEOUT"])(
    "%s fecha a confirmação, mostra a faixa e mantém o cargo ativo; Tentar novamente reabre a confirmação (CARG 07.42)",
    async (code) => {
      jest
        .spyOn(jobTitlesService, "inactivateJobTitle")
        .mockRejectedValueOnce(new ApiRequestError("Sem rede.", { status: 0, code }));
      await openConfirmation("job-title-concierge");
      await confirm();

      expect(renderer.root.findByType(AppModal).props.visible).toBe(false);
      expect(texts()).toContain("Sem internet. Não foi possível inativar e nada foi alterado.");
      expect(texts()).toContain("Ativo");
      expect(texts()).not.toContain("Cargo inativado.");

      await pressButton("Tentar novamente");
      expect(modal().visible).toBe(true);
      expect(modal().title).toBe("Inativar cargo?");
      expect(texts()).not.toContain("Sem internet. Não foi possível inativar e nada foi alterado.");
    },
  );
});

// SPEC-007, história 3: falha de rede no carregamento do detalhe (D8; T037).
// SPEC-007, história 3 (CARG 07.27 a 07.34 e 07.43; D8, D11, D13 e D15; T073 e
// T077; contracts/regras-do-aplicativo.md, seção 4).
describe("detalhe do cargo (SPEC-007)", () => {
  const jobTitlesService = require("@/services/job-titles/job-titles-service");
  const jobTitleRolesService = require("@/services/job-title-roles/job-title-roles-service");
  const usersService = require("@/services/users/users-service");
  const { ApiRequestError } = require("@/services/http/errors");
  const {
    setMockJobTitleUsersServiceAvailable,
  } = require("@/services/mocks/fixtures/job-titles-fixtures");
  const { JOB_TITLE_INACTIVATION_MESSAGE } = require("@/features/job-titles/job-title-dialogs");
  const JobTitleRolesCard = require("@/features/job-titles/components/JobTitleRolesCard").default;
  const OFFLINE_MESSAGE = "Sem internet. Você está vendo os últimos dados carregados.";

  afterEach(() => {
    jest.restoreAllMocks();
    setMockJobTitleUsersServiceAvailable(true);
  });

  async function openDetails(id, roles) {
    await render(JobTitleDetailsScreen, { roles, params: { id } });
    await act(async () => {});
  }

  // Recarrega como numa volta de foco: a sessão chega com outra lista de papéis,
  // e a tela pede o cargo de novo.
  async function refocus() {
    mockSession.user = { roles: [...mockSession.user.roles] };
    await act(async () => {
      renderer.update(React.createElement(JobTitleDetailsScreen));
    });
    await act(async () => {});
  }

  function rolesCard() {
    return renderer.root.findAllByType(JobTitleRolesCard)[0];
  }

  function chipLabels() {
    return rolesCard().findAllByType(Chip).map((chip) => chip.props.label);
  }

  // Nenhum perfil do mock só lê cargos: a sessão do `admin` passa a receber só as
  // permissões informadas, e o serviço de cargos continua respondendo.
  function grantOnly(...codes) {
    const permissionsService = require("@/services/permissions/permissions-service");
    jest
      .spyOn(permissionsService, "getUserGrants")
      .mockResolvedValue(codes.map((code) => ({ code })));
  }

  it("cargo ativo: topo com nome, situação e data, Sobre o cargo e nada de código ou setor (cenário 1; CARG 07.27)", async () => {
    await openDetails("job-title-concierge");
    const shown = texts();

    expect(shown).toEqual(
      expect.arrayContaining([
        "Concierge",
        "Ativo",
        "Atualizado em 04/11/2026",
        "Sobre o cargo",
        "Orienta hóspedes sobre serviços e passeios.",
      ]),
    );
    expect(shown).not.toContain("Resumo do cargo");
    expect(showsInternalCode()).toBe(false);
    // O bloco "Histórico recente" (SPEC-012, história 3) pode citar o setor nos
    // itens; a regra vale para o conteúdo do cargo.
    const RecentHistory = require("@/features/history/components/RecentHistory").default;
    const historyTexts = new Set(
      renderer.root
        .findAllByType(RecentHistory)
        .flatMap((block) => block.findAll((node) => typeof node.props.children === "string"))
        .map((node) => node.props.children),
    );
    const outsideHistory = shown.filter((text) => !historyTexts.has(text));
    expect(outsideHistory.some((text) => /setor/i.test(text))).toBe(false);
  });

  it("com users.roles.read, o card Perfis do cargo mostra um chip por perfil, em ordem alfabética (cenário 5)", async () => {
    jest.spyOn(jobTitleRolesService, "getJobTitleRoles").mockResolvedValue({
      jobTitleId: "job-title-concierge",
      roles: [
        { code: "recepcao", name: "Recepção" },
        { code: "governanca", name: "Governança" },
        { code: "colaborador", name: "Colaborador" },
      ],
    });
    await openDetails("job-title-concierge");

    expect(texts()).toContain("Perfis do cargo");
    expect(chipLabels()).toEqual(["Colaborador", "Governança", "Recepção"]);
    // Antes do card "Inativar cargo" (CARG 07.27).
    const shown = texts();
    expect(shown.indexOf("Perfis do cargo")).toBeGreaterThan(shown.indexOf("Sobre o cargo"));
    expect(shown.indexOf("Perfis do cargo")).toBeLessThan(shown.indexOf("Inativar cargo"));
  });

  it("o card de perfis também aparece no cargo inativo (CARG 07.29)", async () => {
    jest.spyOn(jobTitleRolesService, "getJobTitleRoles").mockResolvedValue({
      jobTitleId: "job-title-night-auditor",
      roles: [{ code: "recepcao", name: "Recepção" }],
    });
    await openDetails("job-title-night-auditor");

    expect(chipLabels()).toEqual(["Recepção"]);
  });

  it("sem users.roles.read, sem o card e sem chamar getJobTitleRoles; o resto abre (cenário 5)", async () => {
    grantOnly("structures.jobTitles.read", "structures.jobTitles.update");
    const roles = jest.spyOn(jobTitleRolesService, "getJobTitleRoles");
    await openDetails("job-title-concierge");

    expect(texts()).toContain("Concierge");
    expect(texts()).not.toContain("Perfis do cargo");
    expect(roles).not.toHaveBeenCalled();
  });

  it("com o Serviço de Usuários fora do ar no mock, o detalhe abre e o card diz Perfis indisponíveis (cenário 6; CARG 07.43)", async () => {
    setMockJobTitleUsersServiceAvailable(false);
    await openDetails("job-title-concierge");

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Concierge",
        "Ativo",
        "Orienta hóspedes sobre serviços e passeios.",
        "Atualizado em 04/11/2026",
        "Perfis do cargo",
        "Perfis indisponíveis no momento.",
      ]),
    );
    expect(texts()).not.toContain("Não foi possível carregar o cargo");
  });

  it.each(["NETWORK_ERROR", "REQUEST_TIMEOUT"])(
    "%s só em getJobTitleRoles: o detalhe abre e o card diz Perfis indisponíveis (cenário 6)",
    async (code) => {
      jest
        .spyOn(jobTitleRolesService, "getJobTitleRoles")
        .mockRejectedValue(new ApiRequestError("Sem rede.", { status: 0, code }));
      await openDetails("job-title-concierge");

      expect(texts()).toContain("Concierge");
      expect(texts()).toContain("Perfis indisponíveis no momento.");
      expect(texts()).not.toContain(OFFLINE_MESSAGE);
    },
  );

  it("FORBIDDEN só em getJobTitleRoles esconde o card", async () => {
    jest
      .spyOn(jobTitleRolesService, "getJobTitleRoles")
      .mockRejectedValue(new ApiRequestError("Proibido.", { status: 403, code: "FORBIDDEN" }));
    await openDetails("job-title-concierge");

    expect(texts()).toContain("Concierge");
    expect(texts()).not.toContain("Perfis do cargo");
  });

  it("cargo sem perfil: \"Nenhum perfil definido.\" e Concluir em Vínculos → Cargos, que abre Vínculos (T077; DEC-056 q1)", async () => {
    const { router } = require("expo-router");
    await openDetails("job-title-reservations-agent");

    expect(texts()).toContain("Agente de Reservas");
    expect(texts()).toContain("Nenhum perfil definido.");
    await pressButton("Concluir em Vínculos → Cargos");
    expect(router.push).toHaveBeenCalledWith("/links/job-titles/job-title-reservations-agent");
  });

  it("cargo sem perfil, sem users.jobTitleRoles.update: só o aviso, sem o botão (DEC-056 q1)", async () => {
    grantOnly("structures.jobTitles.read", "structures.jobTitles.update", "users.roles.read");
    await openDetails("job-title-reservations-agent");

    expect(texts()).toContain("Nenhum perfil definido.");
    expect(texts()).not.toContain("Concluir em Vínculos → Cargos");
  });

  it("cargo inativo sem perfil: só o aviso, porque os perfis dele não podem ser gravados", async () => {
    await openDetails("job-title-night-auditor");

    expect(texts()).toContain("Nenhum perfil definido.");
    expect(texts()).not.toContain("Concluir em Vínculos → Cargos");
  });

  it("cargo com perfis não oferece Concluir em Vínculos → Cargos", async () => {
    await openDetails("job-title-concierge");

    expect(texts()).not.toContain("Concluir em Vínculos → Cargos");
  });

  it("cargo ativo com a permissão: card Inativar cargo e Editar cargo na barra fixa (cenário 1; CARG 07.27)", async () => {
    await openDetails("job-title-concierge");
    const shown = texts();

    expect(shown).toEqual(
      expect.arrayContaining(["Inativar cargo", JOB_TITLE_INACTIVATION_MESSAGE, "Editar cargo"]),
    );
    // Sem o rótulo "CARGO", o subtítulo de "Sobre o cargo" e o card "Ações do cargo".
    expect(shown).not.toContain("CARGO");
    expect(shown).not.toContain("Propósito e principais entregas.");
    expect(shown).not.toContain("Ações do cargo");
    expect(shown).not.toContain("Reativar cargo");
    // Editar cargo fica fora da rolagem, na barra fixa.
    const scroll = renderer.root.findByType(require("react-native").ScrollView);
    const editInsideScroll = scroll.findAll(
      (node) => node.props.label === "Editar cargo" && typeof node.props.onPress === "function",
    );
    expect(editInsideScroll).toHaveLength(0);
  });

  it("cargo inativo: só Reativar cargo, sem Inativar cargo e sem Editar cargo em toda a tela (cenário 3; CARG 07.29)", async () => {
    await openDetails("job-title-night-auditor");
    const shown = texts();

    expect(shown).toContain("Inativo");
    // Texto do card "Reativar cargo" do CARG 07.29.
    expect(shown).toEqual(
      expect.arrayContaining(["Reativar cargo", "O cargo volta a aparecer nos setores e nos convites."]),
    );
    expect(shown).not.toContain("Inativar cargo");
    expect(shown).not.toContain("Editar cargo");
  });

  it("sem structures.jobTitles.update: sem o card de ações e sem a barra fixa (cenário 4; CARG 07.30)", async () => {
    grantOnly("structures.jobTitles.read", "users.roles.read");
    await openDetails("job-title-concierge");

    expect(texts()).toContain("Concierge");
    expect(texts()).not.toContain("Ações do cargo");
    expect(texts()).not.toContain("Editar cargo");
    expect(texts()).not.toContain("Inativar cargo");
    expect(texts()).toContain("Perfis do cargo");
  });

  it("não mostra colaboradores vinculados nem chama o Serviço de Usuários além dos perfis (cenário 2)", async () => {
    const spies = Object.keys(usersService)
      .filter((key) => typeof usersService[key] === "function")
      .map((key) => jest.spyOn(usersService, key));

    await openDetails("job-title-concierge");

    expect(texts().some((text) => /colaboradores vinculados/i.test(text))).toBe(false);
    spies.forEach((spy) => expect(spy).not.toHaveBeenCalled());
  });

  it("a lista de cargos continua sem pedir os perfis (SC-006)", async () => {
    const roles = jest.spyOn(jobTitleRolesService, "getJobTitleRoles");
    const listRoles = jest.spyOn(jobTitleRolesService, "listRoles");
    await render(JobTitlesScreen);
    await act(async () => {});

    expect(texts()).toContain("Concierge");
    expect(roles).not.toHaveBeenCalled();
    expect(listRoles).not.toHaveBeenCalled();
  });

  it("Editar cargo abre a edição", async () => {
    const { router } = require("expo-router");
    await openDetails("job-title-concierge");
    await pressButton("Editar cargo");

    expect(router.push).toHaveBeenCalledWith("/job-titles/job-title-concierge/edit");
  });

  it("sem descrição, Sobre o cargo diz \"Nenhuma descrição informada.\"; sem updatedAt, sem data (CARG 07.28)", async () => {
    const actual = await jobTitlesService.getJobTitle("job-title-concierge", { roles: ["admin"] });
    jest
      .spyOn(jobTitlesService, "getJobTitle")
      .mockResolvedValue({ ...actual, description: null, updatedAt: undefined });

    await openDetails("job-title-concierge");

    expect(texts()).toContain("Sobre o cargo");
    expect(texts()).toContain("Nenhuma descrição informada.");
    expect(texts().some((text) => /^Atualizado em/.test(text))).toBe(false);
  });

  it.each(["NETWORK_ERROR", "REQUEST_TIMEOUT"])(
    "%s na primeira carga mostra o erro de carregamento, e Tentar novamente carrega (CARG 07.33)",
    async (code) => {
      jest
        .spyOn(jobTitlesService, "getJobTitle")
        .mockRejectedValueOnce(new ApiRequestError("Sem rede.", { status: 0, code }));
      await openDetails("job-title-concierge");

      expect(texts()).toContain("Não foi possível carregar o cargo");
      expect(texts()).not.toContain(OFFLINE_MESSAGE);
      await pressButton("Tentar novamente");
      await act(async () => {});
      expect(texts()).toContain("Concierge");
    },
  );

  it.each(["NETWORK_ERROR", "REQUEST_TIMEOUT"])(
    "%s na recarga, com o cargo na tela, mantém os dados e mostra a faixa (CARG 07.34)",
    async (code) => {
      await openDetails("job-title-concierge");
      jest
        .spyOn(jobTitlesService, "getJobTitle")
        .mockRejectedValueOnce(new ApiRequestError("Sem rede.", { status: 0, code }));
      await refocus();

      expect(texts()).toContain(OFFLINE_MESSAGE);
      expect(texts()).toContain("Concierge");
      expect(texts()).toContain("Orienta hóspedes sobre serviços e passeios.");

      await pressButton("Tentar novamente");
      await act(async () => {});
      expect(texts()).not.toContain(OFFLINE_MESSAGE);
      expect(texts()).toContain("Concierge");
    },
  );

  it("JOB_TITLE_NOT_FOUND mostra \"Cargo não encontrado\" com Voltar à lista", async () => {
    await openDetails("job-title-inexistente");

    expect(texts()).toContain("Cargo não encontrado");
    expect(texts()).toContain("Voltar à lista");
  });

  it("erro de carregamento oferece Tentar novamente, que carrega o cargo", async () => {
    jest
      .spyOn(jobTitlesService, "getJobTitle")
      .mockRejectedValueOnce(new ApiRequestError("Falhou.", { status: 500, code: "INTERNAL_ERROR" }));
    await openDetails("job-title-concierge");

    expect(texts()).toContain("Não foi possível carregar o cargo");
    await pressButton("Tentar novamente");
    await act(async () => {});
    expect(texts()).toContain("Concierge");
  });

  it("nenhuma ação de excluir, com ou sem permissão (FR-019)", async () => {
    await openDetails("job-title-concierge");
    expect(texts().some((text) => /excluir/i.test(text))).toBe(false);
    act(() => renderer.unmount());

    grantOnly("structures.jobTitles.read");
    await openDetails("job-title-concierge");
    expect(texts()).toContain("Concierge");
    expect(texts().some((text) => /excluir/i.test(text))).toBe(false);
  });
});

// SPEC-012, história 3 (T056): "Histórico recente" no detalhe do cargo, com a
// primeira página do histórico (cenários 3.1, 3.2 e 3.3; HIST 12.01 a 12.07).
describe("\"Histórico recente\" no detalhe do cargo (SPEC-012, história 3)", () => {
  const historyService = require("@/services/history/history-service");
  const { router: historyRouter } = require("expo-router");
  const permissionsService = require("@/services/permissions/permissions-service");
  const { PERMISSIONS } = permissionsService;
  const FAILURE = "Não foi possível carregar o histórico recente.";

  afterEach(() => jest.restoreAllMocks());

  async function open() {
    await render(JobTitleDetailsScreen, { params: { id: "job-title-concierge" } });
    await act(async () => {});
  }

  it("consulta a primeira página com pageSize=5 e mostra o bloco (cenário 3.1; HIST 12.01)", async () => {
    const list = jest.spyOn(historyService, "listJobTitleHistory");
    await open();

    expect(list).toHaveBeenCalledWith("job-title-concierge", { page: 1, pageSize: 5 }, { roles: ["admin"] });
    expect(texts()).toContain("Histórico recente");
    expect(texts()).toContain("Últimas mudanças.");
    const { items } = await list.mock.results[0].value;
    expect(items.length).toBeGreaterThan(0);
    expect(items.length).toBeLessThanOrEqual(5);
  });

  it("\"Ver histórico completo\" abre o histórico do cargo em 1 toque (SC-002)", async () => {
    await open();
    historyRouter.push.mockClear();
    await pressButton("Ver histórico completo");

    expect(historyRouter.push).toHaveBeenCalledWith({
      pathname: "/job-titles/[id]/history",
      params: { id: "job-title-concierge", name: "Concierge" },
    });
  });

  it("com a permissão só com escopo, o bloco não aparece e nada é consultado (cenário 3.2; HIST 12.07)", async () => {
    jest.spyOn(permissionsService, "getUserGrants").mockResolvedValue([
      { code: PERMISSIONS.JOB_TITLES_READ },
      { code: PERMISSIONS.HISTORY_READ, scope: "property" },
    ]);
    const list = jest.spyOn(historyService, "listJobTitleHistory");
    await open();

    const shown = texts().join(" ");
    expect(shown).toContain("Concierge");
    expect(shown).not.toContain("Histórico recente");
    expect(list).not.toHaveBeenCalled();
  });

  it("sem a permissão, o bloco não aparece, nada o substitui e nada é consultado (cenário 3.2; HIST 12.07)", async () => {
    jest
      .spyOn(permissionsService, "getUserGrants")
      .mockResolvedValue([{ code: PERMISSIONS.JOB_TITLES_READ }]);
    const list = jest.spyOn(historyService, "listJobTitleHistory");
    await open();

    const shown = texts().join(" ");
    expect(shown).toContain("Concierge");
    expect(shown).not.toContain("Histórico recente");
    expect(shown).not.toContain(FAILURE);
    expect(list).not.toHaveBeenCalled();
  });

  it("sem alterações registradas, mostra o vazio do HIST 12.04 (cenário 3.3)", async () => {
    jest.spyOn(historyService, "listJobTitleHistory").mockResolvedValue({
      items: [],
      pagination: { page: 1, pageSize: 5, totalItems: 0, totalPages: 0 },
    });
    await open();

    expect(texts()).toContain("Histórico recente");
    expect(texts()).toContain("Nenhuma alteração registrada ainda.");
    expect(texts()).not.toContain("Ver histórico completo");
  });

  it("na falha, mostra o erro do HIST 12.06, e a nova tentativa consulta de novo", async () => {
    const list = jest
      .spyOn(historyService, "listJobTitleHistory")
      .mockRejectedValueOnce(new Error("falhou"));
    await open();

    expect(texts()).toContain(FAILURE);
    expect(texts()).not.toContain("Ver histórico completo");
    const retry = renderer.root.find(
      (node) =>
        node.props.accessibilityRole === "button" &&
        typeof node.props.onPress === "function" &&
        node.findAll((child) => child.props.children === "Tentar novamente").length > 0,
    );
    await act(async () => {
      retry.props.onPress();
    });
    await act(async () => {});

    expect(list).toHaveBeenCalledTimes(2);
    expect(texts()).not.toContain(FAILURE);
    expect(texts()).toContain("Ver histórico completo");
  });
});
