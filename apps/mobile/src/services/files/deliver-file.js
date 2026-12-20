import { File, Paths } from "expo-file-system";
import * as Sharing from "expo-sharing";
import { safeFileName } from "./safe-file-name";

// Entrega ao usuário um arquivo recebido no corpo de uma resposta (ADR-018), no
// Android e no iOS: grava os bytes no cache do app e abre a folha de
// compartilhamento, onde a pessoa escolhe salvar em Arquivos, abrir no Excel ou
// enviar. Na web, `deliver-file.web.js`.
//
// Nada aqui navega até a rota da API: o arquivo já está em memória, baixado com
// o cabeçalho `Authorization`, e nenhum token vai para uma URL.

export class FileDeliveryUnavailableError extends Error {
  constructor() {
    super("Este aparelho não permite salvar ou compartilhar arquivos.");
    this.name = "FileDeliveryUnavailableError";
  }
}

/**
 * `bytes` é um `Uint8Array`, gravado sem conversão (o BOM do CSV é preservado).
 * `uti` é o tipo do iOS; `mimeType`, o do Android.
 */
export async function deliverFile({ bytes, fileName, mimeType, uti, dialogTitle }) {
  if (!(await Sharing.isAvailableAsync())) {
    throw new FileDeliveryUnavailableError();
  }

  const file = new File(Paths.cache, safeFileName(fileName));
  if (file.exists) file.delete();
  file.create();
  await file.write(bytes);

  await Sharing.shareAsync(file.uri, { mimeType, UTI: uti, dialogTitle });

  return { fileName: file.name };
}
