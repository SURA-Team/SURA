import { useMemo } from "react";
import useAuth from "@/hooks/useAuth";

/**
 * Contexto de quem pergunta, segundo argumento das operações do Serviço de
 * Usuários. No backend real ele sai do token.
 */
export default function useServiceContext() {
  const { user } = useAuth();
  const roles = user?.roles;
  const userId = user?.id;

  return useMemo(() => ({ roles, userId }), [roles, userId]);
}
