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
    <div className="flex flex-col items-center gap-3">
      <button
        type="button"
        onClick={() => setOpen(true)}
        className="group relative h-28 w-28 overflow-hidden rounded-full border-2 border-slate-700 bg-slate-800 transition hover:border-emerald-500 hover:ring-4 hover:ring-emerald-500/20"
        aria-label="Choose avatar"
      >
        {previewUrl ? (
          <img
            src={previewUrl}
            alt="Selected avatar"
            className="h-full w-full object-cover"
          />
        ) : (
          <div className="flex h-full w-full items-center justify-center text-2xl font-semibold text-slate-400">
            ?
          </div>
        )}
        <div className="absolute inset-0 flex items-center justify-center bg-black/60 text-xs font-medium text-white opacity-0 transition group-hover:opacity-100">
          Change
        </div>
      </button>

      {selectedFilename && (
        <span className="text-xs text-slate-400">{selectedFilename}</span>
      )}

      {open && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4"
          onClick={() => setOpen(false)}
        >
          <div
            className="relative max-h-[85vh] w-full max-w-3xl overflow-hidden rounded-2xl border border-slate-700 bg-slate-900 shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between border-b border-slate-700 px-6 py-4">
              <div>
                <h3 className="text-lg font-semibold text-white">
                  Choose an avatar
                </h3>
                <p className="text-sm text-slate-400">
                  Pick from {AVATAR_TOTAL} predefined avatars
                </p>
              </div>
              <button
                type="button"
                onClick={() => setOpen(false)}
                className="rounded-full p-2 text-slate-400 transition hover:bg-slate-800 hover:text-white"
                aria-label="Close avatar picker"
              >
                <X size={20} />
              </button>
            </div>

            <div className="max-h-[65vh] overflow-y-auto p-6">
              <div className="grid grid-cols-4 gap-3 sm:grid-cols-6 md:grid-cols-8">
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
                      className={`relative aspect-square overflow-hidden rounded-lg border-2 transition ${
                        isSelected
                          ? "border-emerald-500 ring-2 ring-emerald-500/40"
                          : "border-slate-700 hover:border-slate-500"
                      }`}
                      aria-label={`Select ${avatar.filename}`}
                    >
                      <img
                        src={avatar.url}
                        alt={avatar.filename}
                        loading="lazy"
                        className="h-full w-full object-cover"
                      />
                      {isSelected && (
                        <div className="absolute inset-0 flex items-center justify-center bg-emerald-500/20">
                          <div className="rounded-full bg-emerald-500 px-2 py-0.5 text-[10px] font-bold text-white">
                            SELECTED
                          </div>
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
