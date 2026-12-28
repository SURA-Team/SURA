import * as LocalAuthentication from "expo-local-authentication";
import { Platform } from "react-native";
import { isOnline } from "../network/network-service";
import { clearSession, restoreSession } from "../storage/token-storage";
import { markSessionStarted } from "./session-activity";
import { renewSession } from "./session-renewal";

// Textos da seção 6 de "Conteúdo e Mensagens" (docs-sura).
export const RESUME_MESSAGES = Object.freeze({
  UNLOCK_PROMPT: "Desbloqueie o aparelho para continuar no SURA.",
  RENEWING: "Retomando seu acesso...",
  LOGIN_REQUIRED: "Entre com seu e-mail e sua senha para continuar.",
  OFFLINE_TITLE: "Sem conexão",
  OFFLINE_MESSAGE: "Conecte-se à internet para continuar.",
  OFFLINE_ACTION: "Tentar novamente",
  CONNECTION_LOST_MESSAGE:
    "Não foi possível retomar seu acesso. Conecte-se à internet e entre novamente.",
  CONNECTION_LOST_ACTION: "Ir para o login",
});

// Resultado de uma tentativa de retomada (estados 4.x da especificação de UX).
export const RESUME_OUTCOMES = Object.freeze({
  RESUMED: "resumed", // 4.7
  OFFLINE: "offline", // 4.4: o token não foi enviado
  CONNECTION_LOST: "connection-lost", // 4.6: enviado, sem resposta
  LOGIN_REQUIRED: "login-required", // 4.3 e 4.8
});

// O que a interface mostra durante a retomada.
export const RESUME_STATUS = Object.freeze({
  UNLOCKING: "unlocking",
  RENEWING: "renewing",
  OFFLINE: "offline",
  CONNECTION_LOST: "connection-lost",
});

const NETWORK_FAILURE_CODES = new Set(["NETWORK_ERROR", "REQUEST_TIMEOUT"]);

async function isLocalAuthenticationAvailable() {
  try {
    // NONE = sem biometria nem PIN. Aparelho só com PIN retorna SECRET.
    const level = await LocalAuthentication.getEnrolledLevelAsync();
    return level !== LocalAuthentication.SecurityLevel.NONE;
  } catch {
    return false;
  }
}

async function unlockDevice() {
  try {
    // Aceita o PIN do aparelho como alternativa à biometria.
    const result = await LocalAuthentication.authenticateAsync({
      promptMessage: RESUME_MESSAGES.UNLOCK_PROMPT,
    });
    return result.success === true;
  } catch {
    return false;
  }
}

/**
 * Tenta retomar o acesso com o refresh token guardado (TASK-AUTH-019).
 * Com `requireUnlock`, o token só é enviado depois do desbloqueio local.
 * Se a renovação falhar, apaga os tokens (o identificador fica). Quando o
 * servidor recusa a renovação, sem ser falha de rede, devolve também
 * `sessionEnded: true`: a sessão terminou, e os rascunhos dos formulários são
 * apagados (SPEC-014, D5).
 */
export async function attemptSessionResume({
  requireUnlock = true,
  onRenewalStart,
} = {}) {
  const storedSession = await restoreSession();
  if (!storedSession?.refreshToken) {
    return { outcome: RESUME_OUTCOMES.LOGIN_REQUIRED };
  }

  if (requireUnlock) {
    // A web não tem desbloqueio local.
    if (Platform.OS === "web" || !(await isLocalAuthenticationAvailable())) {
      return { outcome: RESUME_OUTCOMES.LOGIN_REQUIRED };
    }

    if (!(await unlockDevice())) {
      return { outcome: RESUME_OUTCOMES.LOGIN_REQUIRED };
    }
  }

  if (!(await isOnline({ refreshToken: storedSession.refreshToken }))) {
    return { outcome: RESUME_OUTCOMES.OFFLINE };
  }

  onRenewalStart?.();

  try {
    const session = await renewSession();
    if (requireUnlock) markSessionStarted();
    return { outcome: RESUME_OUTCOMES.RESUMED, session };
  } catch (error) {
    await clearSession().catch(() => {});

    if (NETWORK_FAILURE_CODES.has(error?.code)) {
      return { outcome: RESUME_OUTCOMES.CONNECTION_LOST };
    }
    return { outcome: RESUME_OUTCOMES.LOGIN_REQUIRED, sessionEnded: true };
  }
}
