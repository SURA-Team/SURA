import { File, Paths } from "expo-file-system";
import { Platform } from "react-native";

// Aviso de foto recusada depois da conclusão do autocadastro (SPEC-017, US6,
// FR-010). A situação da foto vem do servidor (`photoStatus`); o aparelho só
// guarda que o aviso daquela foto já foi visto, por usuário, sem dado pessoal
// além dos identificadores (data-model, seção 3, "Marca de aviso visto").

export const PROFILE_PHOTO_STATUS = Object.freeze({
  APPROVED: "approved",
  VERIFYING: "verifying",
  REJECTED: "rejected",
});

const STORAGE_NAME = "sura-rejected-photo-notices";

function storageFile() {
  return new File(Paths.document, STORAGE_NAME);
}

// { [userId]: photoFileId do último aviso visto }. Leitura que falha vale como
// "nada visto": no pior caso, o aviso aparece de novo.
async function readMarks() {
  try {
    if (Platform.OS === "web") {
      return JSON.parse(globalThis.localStorage?.getItem(STORAGE_NAME) ?? "{}") ?? {};
    }
    const file = storageFile();
    if (!file.exists) return {};
    return JSON.parse(await file.text()) ?? {};
  } catch {
    return {};
  }
}

async function writeMarks(marks) {
  const content = JSON.stringify(marks);
  if (Platform.OS === "web") {
    globalThis.localStorage?.setItem(STORAGE_NAME, content);
    return;
  }
  const file = storageFile();
  if (!file.exists) file.create();
  await file.write(content);
}

/**
 * O perfil pede o aviso: foto atual recusada e aviso desta foto ainda não
 * visto. Outra foto recusada mostra de novo, porque a marca é por foto.
 */
export async function shouldShowRejectedPhotoNotice(profile) {
  const { id, photoFileId, photoStatus } = profile ?? {};
  if (!id || !photoFileId || photoStatus !== PROFILE_PHOTO_STATUS.REJECTED) return false;

  const marks = await readMarks();
  return marks[id] !== photoFileId;
}

/** "Agora não" ou foto nova enviada: o aviso desta foto não volta. */
export async function markRejectedPhotoNoticeSeen(userId, photoFileId) {
  if (!userId || !photoFileId) return;
  const marks = await readMarks();
  // Só a última foto de cada usuário: a marca de outra foto é substituída.
  await writeMarks({ ...marks, [userId]: photoFileId }).catch(() => {});
}

/** Saída da conta: as marcas são apagadas do aparelho. */
export async function clearRejectedPhotoNotices() {
  try {
    if (Platform.OS === "web") {
      globalThis.localStorage?.removeItem(STORAGE_NAME);
      return;
    }
    const file = storageFile();
    if (file.exists) file.delete();
  } catch {
    // Sem a marca, o pior caso é o aviso aparecer de novo.
  }
}
