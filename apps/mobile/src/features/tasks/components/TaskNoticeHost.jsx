import { useEffect, useState } from "react";
import { FloatingNotice } from "@/features/chat/components/ChatParts";
import { clearTaskNotice, currentTaskNotice, subscribeTaskNotice } from "../task-notice";

/**
 * Mostra o aviso flutuante da criação de tarefa por cima da navegação, com o
 * mesmo componente do Chat (cenário 1.5).
 */
export default function TaskNoticeHost() {
  const [message, setMessage] = useState(currentTaskNotice);

  useEffect(() => subscribeTaskNotice(setMessage), []);

  return <FloatingNotice message={message} onHide={clearTaskNotice} />;
}
