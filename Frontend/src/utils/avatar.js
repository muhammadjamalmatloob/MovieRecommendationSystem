/**
 * Avatars are served from `public/avatars/` once that folder exists.
 * Backend may also return `avatar_url` (absolute or path) after upload.
 */
export const AVATAR_PUBLIC_PREFIX = "/avatars/";

export function getDisplayName({ firstName = "", lastName = "", username = "" } = {}) {
  const full = [firstName, lastName]
    .map((part) => String(part).trim())
    .filter(Boolean)
    .join(" ");
  return full || String(username).trim();
}

export function getInitials(name = "") {
  const parts = String(name).trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return "U";
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return `${parts[0][0]}${parts[1][0]}`.toUpperCase();
}

export function getInitialsFromNames(firstName = "", lastName = "", username = "") {
  return getInitials(getDisplayName({ firstName, lastName, username }));
}

/** Ordered URLs to try; first loadable image wins in the UI component */
export function buildAvatarCandidates(username, apiAvatarUrl) {
  const candidates = [];
  if (apiAvatarUrl) candidates.push(apiAvatarUrl);

  const safeName = String(username || "")
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9_-]/g, "");

  if (safeName) {
    candidates.push(`${AVATAR_PUBLIC_PREFIX}${safeName}.webp`);
    candidates.push(`${AVATAR_PUBLIC_PREFIX}${safeName}.jpg`);
    candidates.push(`${AVATAR_PUBLIC_PREFIX}${safeName}.png`);
  }

  candidates.push(`${AVATAR_PUBLIC_PREFIX}default.webp`);
  candidates.push(`${AVATAR_PUBLIC_PREFIX}default.jpg`);
  candidates.push(`${AVATAR_PUBLIC_PREFIX}default.png`);

  return [...new Set(candidates)];
}
