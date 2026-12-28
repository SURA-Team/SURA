import { useContext, useEffect, useState } from "react";
import { SafeAreaInsetsContext } from "react-native-safe-area-context";
import { FloatingNotice } from "@/features/chat/components/ChatParts";
import {
  clearTaskNotice,
  currentTaskNoticeDetails,
  runTaskNoticeAction,
  subscribeTaskNotice,
} from "../task-notice";

/**
 * Mostra o aviso flutuante das tarefas por cima da navegação, com o mesmo
 * componente do Chat: o da criação (SPEC-035, cenário 1.5) e o da conclusão, com
 * "Desfazer" (SPEC-036, TAR 36.10).
 */
export default function TaskNoticeHost() {
  const [notice, setNotice] = useState(currentTaskNoticeDetails);
  const insets = useContext(SafeAreaInsetsContext);

  useEffect(() => subscribeTaskNotice(setNotice), []);

  if (!notice) return null;

  const { id, message, action, tone, bottom, isProminent } = notice;

  return (
    <FloatingNotice
      action={action && { label: action.label, onPress: () => runTaskNoticeAction(notice) }}
      bottom={bottom === undefined ? undefined : bottom + (insets?.bottom ?? 0)}
      isProminent={isProminent}
      // Um aviso novo, mesmo com o texto igual, recomeça o tempo na tela.
      key={id}
      message={message}
      onHide={clearTaskNotice}
      tone={tone}
    />
  );
}
