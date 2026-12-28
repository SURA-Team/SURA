import { logout, refreshSession } from "./auth-service";

// Encerra no servidor a sessão que o aparelho acabou de apagar (FEAT-AUTH-004),
// para que o refresh token não continue válido depois do "Sair". Com o access
// token vencido, renova uma vez só para obter um token aceito pelo logout, sem
// gravar nada no aparelho. Falhas são ignoradas: o logout local já aconteceu.
//
// Chama `refreshSession` direto, e não `renewSession`, porque a renovação
// comum grava a sessão no aparelho; a retomada em andamento já foi descartada.
export async function revokeServerSession({ accessToken, refreshToken } = {}) {
  if (accessToken) {
    try {
      await logout({ accessToken });
      return;
    } catch (error) {
      if (error?.status !== 401) return;
    }
  }

  if (!refreshToken) return;

  try {
    const renewed = await refreshSession({ refreshToken });
    await logout({ accessToken: renewed.accessToken });
  } catch {
    // Sem conexão ou sessão já encerrada no servidor: nada mais a fazer.
  }
}
