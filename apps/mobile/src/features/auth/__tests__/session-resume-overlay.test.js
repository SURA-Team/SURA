jest.mock("@/components/ui/AppModal", () => "AppModal");
jest.mock("@/components/ui/Loading", () => "Loading");

const React = require("react");
const { act, create } = require("react-test-renderer");
const SessionResumeOverlay = require("@/features/auth/components/SessionResumeOverlay").default;
const { RESUME_STATUS } = require("@/services/auth/session-resume");

describe("avisos da retomada de acesso", () => {
  // O aviso da entrada tem o desenho grosso e a cor própria (AJUSTE-002).
  it.each([RESUME_STATUS.OFFLINE, RESUME_STATUS.CONNECTION_LOST])(
    "%s mostra o aviso sem conexão da entrada",
    (status) => {
      let renderer;
      act(() => {
        renderer = create(React.createElement(SessionResumeOverlay, { status }));
      });
      const visible = renderer.root
        .findAllByType("AppModal")
        .filter((node) => node.props.visible);

      expect(visible).toHaveLength(1);
      expect(visible[0].props.iconName).toBe("offline-bold");
      act(() => renderer.unmount());
    },
  );
});
