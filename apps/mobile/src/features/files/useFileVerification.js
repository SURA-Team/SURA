import { useEffect, useRef, useState } from "react";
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
// Respostas que não mudam com uma nova consulta: a tela para de consultar.
const FINAL_ERROR_CODES = new Set(["FILE_NOT_FOUND", "FORBIDDEN", "SESSION_ENDED"]);

/**
 * Acompanha a situação de um arquivo recém-enviado, consultando `getFile`
 * enquanto ele estiver em verificação. Nada é dado como liberado sem o
 * servidor informar `released`; uma falha na consulta mantém a última situação
 * conhecida e só adia a próxima.
 *
 * A consulta para quando a tela sai: o aviso fora dela ainda não foi definido.
 * Ela também para depois do prazo do ADR-023 e da margem, ou diante de uma
 * resposta que não muda (arquivo não encontrado, sem permissão, sessão
 * encerrada); se a situação não tiver sido confirmada, `isUnconfirmed` passa a
 * `true`.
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

  // Andamento da consulta do arquivo atual. Se o efeito recomeçar (o contexto
  // muda quando a sessão é atualizada), o prazo continua contando do envio, a
  // última situação é mantida e uma consulta encerrada não volta.
  const progressRef = useRef({ fileId: null });

  useEffect(() => {
    if (!fileId) return undefined;

    if (progressRef.current.fileId !== fileId) {
      progressRef.current = {
        fileId,
        startedAt: Date.now(),
        status: FILE_STATUS.QUARANTINED,
        isDone: false,
      };
    }
    const progress = progressRef.current;
    if (progress.isDone) return undefined;

    let isActive = true;
    let timeoutId = null;

    async function check() {
      let hasFinalError = false;
      try {
        progress.status = (await getFile(fileId, context)).status;
      } catch (error) {
        // Mantém a última situação; tenta de novo na próxima rodada, salvo
        // quando a resposta não vai mudar.
        hasFinalError = FINAL_ERROR_CODES.has(error?.code);
      }
      if (!isActive) return;

      const isSettled = progress.status !== FILE_STATUS.QUARANTINED;
      const withinDeadline =
        !hasFinalError &&
        Date.now() - progress.startedAt < FILE_VERIFICATION_DEADLINE_MS + POLL_GRACE_MS;
      progress.isDone = isSettled || !withinDeadline;

      setChecked({
        fileId,
        status: progress.status,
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
