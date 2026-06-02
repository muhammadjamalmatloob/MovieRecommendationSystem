import { useEffect, useMemo, useState } from "react";
import {
  buildAvatarCandidates,
  getDisplayName,
  getInitialsFromNames,
} from "../../utils/avatar";

export default function ProfileAvatar({
  username,
  firstName,
  lastName,
  avatarUrl,
  size = "md",
  className = "",
}) {
  const displayName = getDisplayName({ firstName, lastName, username });
  const initials = getInitialsFromNames(firstName, lastName, username);

  const candidates = useMemo(
    () => (avatarUrl ? buildAvatarCandidates(username, avatarUrl) : []),
    [username, avatarUrl],
  );

  const [candidateIndex, setCandidateIndex] = useState(0);
  const [showImage, setShowImage] = useState(Boolean(candidates[0]));

  useEffect(() => {
    setCandidateIndex(0);
    setShowImage(Boolean(candidates[0]));
  }, [username, firstName, lastName, avatarUrl, candidates]);

  const src = candidates[candidateIndex];

  const handleError = () => {
    const next = candidateIndex + 1;
    if (next < candidates.length) {
      setCandidateIndex(next);
      setShowImage(true);
      return;
    }
    setShowImage(false);
  };

  return (
    <span
      className={`profile-avatar profile-avatar--${size} ${className}`.trim()}
      title={displayName || undefined}
      aria-label={displayName ? `${displayName} profile` : "Profile"}
    >
      {showImage && src ? (
        <img key={src} src={src} alt="" onError={handleError} />
      ) : (
        <span className="profile-avatar__initials">{initials}</span>
      )}
    </span>
  );
}
