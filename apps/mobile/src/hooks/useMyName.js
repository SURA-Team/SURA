import { useEffect, useSyncExternalStore } from "react";
import useAuth from "./useAuth";
import { myNameOf, requestMyName, subscribeToMyName } from "../services/users/my-name";

/** O nome de quem entrou, ou `null` sem ele; a tela decide o que mostrar no lugar. */
export default function useMyName() {
  const { user } = useAuth();
  const userId = user?.id;
  const email = user?.email;
  const readName = () => myNameOf(userId);

  useEffect(() => {
    requestMyName({ userId, email });
  }, [email, userId]);

  return useSyncExternalStore(subscribeToMyName, readName, readName);
}
