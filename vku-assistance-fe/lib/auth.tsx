"use client";

import { Amplify } from "aws-amplify";
import {
  confirmSignUp,
  fetchAuthSession,
  fetchUserAttributes,
  getCurrentUser,
  resendSignUpCode,
  signIn,
  signOut,
  signUp,
} from "aws-amplify/auth";
import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { AUTH_MOCK, COGNITO } from "./config";

if (!AUTH_MOCK) {
  Amplify.configure({
    Auth: {
      Cognito: {
        userPoolId: COGNITO.userPoolId,
        userPoolClientId: COGNITO.clientId,
        loginWith: { email: true },
        signUpVerificationMethod: "code",
      },
    },
  });
}

export type AuthUser = { email: string; name?: string };
export type NextStep = "done" | "confirm";

type AuthContextValue = {
  user: AuthUser | null;
  loading: boolean;
  mock: boolean;
  login: (email: string, password: string) => Promise<NextStep>;
  register: (name: string, email: string, password: string) => Promise<NextStep>;
  confirm: (email: string, code: string) => Promise<void>;
  resendCode: (email: string) => Promise<void>;
  logout: () => Promise<void>;
  /** Cognito access token for the backend, or null in mock mode. */
  getToken: () => Promise<string | null>;
};

const AuthContext = createContext<AuthContextValue | null>(null);
const MOCK_KEY = "vku-mock-user";

async function loadCognitoUser(): Promise<AuthUser | null> {
  try {
    await getCurrentUser();
    const attrs = await fetchUserAttributes();
    return { email: attrs.email ?? "", name: attrs.name };
  } catch {
    return null;
  }
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    (async () => {
      let u: AuthUser | null = null;
      if (AUTH_MOCK) {
        const raw = localStorage.getItem(MOCK_KEY);
        u = raw ? (JSON.parse(raw) as AuthUser) : null;
      } else {
        u = await loadCognitoUser();
      }
      if (active) {
        setUser(u);
        setLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, []);

  const login = useCallback(async (email: string, password: string): Promise<NextStep> => {
    if (AUTH_MOCK) {
      const u = { email, name: email.split("@")[0] };
      localStorage.setItem(MOCK_KEY, JSON.stringify(u));
      setUser(u);
      return "done";
    }
    const { isSignedIn, nextStep } = await signIn({ username: email, password });
    if (nextStep.signInStep === "CONFIRM_SIGN_UP") return "confirm";
    if (!isSignedIn) throw new Error(`Additional sign-in step required: ${nextStep.signInStep}`);
    setUser(await loadCognitoUser());
    return "done";
  }, []);

  const register = useCallback(
    async (name: string, email: string, password: string): Promise<NextStep> => {
      if (AUTH_MOCK) return "confirm";
      const { nextStep } = await signUp({
        username: email,
        password,
        options: { userAttributes: { email, name } },
      });
      return nextStep.signUpStep === "CONFIRM_SIGN_UP" ? "confirm" : "done";
    },
    [],
  );

  const confirm = useCallback(async (email: string, code: string) => {
    if (AUTH_MOCK) return;
    await confirmSignUp({ username: email, confirmationCode: code });
  }, []);

  const resendCode = useCallback(async (email: string) => {
    if (AUTH_MOCK) return;
    await resendSignUpCode({ username: email });
  }, []);

  const logout = useCallback(async () => {
    if (AUTH_MOCK) localStorage.removeItem(MOCK_KEY);
    else await signOut();
    setUser(null);
  }, []);

  const getToken = useCallback(async () => {
    if (AUTH_MOCK) return null;
    const session = await fetchAuthSession();
    return session.tokens?.accessToken?.toString() ?? null;
  }, []);

  const value = useMemo(
    () => ({ user, loading, mock: AUTH_MOCK, login, register, confirm, resendCode, logout, getToken }),
    [user, loading, login, register, confirm, resendCode, logout, getToken],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside <AuthProvider>");
  return ctx;
}

/** Turn Cognito/Amplify errors into short, friendly English messages. */
export function authErrorMessage(err: unknown): string {
  const e = err as { name?: string; message?: string };
  switch (e?.name) {
    case "NotAuthorizedException":
      return "Incorrect email or password.";
    case "UserNotFoundException":
      return "No account found with this email.";
    case "UsernameExistsException":
      return "An account with this email already exists.";
    case "InvalidPasswordException":
      return "Password does not meet the requirements.";
    case "CodeMismatchException":
      return "The verification code is incorrect.";
    case "ExpiredCodeException":
      return "The verification code has expired. Please request a new one.";
    case "LimitExceededException":
    case "TooManyRequestsException":
      return "Too many attempts. Please try again later.";
    default:
      return e?.message || "Something went wrong. Please try again.";
  }
}
