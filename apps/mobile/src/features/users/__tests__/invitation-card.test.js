const React = require("react");
const { StyleSheet, Text, View } = require("react-native");
const { act, create } = require("react-test-renderer");

const InvitationCard = require("@/features/users/components/InvitationCard").default;
const { colors } = require("@/theme");

// TASK-USER-025: card do convite pendente no visual do USR 08 revisado.
const INVITATION = Object.freeze({
  id: "user-1",
  email: "novo@gmail.com",
  status: "invited",
  officialLink: {
    property: { name: "Hotel Centro" },
    sector: { name: "Recepção" },
    jobTitle: { name: "Recepcionista" },
  },
  invitation: { sentAt: "2026-10-20T10:00:00Z", expiresAt: "2026-10-27T10:00:00Z" },
});

function render(props) {
  let renderer;
  act(() => {
    renderer = create(React.createElement(InvitationCard, { invitation: INVITATION, ...props }));
  });
  return renderer;
}

function findByLabel(renderer, label) {
  return renderer.root.find((node) => node.props.accessibilityLabel === label && node.props.onPress);
}

function findText(renderer, label) {
  return renderer.root.findAllByType(Text).find((node) => node.props.children === label);
}

describe("InvitationCard", () => {
  test.each([
    ["invited", "Pendente", colors.status.pendingBadgeBorder, colors.status.pendingBadgeText],
    [
      "invitation_expired",
      "Expirado",
      colors.status.expiredBadgeBorder,
      colors.status.expiredBadgeText,
    ],
  ])("mostra o selo %s com contorno", (status, label, border, color) => {
    const renderer = render({ invitation: { ...INVITATION, status } });
    const badge = renderer.root
      .findAllByType(View)
      .find((node) => node.props.accessibilityLabel === `Situação: ${label}`);

    expect(StyleSheet.flatten(badge.props.style)).toMatchObject({
      borderWidth: 1,
      borderColor: border,
    });
    expect(StyleSheet.flatten(findText(renderer, label).props.style).color).toBe(color);
  });

  test("mostra e-mail, vínculo e datas", () => {
    const renderer = render();
    const texts = renderer.root.findAllByType(Text).map((node) => node.props.children);

    expect(texts).toContain("novo@gmail.com");
    expect(texts).toContain("Recepcionista • Recepção");
    expect(texts.some((text) => String(text).startsWith("Hotel Centro • Enviado em"))).toBe(true);
  });

  test("Cancelar convite fica só em texto vermelho", () => {
    const renderer = render();
    const text = findText(renderer, "Cancelar convite");

    expect(StyleSheet.flatten(text.props.style).color).toBe(colors.status.expiredBadgeText);
  });

  test("aciona as duas ações com o convite", () => {
    const onResend = jest.fn();
    const onCancel = jest.fn();
    const renderer = render({ onResend, onCancel });

    act(() => findByLabel(renderer, "Reenviar convite para novo@gmail.com").props.onPress());
    act(() => findByLabel(renderer, "Cancelar convite para novo@gmail.com").props.onPress());

    expect(onResend).toHaveBeenCalledWith(INVITATION);
    expect(onCancel).toHaveBeenCalledWith(INVITATION);
  });

  test("bloqueia as duas ações enquanto uma está em andamento", () => {
    const renderer = render({ busyAction: "resend" });

    expect(findText(renderer, "Reenviando…")).toBeDefined();
    expect(findByLabel(renderer, "Reenviar convite para novo@gmail.com").props.disabled).toBe(true);
    expect(findByLabel(renderer, "Cancelar convite para novo@gmail.com").props.disabled).toBe(true);
  });
});
