const rawApiBaseUrl = process.env.EXPO_PUBLIC_API_BASE_URL?.trim();

export function getApiBaseUrl() {
  if (!rawApiBaseUrl) {
    throw new Error(
      "EXPO_PUBLIC_API_BASE_URL não foi configurada. Consulte o arquivo .env.example.",
    );
  }

  if (!/^https?:\/\//i.test(rawApiBaseUrl)) {
    throw new Error(
      "EXPO_PUBLIC_API_BASE_URL deve começar com http:// ou https://.",
    );
  }

  return rawApiBaseUrl.replace(/\/+$/, "");
}
