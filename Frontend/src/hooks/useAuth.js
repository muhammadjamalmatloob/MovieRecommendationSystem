import { useCallback, useEffect, useState } from "react";
import { login as apiLogin, signup as apiSignup, getCurrentUser } from "../services/authService";

const CACHE_KEY = "sentix_user_profile";
const TOKEN_KEY = "access_token";

function readProfile() {
  try {
    const raw = localStorage.getItem(CACHE_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

function writeProfile(profile) {
  localStorage.setItem(CACHE_KEY, JSON.stringify(profile));
}

export function useAuth() {
  const [user, setUser] = useState(readProfile);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const isAuthenticated = !!localStorage.getItem(TOKEN_KEY);

  const hydrate = useCallback(async () => {
    const token = localStorage.getItem(TOKEN_KEY);
    if (!token) return;
    try {
      const data = await getCurrentUser();
      const profile = {
        id: data.id,
        username: data.username,
        firstName: data.first_name || "",
        lastName: data.second_name || "",
        email: data.email,
        avatarUrl: data.profile || null,
      };
      setUser(profile);
      writeProfile(profile);
    } catch {
      localStorage.removeItem(TOKEN_KEY);
      setUser(null);
    }
  }, []);

  useEffect(() => {
    hydrate();
  }, [hydrate]);

  const login = useCallback(async (username, password) => {
    setLoading(true);
    setError(null);
    try {
      const data = await apiLogin(username, password);
      localStorage.setItem(TOKEN_KEY, data.access_token);
      localStorage.setItem("token_type", data.token_type || "bearer");
      if (data.profile) {
        const profile = { avatarUrl: data.profile };
        writeProfile(profile);
        setUser(profile);
      }
      await hydrate();
      return data;
    } catch (err) {
      setError(err.message);
      throw err;
    } finally {
      setLoading(false);
    }
  }, [hydrate]);

  const signup = useCallback(async (payload) => {
    setLoading(true);
    setError(null);
    try {
      const data = await apiSignup(payload);
      return data;
    } catch (err) {
      setError(err.message);
      throw err;
    } finally {
      setLoading(false);
    }
  }, []);

  const logout = useCallback(() => {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem("token_type");
    localStorage.removeItem(CACHE_KEY);
    setUser(null);
  }, []);

  return { user, loading, error, isAuthenticated, login, signup, logout, hydrate };
}
