import {
  ACCEPTED_IMAGE_CONTENT_TYPES,
  FILE_MAX_SIZE_BYTES,
  normalizeImageContentType,
} from "./file-rules";

// Política de envio do ambiente (`getFileUploadPolicy`, SPEC-001, pesquisa R4):
// os tipos e os limites aceitos em cada finalidade. O aplicativo a usa para
// mostrar os formatos na etapa Arquivo e para conferir antes de enviar; o
// servidor confere de novo (FR-005).

export const FILE_PURPOSES = Object.freeze({
  GENERAL: "general",
  PROFILE_PHOTO: "profilePhoto",
  PROPERTY_PHOTO: "propertyPhoto",
  CHAT_ATTACHMENT: "chatAttachment",
});

function imageTypes() {
  return ACCEPTED_IMAGE_CONTENT_TYPES.map((contentType) => ({
    contentType,
    maxSizeBytes: FILE_MAX_SIZE_BYTES,
  }));
}

/**
 * Reserva usada quando a política não responde: só imagens, que todo ambiente
 * aceita (pesquisa R4). O servidor confere de novo.
 */
export const IMAGES_ONLY_POLICY = Object.freeze({
  purposes: Object.values(FILE_PURPOSES).map((purpose) => ({ purpose, types: imageTypes() })),
});

/** Tipos aceitos na finalidade, na ordem da política. */
export function typesForPurpose(policy, purpose = FILE_PURPOSES.GENERAL) {
  const entry = (policy ?? IMAGES_ONLY_POLICY).purposes?.find(
    (item) => item.purpose === purpose,
  );
  return entry?.types ?? [];
}

/** Limite do tipo na finalidade, ou `null` se o tipo não é aceito nela. */
export function limitFor(policy, purpose, contentType) {
  const normalized = normalizeImageContentType(contentType);
  return typesForPurpose(policy, purpose).find((type) => type.contentType === normalized) ?? null;
}

/**
 * Política recebida do servidor, só com o que o aplicativo usa. Uma resposta
 * sem a lista de finalidades vale como ausente e leva à reserva.
 */
export function normalizeUploadPolicy(response) {
  if (!Array.isArray(response?.purposes)) return IMAGES_ONLY_POLICY;

  return Object.freeze({
    purposes: response.purposes.map(({ purpose, types }) => ({
      purpose,
      types: (Array.isArray(types) ? types : []).map((type) => ({
        contentType: type.contentType,
        maxSizeBytes: type.maxSizeBytes,
        ...(Number.isFinite(type.maxDurationSeconds)
          ? { maxDurationSeconds: type.maxDurationSeconds }
          : {}),
      })),
    })),
  });
}
