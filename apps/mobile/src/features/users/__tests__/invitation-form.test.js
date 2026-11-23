const React = require("react");
const { Text } = require("react-native");
const { act, create } = require("react-test-renderer");

jest.mock("react-native-safe-area-context", () => ({
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));
const InvitationForm = require("@/features/users/components/InvitationForm").default;
const {
  EMPTY_INVITATION_VALUES,
  getInvitationErrorFeedback,
} = require("@/features/users/invitation-form-model");

const OPTIONS = Object.freeze({
  scope: {},
  properties: [
    {
      id: "property-1",
      name: "Hotel Centro",
      sectors: [
        {
          id: "sector-1",
          name: "Recepção",
          jobTitles: [{ id: "job-title-1", name: "Recepcionista" }],
        },
      ],
    },
  ],
});

const VALUES = Object.freeze({
  ...EMPTY_INVITATION_VALUES,
  email: "novo@gmail.com",
  propertyId: "property-1",
  sectorId: "sector-1",
  jobTitleId: "job-title-1",
  admissionDate: "14/10/2026",
});

function render(props) {
  let renderer;
  act(() => {
    renderer = create(
      React.createElement(InvitationForm, {
        errors: {},
        onChange: jest.fn(),
        options: OPTIONS,
        values: VALUES,
        ...props,
      }),
    );
  });
  return renderer;
}

function texts(renderer) {
  return renderer.root.findAllByType(Text).map((node) => node.props.children);
}

function findLink(renderer, label) {
  return renderer.root
    .findAll((node) => node.props.accessibilityRole === "link" && node.props.onPress)
    .find((node) => node.findAllByType(Text).some((text) => text.props.children === label));
}

// TASK-USER-019 e seção 5.6 da especificação de UX/UI de Usuários.
describe("InvitationForm com cargo sem perfil", () => {
  const errors = { jobTitleId: getInvitationErrorFeedback({ code: "JOB_TITLE_WITHOUT_ROLES" }) };

  it("mostra a recusa junto ao cargo e mantém os dados", () => {
    const renderer = render({ errors });

    expect(texts(renderer)).toContain(errors.jobTitleId.message);
    expect(JSON.stringify(renderer.toJSON())).toContain("novo@gmail.com");
  });

  it("oferece \"Vincular perfis ao cargo\" a quem pode gravar os perfis", () => {
    const onOpenJobTitleRoles = jest.fn();
    const renderer = render({ errors, onOpenJobTitleRoles });

    act(() => {
      findLink(renderer, "Vincular perfis ao cargo").props.onPress();
    });
    expect(onOpenJobTitleRoles).toHaveBeenCalledTimes(1);
  });

  it("não mostra o link sem a permissão", () => {
    const renderer = render({ errors });

    expect(findLink(renderer, "Vincular perfis ao cargo")).toBeUndefined();
  });
});
