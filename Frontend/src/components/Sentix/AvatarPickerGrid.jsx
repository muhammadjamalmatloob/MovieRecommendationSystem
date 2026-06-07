import { useMemo, useState } from "react";
import { X } from "lucide-react";

const AVATAR_PUBLIC_PREFIX = "/avatars/";
const AVATAR_TOTAL = 56;

const AVATAR_LIST = Array.from({ length: AVATAR_TOTAL }, (_, i) => {
  const num = i + 1;
  return {
    filename: `Avatar${num}.svg`,
    url: `${AVATAR_PUBLIC_PREFIX}Avatar${num}.svg`,
  };
});

export function avatarUrlFromName(name) {
  if (!name) return null;
  if (name.startsWith("/") || name.startsWith("http")) return name;
  return `${AVATAR_PUBLIC_PREFIX}${name}`;
}

export default function AvatarPickerGrid({
  selected,
  onSelect,
  currentAvatarUrl,
}) {
  const [open, setOpen] = useState(false);

  const selectedFilename = useMemo(() => {
    if (selected) return selected;
    if (!currentAvatarUrl) return null;
    const match = AVATAR_LIST.find((a) => a.url === currentAvatarUrl);
    return match ? match.filename : null;
  }, [selected, currentAvatarUrl]);

  const previewUrl = selectedFilename
    ? avatarUrlFromName(selectedFilename)
    : currentAvatarUrl;

  return (
    <div className="avatar-picker">
      <button
        type="button"
        onClick={() => setOpen(true)}
        className="avatar-picker__preview"
        aria-label="Choose avatar"
      >
        {previewUrl ? (
          <img src={previewUrl} alt="Selected avatar" />
        ) : (
          <div className="avatar-picker__placeholder">?</div>
        )}
        <div className="avatar-picker__hover-label">Change</div>
      </button>

      {selectedFilename && (
        <span className="avatar-picker__filename">{selectedFilename}</span>
      )}

      {open && (
        <div
          className="avatar-modal__backdrop"
          onClick={() => setOpen(false)}
        >
          <div
            className="avatar-modal__container"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="avatar-modal__header">
              <div>
                <h3>Choose an avatar</h3>
                <p>Pick from {AVATAR_TOTAL} predefined avatars</p>
              </div>
              <button
                type="button"
                onClick={() => setOpen(false)}
                className="avatar-modal__close"
                aria-label="Close avatar picker"
              >
                <X size={20} />
              </button>
            </div>

            <div className="avatar-modal__body">
              <div className="avatar-modal__grid">
                {AVATAR_LIST.map((avatar) => {
                  const isSelected = avatar.filename === selectedFilename;
                  return (
                    <button
                      key={avatar.filename}
                      type="button"
                      onClick={() => {
                        onSelect(avatar.filename);
                        setOpen(false);
                      }}
                      className={`avatar-modal__item${
                        isSelected ? " avatar-modal__item--selected" : ""
                      }`}
                      aria-label={`Select ${avatar.filename}`}
                    >
                      <img
                        src={avatar.url}
                        alt={avatar.filename}
                        loading="lazy"
                      />
                      {isSelected && (
                        <div className="avatar-modal__badge">
                          <span>SELECTED</span>
                        </div>
                      )}
                    </button>
                  );
                })}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
