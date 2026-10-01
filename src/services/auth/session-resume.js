import * as LocalAuthentication from "expo-local-authentication";
import * as Network from "expo-network";
import { Platform } from "react-native";
import { clearSession, restoreSession } from "../storage/token-storage";
import { markSessionStarted } from "./session-activity";
import { renewSession } from "./session-renewal";

// Textos da seção 6 de "Conteúdo e Mensagens — Recuperação e Política de Senha"
// (docs-sura), usados pelos estados 4.1 a 4.8 da Especificação de UX/UI —
// Retomada de Acesso.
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

export const RESUME_OUTCOMES = Object.freeze({
  // Acesso restabelecido (4.7).
  RESUMED: "resumed",
  // Sem conexão antes do envio (4.4): o refresh token não saiu do aparelho.
  OFFLINE: "offline",
  // O refresh token foi enviado e a resposta não chegou (4.6).
  CONNECTION_LOST: "connection-lost",
  // Login por e-mail e senha (4.3 e 4.8).
  LOGIN_REQUIRED: "login-required",
});

// O que a interface mostra durante a retomada.
export const RESUME_STATUS = Object.freeze({
  // A solicitação nativa de biometria ou PIN está aberta (4.2).
  UNLOCKING: "unlocking",
  RENEWING: "renewing",
  OFFLINE: "offline",
  CONNECTION_LOST: "connection-lost",
});

const NETWORK_FAILURE_CODES = new Set(["NETWORK_ERROR", "REQUEST_TIMEOUT"]);

async function isLocalAuthenticationAvailable() {
  try {
    // `SECRET` cobre o aparelho só com PIN, padrão ou senha; `NONE` é o
    // aparelho sem biometria nem PIN (4.3).
    const level = await LocalAuthentication.getEnrolledLevelAsync();
    return level !== LocalAuthentication.SecurityLevel.NONE;
  } catch {
    return false;
  }
}

async function unlockDevice() {
  try {
    // `disableDeviceFallback` fica desligado: o PIN do aparelho é alternativa à
    // biometria.
    const result = await LocalAuthentication.authenticateAsync({
      promptMessage: RESUME_MESSAGES.UNLOCK_PROMPT,
    });
    return result.success === true;
  } catch {
    return false;
  }
}

async function isOnline() {
  try {
    const state = await Network.getNetworkStateAsync();
    return state.isConnected !== false && state.isInternetReachable !== false;
  } catch {
    // Sem como verificar, a renovação segue; uma falha de rede depois do envio
    // cai no estado 4.6.
    return true;
  }
}

/**
 * Uma tentativa de retomar o acesso com o refresh token guardado.
 *
 * Com `requireUnlock`, nada é enviado antes de o desbloqueio local terminar com
 * sucesso (TASK-AUTH-019, critérios 4 a 6). Sem ele, a renovação acontece
 * direto, para a sessão ainda ativa (decisão 1 do plano).
 *
 * Desbloqueio recusado ou indisponível mantém os tokens guardados: eles não
 * saíram do aparelho e a próxima abertura volta a pedir o desbloqueio. Uma
 * renovação recusada ou sem resposta apaga os tokens, mas não o identificador
 * de dispositivo.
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
    // A versão web está fora da TASK-AUTH-019 e não tem desbloqueio local.
    if (Platform.OS === "web" || !(await isLocalAuthenticationAvailable())) {
      return { outcome: RESUME_OUTCOMES.LOGIN_REQUIRED };
    }

    if (!(await unlockDevice())) {
      return { outcome: RESUME_OUTCOMES.LOGIN_REQUIRED };
    }
  }

  if (!(await isOnline())) {
    return { outcome: RESUME_OUTCOMES.OFFLINE };
  }

  onRenewalStart?.();

  try {
    const session = await renewSession();
    if (requireUnlock) markSessionStarted();
    return { outcome: RESUME_OUTCOMES.RESUMED, session };
  } catch (error) {
    await clearSession().catch(() => {});

    return {
      outcome: NETWORK_FAILURE_CODES.has(error?.code)
        ? RESUME_OUTCOMES.CONNECTION_LOST
        : RESUME_OUTCOMES.LOGIN_REQUIRED,
    };
  }
}
