import { useCallback, useEffect, useState } from "react";
import {
  fetchCurrentUser,
  updateUserPassword,
  updateUserProfile,
} from "../services/profileService";

const CACHE_KEY = "sentix_user_profile";
const AVATAR_PUBLIC_PREFIX = "/avatars/";

const DEFAULT_PROFILE = {
  id: null,
  username: "sentix_user",
  firstName: "",
  lastName: "",
  email: "",
  avatarUrl: null,
};

function readCachedProfile() {
  try {
    const raw = localStorage.getItem(CACHE_KEY);
    if (!raw) return { ...DEFAULT_PROFILE };
    return { ...DEFAULT_PROFILE, ...JSON.parse(raw) };
  } catch {
    return { ...DEFAULT_PROFILE };
  }
}

function writeCachedProfile(profile) {
  localStorage.setItem(
    CACHE_KEY,
    JSON.stringify({
      id: profile.id,
      username: profile.username,
      firstName: profile.firstName ?? "",
      lastName: profile.lastName ?? "",
      email: profile.email,
      avatarUrl: profile.avatarUrl,
    }),
  );
}

function resolveAvatarUrl(profileValue, fallbackUrl) {
  if (profileValue) {
    if (profileValue.startsWith("/") || profileValue.startsWith("http")) {
      return profileValue;
    }
    return `${AVATAR_PUBLIC_PREFIX}${profileValue}`;
  }
  return fallbackUrl ?? null;
}

function mapApiUser(data) {
  return {
    id: data.id ?? null,
    username: data.username ?? DEFAULT_PROFILE.username,
    firstName: data.first_name ?? data.firstName ?? "",
    lastName: data.second_name ?? data.last_name ?? data.lastName ?? "",
    email: data.email ?? "",
    avatarUrl: resolveAvatarUrl(
      data.profile,
      data.avatar_url ?? data.avatarUrl ?? null,
    ),
  };
}

export function seedUserProfileFromSignup({ firstName, lastName, username, email }) {
  const profile = {
    ...DEFAULT_PROFILE,
    firstName: String(firstName || "").trim(),
    lastName: String(lastName || "").trim(),
    username: String(username || "").trim(),
    email: String(email || "").trim(),
    avatarUrl: null,
  };
  writeCachedProfile(profile);
  return profile;
}

export function useUserProfile() {
  const [profile, setProfile] = useState(readCachedProfile);
  const [loading, setLoading] = useState(false);
  const [hydrating, setHydrating] = useState(true);
  const [message, setMessage] = useState(null);
  const [error, setError] = useState(null);

  const refreshProfile = useCallback(async () => {
    const token = localStorage.getItem("access_token");
    if (!token) {
      setHydrating(false);
      return;
    }

    setLoading(true);
    setError(null);
    try {
      const data = await fetchCurrentUser();
      const next = mapApiUser(data);
      setProfile(next);
      writeCachedProfile(next);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
      setHydrating(false);
    }
  }, []);

  useEffect(() => {
    refreshProfile();
  }, [refreshProfile]);

  useEffect(() => {
    writeCachedProfile(profile);
  }, [profile]);

  const saveAccount = useCallback(
    async ({ username, email, firstName, lastName, profile: avatarName }) => {
      setLoading(true);
      setError(null);
      setMessage(null);
      try {
        const payload = {
          username,
          email,
          first_name: firstName,
          second_name: lastName,
        };
        if (avatarName) {
          payload.profile = avatarName;
        }
        const data = await updateUserProfile(payload);
        const next = mapApiUser(data);
        setProfile(next);
        setMessage("Profile updated successfully.");
        return next;
      } catch (err) {
        const next = {
          ...profile,
          username,
          email,
          firstName,
          lastName,
          avatarUrl: avatarName
            ? resolveAvatarUrl(avatarName, profile.avatarUrl)
            : profile.avatarUrl,
        };
        setProfile(next);
        const isOffline =
          err.name === "TypeError" || /failed to fetch|network/i.test(err.message);
        setError(
          isOffline
            ? "Could not reach the server. Account details saved locally until the backend is ready."
            : err.message,
        );
        return next;
      } finally {
        setLoading(false);
      }
    },
    [profile],
  );

  const savePassword = useCallback(async ({ currentPassword, newPassword }) => {
    setLoading(true);
    setError(null);
    setMessage(null);
    try {
      await updateUserPassword({
        current_password: currentPassword,
        new_password: newPassword,
      });
      setMessage("Password updated successfully.");
    } catch (err) {
      setError(err.message);
      throw err;
    } finally {
      setLoading(false);
    }
  }, []);

  const patchProfile = useCallback((partial) => {
    setProfile((prev) => ({ ...prev, ...partial }));
  }, []);

  return {
    profile,
    loading,
    hydrating,
    message,
    error,
    setMessage,
    setError,
    refreshProfile,
    saveAccount,
    savePassword,
    patchProfile,
  };
}
