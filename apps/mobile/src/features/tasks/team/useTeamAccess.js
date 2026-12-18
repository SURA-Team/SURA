import { useCallback, useEffect, useRef, useState } from "react";
import { getTeamAccess } from "@/services/tasks/tasks-service";

/**
 * Se quem usa o aplicativo é gestor de alguma equipe (`getTeamAccess`, SPEC-038), para
 * mostrar o que é só do gestor, como o filtro "Minhas / Equipe" da busca (SPEC-039, D11).
 *
 * Começa em `false` e continua assim se a consulta falha: sem saber, nada do gestor
 * aparece. É só apresentação: quem decide é o servidor, a cada pedido. Quando ele recusa
 * com `TASK_TEAM_NOT_MANAGER`, quem usa chama `revoke`.
 *
 * @param {boolean} enabled `false` enquanto não se sabe se há permissão ou conexão.
 * @returns {{ isManager: boolean, revoke: () => void }}
 */
export default function useTeamAccess({ context, enabled }) {
  const [isManager, setManager] = useState(false);
  // A renovação do token traz o mesmo contexto noutra referência: não é outra pessoa.
  const contextRef = useRef(context);
  useEffect(() => {
    contextRef.current = context;
  }, [context]);
  const { userId } = context;

  useEffect(() => {
    if (!enabled) return undefined;
    let active = true;
    getTeamAccess(contextRef.current)
      .then((access) => {
        if (active) setManager(access.isManager);
      })
      .catch(() => {});

    return () => {
      active = false;
    };
  }, [enabled, userId]);

  const revoke = useCallback(() => setManager(false), []);

  return { isManager, revoke };
}
