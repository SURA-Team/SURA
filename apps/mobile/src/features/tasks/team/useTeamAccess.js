import { useEffect, useMemo, useRef, useState } from "react";
import { getTeamAccess } from "@/services/tasks/tasks-service";

// A última resposta de cada pessoa, só em memória: o menu é montado de novo em cada
// módulo, e a entrada não some enquanto a resposta nova não chega.
const lastAnswers = new Map();

/** Esquece as respostas guardadas; só para os testes. */
export function resetTeamAccess() {
  lastAnswers.clear();
}

/**
 * Se a pessoa é gestor de alguma equipe, para a entrada "Painel da equipe" do menu
 * (SPEC-038, TAR 38.07; D7 e D11 do plano). `getTeamAccess` é pedido cada vez que o
 * menu abre, porque ser gestor vem da estrutura e muda sem aviso (cenário 1.6). Uma
 * falha, como sem conexão, mantém a última resposta da pessoa; sem nenhuma, a entrada
 * não aparece. A recusa do painel continua no servidor.
 *
 * @param {{ user?: { id?: string, roles?: string[] } | null, isVisible?: boolean,
 *   enabled?: boolean }} options `enabled` é `false` sem `tasks.tasks.read`.
 * @returns {boolean} se a entrada aparece.
 */
export default function useTeamAccess({ user, isVisible = false, enabled = true } = {}) {
  const userId = user?.id;
  const roles = user?.roles;
  const context = useMemo(() => ({ userId, roles }), [userId, roles]);
  const contextRef = useRef(context);
  useEffect(() => {
    contextRef.current = context;
  }, [context]);
  const [answer, setAnswer] = useState(null);

  useEffect(() => {
    if (!isVisible || !enabled || !userId) return undefined;
    let isCurrent = true;
    getTeamAccess(contextRef.current)
      .then((result) => {
        const isManager = result?.isManager === true;
        lastAnswers.set(userId, isManager);
        if (isCurrent) setAnswer({ userId, isManager });
      })
      .catch(() => {
        // Fica a última resposta; a próxima abertura do menu tenta de novo.
      });
    return () => {
      isCurrent = false;
    };
  }, [isVisible, enabled, userId]);

  if (!enabled || !userId) return false;
  if (answer?.userId === userId) return answer.isManager;
  return lastAnswers.get(userId) === true;
}
