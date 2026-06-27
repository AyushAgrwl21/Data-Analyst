/**
 * Typed environment configuration.
 *
 * All Vite env vars must be prefixed with VITE_.
 * Values are read once at module load and exported as a frozen singleton.
 */

export type AppEnvironment = "development" | "production";

export interface EnvConfig {
  apiBaseUrl: string;
  appName: string;
  environment: AppEnvironment;
  apiTimeoutMs: number;
}

function parseTimeout(value: string | undefined, fallback: number): number {
  if (value === undefined || value.trim() === "") {
    return fallback;
  }

  const parsed = Number(value);
  if (Number.isNaN(parsed) || parsed <= 0) {
    console.warn(
      `[env] Invalid VITE_API_TIMEOUT_MS="${value}", using fallback ${fallback}.`,
    );
    return fallback;
  }

  return parsed;
}

function loadEnvConfig(): EnvConfig {
  return {
    apiBaseUrl: import.meta.env.VITE_API_URL ?? "/api",
    appName: import.meta.env.VITE_APP_NAME ?? "Agentic Data Analyst",
    environment: import.meta.env.PROD ? "production" : "development",
    apiTimeoutMs: parseTimeout(import.meta.env.VITE_API_TIMEOUT_MS, 120_000),
  };
}

export const env: EnvConfig = Object.freeze(loadEnvConfig());
