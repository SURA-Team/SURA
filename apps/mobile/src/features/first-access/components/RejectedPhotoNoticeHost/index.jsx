import { useCallback, useEffect, useRef, useState } from "react";
import { AppState } from "react-native";
import RejectedPhotoNotice from "@/features/first-access/components/RejectedPhotoNotice";
import { shouldShowRejectedPhotoNotice } from "@/features/first-access/rejected-photo-notice";
import useAuth from "@/hooks/useAuth";
import { ACCESS_STAGE, takeOpeningProfile } from "@/services/auth/access-stage";
import { getMyProfile } from "@/services/users/users-service";

/**
 * Confere a foto de perfil e abre o aviso do USR 17.21 uma vez por foto
 * recusada (SPEC-017, US6, FR-010): na abertura, com o perfil já lido pela
 * etapa do acesso, e quando o app volta ao primeiro plano. Só com o acesso
 * liberado; sem perfil ou com o Serviço de Usuários fora, nada aparece.
 */
export default function RejectedPhotoNoticeHost() {
  const { accessStage, isAuthenticated, user } = useAuth();
  const [profile, setProfile] = useState(null);
  const isEnabled = isAuthenticated && accessStage === ACCESS_STAGE.READY;
  const userId = user?.id;
  const email = user?.email;
  // Uma conferência por vez, e nenhuma com o aviso aberto: a escolha de foto
  // tira o app do primeiro plano, e a volta não deve reabrir o aviso.
  const isBusyRef = useRef(false);

  // Devolve o perfil quando o aviso deve abrir; `null` nos demais casos.
  const check = useCallback(
    async (known) => {
      if (isBusyRef.current) return null;
      isBusyRef.current = true;
      try {
        const current =
          known && known.id === userId ? known : await getMyProfile({ userId, email });
        if (await shouldShowRejectedPhotoNotice(current)) return current;
      } catch {
        // A conferência volta na próxima ida ao primeiro plano.
      }
      isBusyRef.current = false;
      return null;
    },
    [email, userId],
  );

  useEffect(() => {
    if (!isEnabled) {
      isBusyRef.current = false;
      return undefined;
    }

    const showIfNeeded = (found) => {
      if (found) setProfile(found);
    };
    check(takeOpeningProfile()).then(showIfNeeded);
    const subscription = AppState.addEventListener("change", (state) => {
      if (state === "active") check().then(showIfNeeded);
    });
    return () => subscription.remove();
  }, [check, isEnabled]);

  const close = useCallback(() => {
    setProfile(null);
    isBusyRef.current = false;
  }, []);

  // O aviso de outra conta, ou com o acesso bloqueado, não aparece.
  const shown = isEnabled && profile?.id === userId ? profile : null;

  return (
    <RejectedPhotoNotice
      key={shown?.photoFileId ?? "sem-aviso"}
      onClose={close}
      profile={shown}
      visible={Boolean(shown)}
    />
  );
}
