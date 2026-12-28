import { useMemo } from "react";
import useAuth from "@/hooks/useAuth";

/**
 * Contexto do usuário passado ao Serviço de Arquivos. Só o mock o usa; na API o
 * servidor obtém o usuário do access token.
 */
export default function useFileServiceContext() {
  const { user } = useAuth();
  const userId = user?.id;
  // Pelo conteúdo, e não pela identidade do array: a atualização da sessão
  // traz um array novo com os mesmos papéis, e as telas não devem recarregar.
  const rolesKey = (user?.roles ?? []).join(",");

  return useMemo(
    () => ({ roles: rolesKey ? rolesKey.split(",") : [], userId }),
    [rolesKey, userId],
  );
}
