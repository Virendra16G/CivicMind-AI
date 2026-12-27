import React, {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from "react";
import {
  mobileLogin,
  mobileLogout,
  mobileRefresh,
  type UserPublic,
} from "../services/authApi";
import {
  clearRefreshToken,
  getRefreshToken,
  saveRefreshToken,
} from "../services/tokenStorage";

interface MobileAuthContextValue {
  user: UserPublic | null;
  accessToken: string | null;
  initializing: boolean;
  login: (email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<MobileAuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<UserPublic | null>(null);
  const [accessToken, setAccessToken] = useState<string | null>(null);
  const [initializing, setInitializing] = useState(true);

  useEffect(() => {
    let active = true;
    async function restore() {
      try {
        const storedRefresh = await getRefreshToken();
        if (!storedRefresh) return;
        const res = await mobileRefresh(storedRefresh);
        if (!active) return;
        setAccessToken(res.access_token);
        setUser(res.user);
        if (res.refresh_token) {
          await saveRefreshToken(res.refresh_token);
        }
      } catch {
        await clearRefreshToken();
      } finally {
        if (active) setInitializing(false);
      }
    }
    void restore();
    return () => {
      active = false;
    };
  }, []);

  const login = useCallback(async (email: string, password: string) => {
    const res = await mobileLogin({ email, password });
    setAccessToken(res.access_token);
    setUser(res.user);
    if (res.refresh_token) {
      await saveRefreshToken(res.refresh_token);
    }
  }, []);

  const logout = useCallback(async () => {
    const storedRefresh = await getRefreshToken();
    try {
      await mobileLogout(storedRefresh);
    } finally {
      await clearRefreshToken();
      setAccessToken(null);
      setUser(null);
    }
  }, []);

  const value = useMemo(
    () => ({ user, accessToken, initializing, login, logout }),
    [user, accessToken, initializing, login, logout]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): MobileAuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
