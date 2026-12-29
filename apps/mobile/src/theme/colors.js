// Design tokens extraídos dos estilos existentes em `src/app` e `src/components`.
// Os valores hexadecimais são preservados exatamente como estavam; apenas a
// nomenclatura é nova.
const colors = {
  background: {
    default: "#FDFBF5",
    alt: "#FFFFFF",
    // Mesmo valor do `backgroundColor` do expo-splash-screen em `app.json`.
    // Manter os dois iguais evita piscada entre o splash nativo e a abertura.
    splash: "#1A1265",
  },
  surface: {
    default: "#FFFFFF",
    modal: "#FEFCF5",
    brandMark: "#F9F5EA",
    tint: "#F0EEFF",
    tintAlt: "#F0EFFF",
    tintStrong: "#F1F0FF",
    tintSoft: "#F0EDFF",
  },
  text: {
    primary: "#202534",
    heading: "#201B3D",
    input: "#131927",
    black: "#000000",
    secondary: "#4D5461",
    secondaryAlt: "#4F5261",
    muted: "#74778A",
    mutedAlt: "#77748A",
    subtle: "#6D7182",
    faint: "#565A6C",
    placeholder: "#777B8C",
    onBrand: "#FFFFFF",
    onBrandSoft: "#F1F0FF",
    onBrandFaint: "#DEDDFE",
    onBrandMuted: "#C9C7F7",
    // Subitens do menu (TAR 38.07).
    onBrandSubitem: "#C9C7F7",
    onDarkMuted: "#FFFFFFE0",
    violetStrong: "#291C7A",
  },
  border: {
    default: "#DFE1E8",
    subtle: "#E1E2E7",
    lavender: "#F1F0FF",
    lavenderStrong: "#DEDDFE",
    violet: "#C7BFFF",
    onDark: "#1A0F61",
    onDarkSubtle: "rgba(255,255,255,0.14)",
    onDarkStrong: "rgba(255,255,255,0.16)",
    onDarkFaint: "#FFFFFF38",
  },
  brand: {
    primary: "#4A45C0",
    // Mesma cor do cabeçalho, usada quando uma etapa já foi
    // concluída: precisa ficar mais escuro que `primary` (a etapa atual) para
    // que os dois estados do passo a passo se distingam sem depender da cor.
    deep: "#1A1265",
    primaryDark: "#382BB7",
    primaryAlt: "#6156D9",
    primaryVivid: "#5147D8",
    eyebrow: "#4A45BF",
    accent: "#7866F0",
    onPrimary: "#FFFFFF",
  },
  icon: {
    default: "#202534",
    muted: "#697080",
    faint: "#9AA0AE",
    subtle: "#73788B",
  },
  status: {
    successBackground: "#EAF8F0",
    successText: "#267547",
    warningBackground: "#FFF6E4",
    warningText: "#8A5A08",
    neutralBackground: "#ECEEF1",
    neutralText: "#5E6470",
    danger: "#D93E39",
    // Fundo de selos e alertas de erro, como o convite "Expirado" (USR 08).
    dangerBackground: "#FDEDEC",
    dangerText: "#DE1F4A",
    // Fundo dos avisos informativos, como o dos campos travados (USR 02.7).
    infoBackground: "#F0EFFF",
    infoBorder: "#4A45C0",
    dangerBorder: "#D93E39",
    // Selos com contorno dos convites pendentes (USR 08, TASK-USER-025).
    pendingBadgeBackground: "#FFF8E6",
    pendingBadgeBorder: "#F5C451",
    pendingBadgeText: "#8C5E00",
    expiredBadgeBackground: "#FEF3F2",
    expiredBadgeBorder: "#D92D20",
    expiredBadgeText: "#B42318",
    online: "#33C773",
  },
  overlay: {
    scrim: "rgba(10,8,28,0.56)",
    loading: "rgba(14, 13, 32, 0.68)",
    modal: "rgba(14, 13, 32, 0.5)",
    whiteSoft: "rgba(255,255,255,0.10)",
    // Cartão da pessoa no menu (TAR 38.07).
    whiteFaint: "rgba(255,255,255,0.08)",
    // Fundo do item selecionado do menu (TAR 37.07 e 38.07).
    menuSelected: "rgba(74,61,168,0.75)",
    onDarkFill: "#FFFFFF1A",
  },
  avatarPalette: ["#E3B78C", "#6E8B82", "#8A6B65"],
  // Escalas do DESIGN-SYSTEM do Figma (frame Colors), de 900 a 50.
  palette: {
    primary: { 900: "#1A1265", 800: "#2A2380", 700: "#3A34A0", 600: "#4A45C0", 500: "#5E5AD9", 400: "#7668FF", 300: "#9A94FF", 200: "#BDB9FF", 100: "#DEDDFE", 50: "#F1F0FF" },
    grey: { 900: "#131927", 800: "#212936", 700: "#394050", 600: "#4D5461", 500: "#6D717F", 400: "#9EA2AE", 300: "#D2D5DB", 200: "#E5E7EA", 100: "#F3F4F6", 50: "#F9FAFB" },
    green: { 900: "#1C4D27", 800: "#256533", 700: "#308242", 600: "#3DA755", 500: "#43B75D", 50: "#ECF8EF" },
    red: { 900: "#641D1A", 800: "#832523", 700: "#A9302D", 600: "#D93E39", 500: "#EE443F", 50: "#FDECEC" },
    yellow: { 900: "#6B4700", 800: "#8C5E00", 700: "#B57900", 600: "#E89B00", 500: "#FFAA00", 50: "#FFF7E6" },
    // Tons do fundo do Chat: divisão de data e campo de escrever (CHAT 24.01 e 24.05).
    brown: { 200: "#F0E9D9", 100: "#F9F5EA", 50: "#FDFBF5" },
  },
  // Valores dos wireframes de Estrutura Organizacional que não estão nas
  // escalas acima (TASK-ORG-012).
  wireframe: {
    cardBorderWarm: "#E0DED6",
    errorStrong: "#D92D20",
    errorText: "#B42318",
    errorSurface: "#FEF3F2",
    errorBorder: "#FECDCA",
    successBorder: "#BFE3C8",
    skeletonStrong: "#ECEEF3",
    skeletonSoft: "#F1F2F6",
    photoPlaceholder: "#E9E7F7",
    emptyPhotoSurface: "#F8F7FF",
    emptyPhotoBorder: "#C7BFFF",
    photoBadge: "rgba(26,18,101,0.88)",
    divider: "#E3E3E8",
    heading: "#212430",
    avatarInitials: "#E8E5FF",
    // Fundos dos avatares com iniciais brancas das listas de pessoas dos
    // frames PROP 09 e PROP 13 (SPEC-009 e SPEC-013), na ordem em que aparecem.
    avatarPalette: [
      "#8A3B12",
      "#8B1E5A",
      "#6B2FA0",
      "#256533",
      "#1F5F8B",
      "#5B3FB0",
      "#4A45C0",
      "#1A1265",
      "#2F5D50",
      "#7A4A00",
    ],
    historyText: "#292B38",
    filterBorder: "#C2C4D1",
    // Zona de atenção do "Inativar propriedade" (PROP 03, página REVIEW TELAS).
    attentionSurface: "#FFF7F6",
    attentionBorder: "#F4C7C3",
    // Alerta de erro com ação (USR 15.14 e 15.34, SPEC-015).
    alertErrorSurface: "#FDECEB",
    alertErrorText: "#B3261E",
    // Selos de situação e estado de atenção da lista de usuários (USR 15.01 a
    // 15.16, SPEC-015).
    badgeActiveSurface: "#E7F5EC",
    badgeActiveText: "#1F6B3D",
    badgePendingSurface: "#FFF3D6",
    badgePendingText: "#7A4A00",
    stateWarningSurface: "#FFF3D6",
    stateWarningIcon: "#B26A00",
    skeletonLineSoft: "#EEF0F2",
    // Avisos e selos do envio de arquivo (ARQ 01.08, 01.12, 01.16 e 01.22;
    // SPEC-001).
    dangerNoticeSurface: "#FDECEB",
    dangerNoticeText: "#B3261E",
    warningNoticeSurface: "#FFF3D6",
    warningNoticeText: "#7A4A00",
    // Contorno das regras do acesso de emergência (ARQ 02.36).
    warningNoticeBorder: "#EDC74D",
    successBadgeSurface: "#E7F5EC",
    successBadgeText: "#1F6B3D",
    acceptedCheck: "#2E7D4F",
    // Aviso acima do título do login (AUTH 06.3).
    loginNoticeSurface: "#E6F4FF",
    loginNoticeBorder: "#0095FF",
    // Regra da senha já atendida (AUTH 03.3).
    passwordRuleMet: "#20B486",
  },
  // Cores dos frames da página SPEC 007 — CARGOS que não estão nas escalas
  // acima; usadas só nas telas de cargo (SPEC-007, D18).
  frames: {
    error: "#B3261E",
    errorSurface: "#FDECEB",
    stepTrack: "#E3E5EB",
    warningIcon: "#B26A00",
    warningSurface: "#FFF3D6",
    successIcon: "#2E7D4F",
    successSurface: "#E7F5EC",
    successText: "#1F6B3D",
    scrim: "rgba(19,25,39,0.5)",
    toastIcon: "#7FD8A2",
  },
  // Valores dos frames TAR 36.01 a 36.10 que não estão nas escalas acima
  // (SPEC-036).
  tasks: {
    overdue: "#B3261E",
    overdueBackground: "#FDECEB",
    done: "#2E7D4F",
    doneBackground: "#E7F5EC",
    doneText: "#1F6B3D",
    returnedBackground: "#FFF3D6",
    returnedText: "#7A4A00",
    attentionIcon: "#B26A00",
    skeletonSoft: "#EEF0F2",
    // Aviso flutuante com ação (TAR 36.10).
    noticeCheck: "#7FD8A2",
    noticeAction: "#B9B6FF",
  },
  // Séries de gráfico: barra e texto de cada uma.
  chart: {
    primary: "#4A45C0",
    primaryText: "#4A45C0",
    secondary: "#E0A33A",
    secondaryText: "#8A5A08",
  },
  gradients: {
    // Fundo do menu aberto, da esquerda para a direita (TAR 38.07). A barra do
    // cabeçalho tem cor lisa.
    header: {
      colors: ["#1A0F6F", "#130A57"],
      start: { x: 0, y: 0.5 },
      end: { x: 1, y: 0.5 },
    },
    // Fundo da Entrada (AUTH 01) e, abaixo, o do topo das telas com painel
    // (AUTH 02). O navegador usa só o ângulo entre `start` e `end` e desenha de
    // canto a canto: com `start` no canto e `end` no fim dessa linha, o desenho
    // é o mesmo no celular.
    screen: {
      colors: ["#170c63", "#24138b", "#12084f"],
      locations: [0.009, 0.368, 0.756],
      start: { x: 0, y: 0 },
      end: { x: 1.678, y: 0.354 },
    },
    screenWithPanel: {
      colors: ["#170c63", "#24138b", "#12084f"],
      locations: [0.003, 0.129, 0.265],
      start: { x: 0, y: 0 },
      end: { x: 1.02, y: 0.996 },
    },
    // Linha do topo do painel (AUTH 02), de #4F4AD6 a #45B8FF. A terceira cor é a
    // metade do caminho: sem ela, o Android e o navegador perdem o azul.
    panelEdge: {
      colors: [
        "rgba(79, 74, 214, 0)",
        "rgba(79, 74, 214, 0.65)",
        "rgba(74, 129, 235, 0.325)",
        "rgba(69, 184, 255, 0)",
      ],
      locations: [0, 0.5, 0.75, 1],
      start: { x: 0, y: 0.5 },
      end: { x: 1, y: 0.5 },
    },
  },
};

export default colors;
