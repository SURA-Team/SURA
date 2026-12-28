import { useCallback, useEffect, useRef, useState } from "react";
import { DRAFT_CONFIG } from "../../services/drafts/draft-config";
import {
  attachmentExists,
  copyAttachment,
  deleteAttachmentFile,
  deleteDraftFiles,
} from "../../services/drafts/draft-files";
import { DRAFT_FORMAT_VERSION, isEmptyValue, isExpired } from "../../services/drafts/draft-policy";
import { deleteDraft, readDraft, writeDraft } from "../../services/drafts/draft-store";
import {
  DISCARDED,
  FILE_SAVE_FAILED_FILES,
  FILE_SAVE_FAILED_PHOTO,
  MISSING_FILE,
  MISSING_FILES_MANY,
  MISSING_FILES_ONE,
  SAVE_FAILED,
} from "./draft-messages";
import { DRAFT_FORM_TYPES, isDraftFormType } from "./draft-form-types";

// Rascunho dos formulários de cadastro (SPEC-014). Interface em
// specs/014-rascunho-de-formularios/contracts/use-form-draft.md. O gancho não
// desenha nada (D6): o formulário mostra o aviso, o selo e os avisos conforme
// os frames de cada cadastro.

// FR-020: o aviso flutuante "O rascunho anterior foi descartado." some sozinho.
export const DISCARDED_NOTICE_MS = 5000;

const EMPTY_RESULT = Object.freeze({ values: {}, files: {} });

function isEnabled(formType, userId) {
  return Boolean(userId) && DRAFT_CONFIG.enabledFormTypes.includes(formType);
}

function countFiles(attachments) {
  return attachments.length;
}

function toRestoredFile(attachment) {
  return {
    uri: attachment.localUri,
    fileName: attachment.fileName,
    contentType: attachment.contentType,
    sizeBytes: attachment.sizeBytes,
  };
}

function missingFileMessage(formType, missingCount, keptCount) {
  if (formType === DRAFT_FORM_TYPES.FILE_UPLOAD && keptCount > 0) {
    return missingCount === 1 ? MISSING_FILES_ONE : MISSING_FILES_MANY(missingCount);
  }
  return MISSING_FILE;
}

function fileSaveFailedMessage(formType) {
  return formType === DRAFT_FORM_TYPES.PROPERTY
    ? FILE_SAVE_FAILED_PHOTO
    : FILE_SAVE_FAILED_FILES;
}

/**
 * @param {{ formType: string, userId?: string | null, labelField?: string }} options
 */
export function useFormDraft({ formType, userId, labelField } = {}) {
  if (!isDraftFormType(formType)) {
    throw new Error(`Tipo de cadastro sem rascunho: ${String(formType)}`);
  }

  const enabled = isEnabled(formType, userId);

  const [status, setStatus] = useState(enabled ? "loading" : "active");
  const [offer, setOffer] = useState(null);
  const [savedBadgeVisible, setSavedBadgeVisible] = useState(false);
  const [notice, setNotice] = useState(null);

  const mountedRef = useRef(true);
  const statusRef = useRef(status);
  const offerDraftRef = useRef(null);
  const valuesRef = useRef({});
  const attachmentsRef = useRef([]);
  // Arquivos escolhidos cuja cópia falhou, por campo, para tentar de novo (D9).
  const pendingCopiesRef = useRef({});
  const storedRef = useRef(false);
  const noticeRef = useRef(null);
  const noticeTimerRef = useRef(null);

  const updateStatus = useCallback((next) => {
    statusRef.current = next;
    if (mountedRef.current) setStatus(next);
  }, []);

  const showNotice = useCallback((next) => {
    clearTimeout(noticeTimerRef.current);
    noticeTimerRef.current = null;
    noticeRef.current = next;
    if (mountedRef.current) setNotice(next);

    if (next?.kind === "discarded") {
      noticeTimerRef.current = setTimeout(() => {
        if (noticeRef.current === next) {
          noticeRef.current = null;
          if (mountedRef.current) setNotice(null);
        }
      }, DISCARDED_NOTICE_MS);
    }
  }, []);

  const clearNoticeOf = useCallback(
    (kind) => {
      if (noticeRef.current?.kind === kind) showNotice(null);
    },
    [showNotice],
  );

  const showBadge = useCallback((visible) => {
    if (mountedRef.current) setSavedBadgeVisible(visible);
  }, []);

  // Leitura ao montar (FR-006; D12: inerte sem usuário ou com o tipo desligado).
  useEffect(() => {
    mountedRef.current = true;
    if (!enabled) {
      updateStatus("active");
      return undefined;
    }

    let cancelled = false;
    updateStatus("loading");

    (async () => {
      let draft = null;
      try {
        draft = await readDraft(userId, formType);
      } catch {
        draft = null;
      }
      if (cancelled) return;

      if (draft && isExpired(draft.updatedAt)) {
        await deleteDraft(userId, formType).catch(() => {});
        await deleteDraftFiles(userId, formType).catch(() => {});
        draft = null;
      }
      if (cancelled) return;

      if (!draft) {
        updateStatus("active");
        return;
      }

      offerDraftRef.current = draft;
      storedRef.current = true;
      setOffer({
        label: draft.label ?? null,
        savedAt: draft.updatedAt,
        fileCount: countFiles(draft.attachments),
      });
      updateStatus("offer");
    })();

    return () => {
      cancelled = true;
    };
  }, [enabled, formType, userId, updateStatus]);

  useEffect(
    () => () => {
      mountedRef.current = false;
      clearTimeout(noticeTimerRef.current);
    },
    [],
  );

  const buildDraft = useCallback(() => {
    const values = valuesRef.current;
    const label = labelField && typeof values[labelField] === "string"
      ? values[labelField].trim() || null
      : null;

    return {
      version: DRAFT_FORMAT_VERSION,
      formType,
      userId,
      updatedAt: Date.now(),
      label,
      values,
      attachments: attachmentsRef.current,
    };
  }, [formType, labelField, userId]);

  // Tenta de novo as cópias que falharam antes (D9).
  const retryPendingCopies = useCallback(async () => {
    const pending = pendingCopiesRef.current;
    const fields = Object.keys(pending);
    if (fields.length === 0) return;

    for (const field of fields) {
      const copied = [];
      const failed = [];
      for (const selectedFile of pending[field]) {
        try {
          copied.push(
            await copyAttachment({ userId, formType, field, selectedFile }, DRAFT_CONFIG),
          );
        } catch {
          failed.push(selectedFile);
        }
      }
      attachmentsRef.current = [...attachmentsRef.current, ...copied];
      if (failed.length > 0) {
        pendingCopiesRef.current = { ...pendingCopiesRef.current, [field]: failed };
      } else {
        const { [field]: _removed, ...rest } = pendingCopiesRef.current;
        pendingCopiesRef.current = rest;
      }
    }
  }, [formType, userId]);

  /**
   * Grava o rascunho com o que está em memória. Liga o selo se a gravação der
   * certo, salvo quando `keepBadgeOff` (envio de arquivo restaurado sem algum
   * arquivo, FR-018).
   */
  const persist = useCallback(
    async ({ keepBadgeOff = false } = {}) => {
      const hasContent =
        Object.keys(valuesRef.current).length > 0 || attachmentsRef.current.length > 0;

      if (!hasContent) {
        if (storedRef.current) {
          storedRef.current = false;
          await deleteDraft(userId, formType).catch(() => {});
        }
        showBadge(false);
        // Só o arquivo foi escolhido, e a cópia dele falhou (FR-019).
        if (Object.keys(pendingCopiesRef.current).length > 0) {
          showNotice({ kind: "fileSaveFailed", message: fileSaveFailedMessage(formType) });
        } else {
          clearNoticeOf("fileSaveFailed");
        }
        return;
      }

      try {
        await writeDraft(buildDraft());
      } catch {
        // D9: os valores continuam em memória, e a próxima saída de campo
        // tenta de novo.
        showBadge(false);
        showNotice({ kind: "saveFailed", message: SAVE_FAILED });
        return;
      }

      storedRef.current = true;
      if (!keepBadgeOff) showBadge(true);

      if (Object.keys(pendingCopiesRef.current).length > 0) {
        if (noticeRef.current?.kind !== "fileSaveFailed") {
          showNotice({ kind: "fileSaveFailed", message: fileSaveFailedMessage(formType) });
        }
      } else {
        clearNoticeOf("fileSaveFailed");
      }
      clearNoticeOf("saveFailed");
    },
    [buildDraft, clearNoticeOf, formType, showBadge, showNotice, userId],
  );

  // FR-007, D7: com o aviso aberto, a primeira mudança com valor descarta o
  // rascunho anterior e as cópias dele.
  const discardOffer = useCallback(() => {
    offerDraftRef.current = null;
    storedRef.current = false;
    setOffer(null);
    updateStatus("active");
    showNotice({ kind: "discarded", message: DISCARDED });
    deleteDraft(userId, formType).catch(() => {});
    deleteDraftFiles(userId, formType).catch(() => {});
  }, [formType, showNotice, updateStatus, userId]);

  const fieldChanged = useCallback(
    (field, value) => {
      if (!enabled) return;
      if (statusRef.current === "offer" && !isEmptyValue(value)) discardOffer();
    },
    [discardOffer, enabled],
  );

  const fieldLeft = useCallback(
    (field, value) => {
      if (!enabled || statusRef.current !== "active") return undefined;

      if (isEmptyValue(value)) {
        if (!(field in valuesRef.current)) return undefined;
        const { [field]: _removed, ...rest } = valuesRef.current;
        valuesRef.current = rest;
      } else {
        // FR-014: guardado como está, sem validação.
        valuesRef.current = { ...valuesRef.current, [field]: value };
      }

      return (async () => {
        await retryPendingCopies();
        await persist();
      })();
    },
    [enabled, persist, retryPendingCopies],
  );

  const attachFiles = useCallback(
    async (field, files) => {
      if (!enabled) return;
      const selected = Array.isArray(files) ? files : [];

      if (statusRef.current === "offer") {
        if (selected.length === 0) return;
        discardOffer();
      }
      if (statusRef.current !== "active") return;

      // Troca as cópias anteriores do mesmo campo. O arquivo que já é a cópia
      // do rascunho (por exemplo, o restaurado por `accept`) é reaproveitado.
      const previous = attachmentsRef.current.filter((attachment) => attachment.field === field);
      const selectedUris = new Set(selected.map((selectedFile) => selectedFile.uri));
      const reused = previous.filter(
        (attachment) => attachment.localUri && selectedUris.has(attachment.localUri),
      );
      previous
        .filter((attachment) => !reused.includes(attachment))
        .forEach(deleteAttachmentFile);
      attachmentsRef.current = attachmentsRef.current.filter(
        (attachment) => attachment.field !== field,
      );
      const { [field]: _previous, ...otherPending } = pendingCopiesRef.current;
      pendingCopiesRef.current = otherPending;

      if (selected.length > 0) clearNoticeOf("missingFile");

      const reusedUris = new Set(reused.map((attachment) => attachment.localUri));
      const copied = [...reused];
      const failed = [];
      for (const selectedFile of selected) {
        if (reusedUris.has(selectedFile.uri)) continue;
        try {
          copied.push(
            await copyAttachment({ userId, formType, field, selectedFile }, DRAFT_CONFIG),
          );
        } catch {
          failed.push(selectedFile);
        }
      }

      attachmentsRef.current = [...attachmentsRef.current, ...copied];
      if (failed.length > 0) {
        pendingCopiesRef.current = { ...pendingCopiesRef.current, [field]: failed };
      }

      await persist();
    },
    [clearNoticeOf, discardOffer, enabled, formType, persist, userId],
  );

  const accept = useCallback(async () => {
    const draft = offerDraftRef.current;
    if (!enabled || statusRef.current !== "offer" || !draft) return EMPTY_RESULT;

    const kept = [];
    const missing = [];
    for (const attachment of draft.attachments) {
      (attachmentExists(attachment) ? kept : missing).push(attachment);
    }

    offerDraftRef.current = null;
    valuesRef.current = { ...draft.values };
    attachmentsRef.current = kept;
    setOffer(null);
    updateStatus("active");

    const files = {};
    kept.forEach((attachment) => {
      files[attachment.field] = [...(files[attachment.field] ?? []), toRestoredFile(attachment)];
    });

    // D11: o selo liga ao restaurar, salvo no envio de arquivo em que sumiu
    // algum arquivo, em que liga só na próxima gravação (FR-018, DEC-103 q2).
    const badgeOffUntilNextSave =
      formType === DRAFT_FORM_TYPES.FILE_UPLOAD && missing.length > 0;

    if (missing.length > 0) {
      showNotice({
        kind: "missingFile",
        message: missingFileMessage(formType, missing.length, kept.length),
        count: missing.length,
      });
      // Tira do rascunho as cópias que sumiram (D8).
      await persist({ keepBadgeOff: badgeOffUntilNextSave });
    }
    showBadge(!badgeOffUntilNextSave);

    return { values: { ...draft.values }, files };
  }, [enabled, formType, persist, showBadge, showNotice, updateStatus]);

  const clearAfterSuccess = useCallback(async () => {
    if (!enabled) return;
    valuesRef.current = {};
    attachmentsRef.current = [];
    pendingCopiesRef.current = {};
    storedRef.current = false;
    showBadge(false);
    await deleteDraft(userId, formType).catch(() => {});
    await deleteDraftFiles(userId, formType).catch(() => {});
  }, [enabled, formType, showBadge, userId]);

  // FR-008: "Cancelar" mantém o rascunho; nada é apagado.
  const cancel = useCallback(() => {}, []);

  const dismissNotice = useCallback(() => showNotice(null), [showNotice]);

  return {
    status,
    offerLabel: offer?.label ?? null,
    offerSavedAt: offer?.savedAt ?? null,
    offerFileCount: offer?.fileCount ?? 0,
    savedBadgeVisible,
    notice,
    dismissNotice,
    accept,
    fieldChanged,
    fieldLeft,
    attachFiles,
    clearAfterSuccess,
    cancel,
  };
}
