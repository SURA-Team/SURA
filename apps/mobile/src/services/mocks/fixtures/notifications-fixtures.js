import {
  NOTIFICATION_MODULES,
  NOTIFICATION_SCREENS,
  NOTIFICATION_TYPES,
} from "../../notifications/notification-types";
import { MOCK_FILE_IDS } from "./files-fixtures";

// Avisos iniciais da central no mock de cliente (SPEC-040, ADR-021). Cada
// colaborador que entra no mock recebe uma cópia própria, com as datas contadas
// a partir do momento em que a central é lida pela primeira vez: dois avisos
// de hoje, não lidos, e os demais de ontem e de dias antes, já lidos. Os textos
// são os do catálogo (`data-model.md`, "Catálogo"), montados pelo servidor.

const HOUR_MS = 60 * 60 * 1000;
const DAY_MS = 24 * HOUR_MS;

/** Identificadores usados pelos testes e pela documentação do mock. */
export const MOCK_NOTIFICATION_IDS = Object.freeze({
  FILE_RELEASED: "0b6c2d1e-5c1a-4d11-9a2e-0d8a2f6f1c01",
  INVITATION_CANCELLED: "0b6c2d1e-5c1a-4d11-9a2e-0d8a2f6f1c02",
  FILE_REJECTED: "0b6c2d1e-5c1a-4d11-9a2e-0d8a2f6f1c03",
  PHOTO_REJECTED: "0b6c2d1e-5c1a-4d11-9a2e-0d8a2f6f1c04",
  FILE_GONE: "0b6c2d1e-5c1a-4d11-9a2e-0d8a2f6f1c05",
});

/** Arquivo que não existe mais no Serviço de Arquivos: o toque abre o NOTIF 40.10. */
export const MOCK_GONE_FILE_ID = "file-apagado-depois-do-aviso";

/** Arquivo recusado e já removido; o toque abre o ARQ 01.21 sem consultá-lo. */
export const MOCK_REJECTED_FILE_ID = "file-escala-recusada";

/** Foto recusada que já foi trocada no perfil: o toque abre o NOTIF 40.10. */
export const MOCK_REJECTED_PHOTO_ID = "file-foto-de-perfil-recusada";

/**
 * Avisos da central de um colaborador, do mais novo para o mais antigo.
 * `now` é a hora da primeira leitura, em milissegundos.
 */
export function buildInitialNotifications(now = Date.now()) {
  const at = (offsetMs) => new Date(now - offsetMs).toISOString();

  return [
    {
      id: MOCK_NOTIFICATION_IDS.FILE_RELEASED,
      type: NOTIFICATION_TYPES.FILE_RELEASED,
      module: NOTIFICATION_MODULES.FILES,
      title: "Arquivo liberado",
      summary: '"Manual do colaborador" já aparece em Ver arquivos.',
      occurredAt: at(5 * 60 * 1000),
      isRead: false,
      itemId: MOCK_FILE_IDS.PDF,
      target: { screen: NOTIFICATION_SCREENS.FILE, params: { fileId: MOCK_FILE_IDS.PDF } },
    },
    {
      id: MOCK_NOTIFICATION_IDS.INVITATION_CANCELLED,
      type: NOTIFICATION_TYPES.INVITATION_CANCELLED,
      module: NOTIFICATION_MODULES.USERS,
      title: "Convite cancelado",
      summary:
        "O convite de marina.souza@exemplo.com para o Hotel Batel foi cancelado porque Ana Ribeiro inativou o setor Recepção.",
      actor: { id: "user-ana-ribeiro", name: "Ana Ribeiro" },
      occurredAt: at(45 * 60 * 1000),
      isRead: false,
      itemId: "user-convidado-91",
      target: { screen: NOTIFICATION_SCREENS.CENTER, params: {} },
    },
    {
      id: MOCK_NOTIFICATION_IDS.FILE_REJECTED,
      type: NOTIFICATION_TYPES.FILE_REJECTED,
      module: NOTIFICATION_MODULES.FILES,
      title: "Arquivo recusado",
      summary: '"Escala_dezembro.xlsx" não foi liberado.',
      occurredAt: at(DAY_MS),
      isRead: true,
      itemId: MOCK_REJECTED_FILE_ID,
      target: {
        screen: NOTIFICATION_SCREENS.REJECTED_FILE,
        params: { fileId: MOCK_REJECTED_FILE_ID },
      },
    },
    {
      id: MOCK_NOTIFICATION_IDS.PHOTO_REJECTED,
      type: NOTIFICATION_TYPES.PHOTO_REJECTED,
      module: NOTIFICATION_MODULES.PROFILE,
      title: "Foto de perfil recusada",
      summary: "Sua foto não foi aprovada. Envie outra no seu perfil.",
      occurredAt: at(DAY_MS + 3 * HOUR_MS),
      isRead: true,
      itemId: MOCK_REJECTED_PHOTO_ID,
      target: { screen: NOTIFICATION_SCREENS.PROFILE_PHOTO, params: {} },
    },
    {
      id: MOCK_NOTIFICATION_IDS.FILE_GONE,
      type: NOTIFICATION_TYPES.FILE_RELEASED,
      module: NOTIFICATION_MODULES.FILES,
      title: "Arquivo liberado",
      summary: '"Escala de novembro" já aparece em Ver arquivos.',
      occurredAt: at(4 * DAY_MS),
      isRead: true,
      itemId: MOCK_GONE_FILE_ID,
      target: { screen: NOTIFICATION_SCREENS.FILE, params: { fileId: MOCK_GONE_FILE_ID } },
    },
  ];
}
