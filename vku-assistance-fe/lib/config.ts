export const API_URL = (process.env.NEXT_PUBLIC_API_URL ?? "").replace(/\/$/, "");

/** When no backend URL is set, chat + history are simulated in the browser (UI development). */
export const API_MOCK = !API_URL || process.env.NEXT_PUBLIC_API_MOCK === "true";

export const COGNITO = {
  region: process.env.NEXT_PUBLIC_COGNITO_REGION ?? "ap-southeast-1",
  userPoolId: process.env.NEXT_PUBLIC_COGNITO_USER_POOL_ID ?? "",
  clientId: process.env.NEXT_PUBLIC_COGNITO_CLIENT_ID ?? "",
};

/** When Cognito is not configured, auth is mocked in the browser (local dev only). */
export const AUTH_MOCK = !COGNITO.userPoolId || !COGNITO.clientId;
