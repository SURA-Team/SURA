import { useEffect, useState } from "react";
import {
  FILE_STATUS,
  FILE_VERIFICATION_DEADLINE_MS,
  getFile,
} from "@/services/files/files-service";

// Intervalo entre consultas da situação. A frequência ainda não foi definida
// (pendência da especificação de UX/UI de Arquivos, seção 5.4).
export const FILE_STATUS_POLL_MS = 5000;
// Margem além do prazo do ADR-023 para o servidor registrar a remoção.
const POLL_GRACE_MS = 60 * 1000;

/**
 * Acompanha a situação de um arquivo recém-enviado, consultando `getFile`
 * enquanto ele estiver em verificação. Nada é dado como liberado sem o
 * servidor informar `released`; uma falha na consulta mantém a última situação
 * conhecida e só adia a próxima.
 *
 * A consulta para quando a tela sai: o aviso fora dela ainda não foi definido.
 * Ela também para depois do prazo do ADR-023 e da margem; se a situação ainda
 * não tiver sido confirmada, `isUnconfirmed` passa a `true`.
 *
 * @returns {{ status: string, isUnconfirmed: boolean } | null}
 */
export default function useFileVerification(fileId, context) {
  // Guardada junto do arquivo a que se refere: um envio novo começa em
  // verificação sem precisar zerar o estado.
  const [checked, setChecked] = useState({
    fileId: null,
    status: null,
    isUnconfirmed: false,
  });

  useEffect(() => {
    if (!fileId) return undefined;

    let isActive = true;
    let timeoutId = null;
    let lastStatus = FILE_STATUS.QUARANTINED;
    const startedAt = Date.now();

    async function check() {
      try {
        lastStatus = (await getFile(fileId, context)).status;
      } catch {
        // Mantém a última situação; tenta de novo na próxima rodada.
      }
      if (!isActive) return;

      const isSettled = lastStatus !== FILE_STATUS.QUARANTINED;
      const withinDeadline =
        Date.now() - startedAt < FILE_VERIFICATION_DEADLINE_MS + POLL_GRACE_MS;

      setChecked({
        fileId,
        status: lastStatus,
        isUnconfirmed: !isSettled && !withinDeadline,
      });
      if (!isSettled && withinDeadline) {
        timeoutId = setTimeout(check, FILE_STATUS_POLL_MS);
      }
    }

    timeoutId = setTimeout(check, FILE_STATUS_POLL_MS);

    return () => {
      isActive = false;
      clearTimeout(timeoutId);
    };
  }, [context, fileId]);

  if (!fileId) return null;
  return checked.fileId === fileId
    ? { status: checked.status, isUnconfirmed: checked.isUnconfirmed }
    : { status: FILE_STATUS.QUARANTINED, isUnconfirmed: false };
}
