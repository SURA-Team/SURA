import * as Crypto from "expo-crypto";
import { Directory, File, Paths } from "expo-file-system";
import { DRAFT_CONFIG } from "./draft-config";

// Cópia da foto e dos arquivos do rascunho no Android e no iOS (SPEC-014, D2):
// `Paths.cache/sura-drafts/<userId>/<tipo>/<uuid>.<ext>`. O nome gerado evita
// gravar no caminho o nome original, que pode ter dado pessoal; o nome original
// fica só nos metadados. Na web, `draft-files.web.js`.

const DRAFTS_DIRECTORY = "sura-drafts";

/** Falha ao copiar o arquivo para o rascunho (por exemplo, sem espaço). */
export class DraftFileCopyError extends Error {
  constructor() {
    super("Não foi possível guardar a cópia do arquivo do rascunho.");
    this.name = "DraftFileCopyError";
    this.code = "DRAFT_FILE_COPY_FAILED";
  }
}

function extensionOf(fileName) {
  const match = /\.[A-Za-z0-9]{1,10}$/.exec(String(fileName ?? ""));
  return match ? match[0].toLowerCase() : "";
}

function metadataOf(field, selectedFile, localUri) {
  return {
    field,
    localUri,
    fileName: selectedFile.fileName,
    contentType: selectedFile.contentType,
    sizeBytes: Number.isFinite(selectedFile.sizeBytes) ? selectedFile.sizeBytes : null,
  };
}

/**
 * Copia o arquivo escolhido (formato de `toSelectedFile`) para o cache do
 * rascunho e devolve os metadados de `attachments[]` (data-model.md). Com
 * `keepFileCopies` em `false`, não copia e devolve `localUri` nulo (D12).
 *
 * @throws {DraftFileCopyError}
 */
export async function copyAttachment(
  { userId, formType, field, selectedFile },
  config = DRAFT_CONFIG,
) {
  if (!config.keepFileCopies) return metadataOf(field, selectedFile, null);

  try {
    const directory = new Directory(Paths.cache, DRAFTS_DIRECTORY, userId, formType);
    directory.create({ intermediates: true, idempotent: true });

    const destination = new File(
      directory,
      `${Crypto.randomUUID()}${extensionOf(selectedFile.fileName)}`,
    );
    await new File(selectedFile.uri).copy(destination);

    return metadataOf(field, selectedFile, destination.uri);
  } catch {
    throw new DraftFileCopyError();
  }
}

/** Indica se a cópia ainda existe no aparelho. Sem cópia (`localUri` nulo): não. */
export function attachmentExists(attachment) {
  if (!attachment?.localUri) return false;

  try {
    return new File(attachment.localUri).exists;
  } catch {
    return false;
  }
}

/** Apaga a cópia de um anexo; falha ao apagar não interrompe o formulário. */
export function deleteAttachmentFile(attachment) {
  if (!attachment?.localUri) return;

  try {
    const file = new File(attachment.localUri);
    if (file.exists) file.delete();
  } catch {
    // A cópia que não pôde ser apagada sai na limpeza da pasta do usuário.
  }
}

function deleteDirectory(directory) {
  try {
    if (directory.exists) directory.delete();
  } catch {
    // A pasta que não pôde ser apagada sai na próxima limpeza.
  }
}

/** Apaga as cópias de um rascunho (pasta do usuário e do tipo). */
export async function deleteDraftFiles(userId, formType) {
  deleteDirectory(new Directory(Paths.cache, DRAFTS_DIRECTORY, userId, formType));
}

/** Apaga as cópias de todos os rascunhos do usuário, ou de todos, sem usuário. */
export async function deleteAllDraftFiles(userId) {
  const segments = userId ? [DRAFTS_DIRECTORY, userId] : [DRAFTS_DIRECTORY];
  deleteDirectory(new Directory(Paths.cache, ...segments));
}

/** Apaga as pastas de cópias dos outros usuários (troca de usuário, D5). */
export async function deleteOtherUsersDraftFiles(userId) {
  try {
    const root = new Directory(Paths.cache, DRAFTS_DIRECTORY);
    if (!root.exists) return;

    root
      .list()
      .filter((entry) => entry instanceof Directory && entry.name !== userId)
      .forEach(deleteDirectory);
  } catch {
    // A pasta que não pôde ser listada sai na limpeza do próximo logout.
  }
}
