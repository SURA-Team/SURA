import { useMemo } from "react";
import useAuth from "@/hooks/useAuth";

/**
 * Contexto do usuário passado ao Serviço de Arquivos. Só o mock o usa; na API o
 * servidor obtém o usuário do access token.
 */
export default function useFileServiceContext() {
  const { user } = useAuth();
  const roles = user?.roles;
  const userId = user?.id;

  return useMemo(() => ({ roles, userId }), [roles, userId]);
}
