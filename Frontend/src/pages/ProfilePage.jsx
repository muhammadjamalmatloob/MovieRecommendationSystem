import { useEffect, useState } from "react";
import { useOutletContext } from "react-router-dom";
import { Eye, EyeOff, Save } from "lucide-react";
import AvatarPickerGrid, { avatarUrlFromName } from "../components/Sentix/AvatarPickerGrid";

export default function ProfilePage() {
  const { userProfile } = useOutletContext();
  const {
    profile,
    loading,
    hydrating,
    message,
    error,
    setMessage,
    setError,
    saveAccount,
    savePassword,
  } = userProfile;

  const [firstName, setFirstName] = useState(profile.firstName);
  const [lastName, setLastName] = useState(profile.lastName);
  const [username, setUsername] = useState(profile.username);
  const [email, setEmail] = useState(profile.email);
  const [selectedAvatar, setSelectedAvatar] = useState(null);
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showCurrentPass, setShowCurrentPass] = useState(false);
  const [showNewPass, setShowNewPass] = useState(false);
  const [fieldErrors, setFieldErrors] = useState({});
  const [pickerOpen, setPickerOpen] = useState(false);

  useEffect(() => {
    setFirstName(profile.firstName);
    setLastName(profile.lastName);
    setUsername(profile.username);
    setEmail(profile.email);
  }, [profile.firstName, profile.lastName, profile.username, profile.email]);

  const validateAccount = () => {
    const next = {};
    if (!firstName.trim()) next.firstName = "First name is required.";
    if (!lastName.trim()) next.lastName = "Last name is required.";
    if (!username.trim()) next.username = "Username is required.";
    else if (/\s/.test(username)) next.username = "Username cannot contain spaces.";
    if (!email.trim()) next.email = "Email is required.";
    else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) next.email = "Enter a valid email.";
    setFieldErrors(next);
    return Object.keys(next).length === 0;
  };

  const validatePassword = () => {
    const next = {};
    if (!currentPassword) next.currentPassword = "Current password is required.";
    if (!newPassword) next.newPassword = "New password is required.";
    else if (newPassword.length < 8) next.newPassword = "Use at least 8 characters.";
    if (newPassword !== confirmPassword) next.confirmPassword = "Passwords do not match.";
    setFieldErrors((prev) => ({ ...prev, ...next }));
    return Object.keys(next).length === 0;
  };

  const handleAccountSubmit = async (event) => {
    event.preventDefault();
    setMessage(null);
    setError(null);
    if (!validateAccount()) return;
    await saveAccount({
      firstName: firstName.trim(),
      lastName: lastName.trim(),
      username: username.trim(),
      email: email.trim(),
      profile: selectedAvatar,
    });
  };

  const handlePasswordSubmit = async (event) => {
    event.preventDefault();
    setMessage(null);
    setError(null);
    if (!validatePassword()) return;
    try {
      await savePassword({ currentPassword, newPassword });
      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
      setFieldErrors({});
    } catch {
      // error surfaced via hook
    }
  };

  return (
    <main className="mx-auto w-full max-w-6xl px-4 py-8 sm:px-6 lg:px-8">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-white">Profile settings</h1>
        <p className="mt-2 text-sm text-slate-400">
          Update how you appear on Sentix. Changes sync with the server when you save.
        </p>
      </div>

      {(message || error) && (
        <div
          className={`mb-6 rounded-lg border px-4 py-3 text-sm ${
            error
              ? "border-red-700 bg-red-900/30 text-red-200"
              : "border-emerald-700 bg-emerald-900/30 text-emerald-200"
          }`}
          role="status"
        >
          {error || message}
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <section className="rounded-2xl border border-slate-800 bg-slate-900/50 p-6">
          <h2 className="mb-2 text-xl font-semibold text-white">Avatar</h2>
          <p className="mb-6 text-sm text-slate-400">
            Choose from one of our 56 predefined avatars. Custom uploads are not supported.
          </p>
          <AvatarPickerGrid
            selected={selectedAvatar}
            onSelect={(filename) => {
              setSelectedAvatar(filename);
              setPickerOpen(false);
              setMessage(null);
              setError(null);
            }}
            currentAvatarUrl={profile.avatarUrl}
          />
        </section>

        <section className="rounded-2xl border border-slate-800 bg-slate-900/50 p-6">
          <h2 className="mb-6 text-xl font-semibold text-white">Account</h2>
          <form onSubmit={handleAccountSubmit} noValidate>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <label
                  htmlFor="profile-first-name"
                  className="mb-1 block text-sm font-medium text-slate-300"
                >
                  First name
                </label>
                <input
                  id="profile-first-name"
                  type="text"
                  value={firstName}
                  onChange={(e) => {
                    setFirstName(e.target.value);
                    setFieldErrors((prev) => ({ ...prev, firstName: "" }));
                  }}
                  autoComplete="given-name"
                  disabled={loading || hydrating}
                  className={`w-full rounded-lg border bg-slate-800 px-3 py-2 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 ${
                    fieldErrors.firstName
                      ? "border-red-500 focus:ring-red-500"
                      : "border-slate-700 focus:border-emerald-500 focus:ring-emerald-500"
                  }`}
                />
                {fieldErrors.firstName && (
                  <span className="mt-1 block text-xs text-red-400">
                    {fieldErrors.firstName}
                  </span>
                )}
              </div>

              <div>
                <label
                  htmlFor="profile-last-name"
                  className="mb-1 block text-sm font-medium text-slate-300"
                >
                  Last name
                </label>
                <input
                  id="profile-last-name"
                  type="text"
                  value={lastName}
                  onChange={(e) => {
                    setLastName(e.target.value);
                    setFieldErrors((prev) => ({ ...prev, lastName: "" }));
                  }}
                  autoComplete="family-name"
                  disabled={loading || hydrating}
                  className={`w-full rounded-lg border bg-slate-800 px-3 py-2 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 ${
                    fieldErrors.lastName
                      ? "border-red-500 focus:ring-red-500"
                      : "border-slate-700 focus:border-emerald-500 focus:ring-emerald-500"
                  }`}
                />
                {fieldErrors.lastName && (
                  <span className="mt-1 block text-xs text-red-400">
                    {fieldErrors.lastName}
                  </span>
                )}
              </div>
            </div>

            <div className="mt-4">
              <label
                htmlFor="profile-username"
                className="mb-1 block text-sm font-medium text-slate-300"
              >
                Username
              </label>
              <input
                id="profile-username"
                type="text"
                value={username}
                onChange={(e) => {
                  setUsername(e.target.value);
                  setFieldErrors((prev) => ({ ...prev, username: "" }));
                }}
                autoComplete="username"
                disabled={loading || hydrating}
                className={`w-full rounded-lg border bg-slate-800 px-3 py-2 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 ${
                  fieldErrors.username
                    ? "border-red-500 focus:ring-red-500"
                    : "border-slate-700 focus:border-emerald-500 focus:ring-emerald-500"
                }`}
              />
              {fieldErrors.username && (
                <span className="mt-1 block text-xs text-red-400">
                  {fieldErrors.username}
                </span>
              )}
            </div>

            <div className="mt-4">
              <label
                htmlFor="profile-email"
                className="mb-1 block text-sm font-medium text-slate-300"
              >
                Email
              </label>
              <input
                id="profile-email"
                type="email"
                value={email}
                onChange={(e) => {
                  setEmail(e.target.value);
                  setFieldErrors((prev) => ({ ...prev, email: "" }));
                }}
                autoComplete="email"
                disabled={loading || hydrating}
                className={`w-full rounded-lg border bg-slate-800 px-3 py-2 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 ${
                  fieldErrors.email
                    ? "border-red-500 focus:ring-red-500"
                    : "border-slate-700 focus:border-emerald-500 focus:ring-emerald-500"
                }`}
              />
              {fieldErrors.email && (
                <span className="mt-1 block text-xs text-red-400">
                  {fieldErrors.email}
                </span>
              )}
            </div>

            <button
              type="submit"
              disabled={loading || hydrating}
              className="mt-6 inline-flex items-center gap-2 rounded-lg bg-emerald-600 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-emerald-500 disabled:cursor-not-allowed disabled:opacity-50"
            >
              <Save size={16} />
              {loading ? "Saving…" : "Save account"}
            </button>
          </form>
        </section>

        <section className="rounded-2xl border border-slate-800 bg-slate-900/50 p-6 lg:col-span-2">
          <h2 className="mb-6 text-xl font-semibold text-white">Password</h2>
          <form onSubmit={handlePasswordSubmit} noValidate>
            <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
              <div>
                <label
                  htmlFor="profile-current-password"
                  className="mb-1 block text-sm font-medium text-slate-300"
                >
                  Current password
                </label>
                <div className="relative">
                  <input
                    id="profile-current-password"
                    type={showCurrentPass ? "text" : "password"}
                    value={currentPassword}
                    onChange={(e) => {
                      setCurrentPassword(e.target.value);
                      setFieldErrors((prev) => ({ ...prev, currentPassword: "" }));
                    }}
                    autoComplete="current-password"
                    disabled={loading}
                    className={`w-full rounded-lg border bg-slate-800 px-3 py-2 pr-10 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 ${
                      fieldErrors.currentPassword
                        ? "border-red-500 focus:ring-red-500"
                        : "border-slate-700 focus:border-emerald-500 focus:ring-emerald-500"
                    }`}
                  />
                  <button
                    type="button"
                    onClick={() => setShowCurrentPass((v) => !v)}
                    className="absolute inset-y-0 right-0 flex items-center px-3 text-slate-400 hover:text-white"
                    aria-label="Toggle current password visibility"
                  >
                    {showCurrentPass ? <EyeOff size={17} /> : <Eye size={17} />}
                  </button>
                </div>
                {fieldErrors.currentPassword && (
                  <span className="mt-1 block text-xs text-red-400">
                    {fieldErrors.currentPassword}
                  </span>
                )}
              </div>

              <div>
                <label
                  htmlFor="profile-new-password"
                  className="mb-1 block text-sm font-medium text-slate-300"
                >
                  New password
                </label>
                <div className="relative">
                  <input
                    id="profile-new-password"
                    type={showNewPass ? "text" : "password"}
                    value={newPassword}
                    onChange={(e) => {
                      setNewPassword(e.target.value);
                      setFieldErrors((prev) => ({ ...prev, newPassword: "" }));
                    }}
                    autoComplete="new-password"
                    disabled={loading}
                    className={`w-full rounded-lg border bg-slate-800 px-3 py-2 pr-10 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 ${
                      fieldErrors.newPassword
                        ? "border-red-500 focus:ring-red-500"
                        : "border-slate-700 focus:border-emerald-500 focus:ring-emerald-500"
                    }`}
                  />
                  <button
                    type="button"
                    onClick={() => setShowNewPass((v) => !v)}
                    className="absolute inset-y-0 right-0 flex items-center px-3 text-slate-400 hover:text-white"
                    aria-label="Toggle new password visibility"
                  >
                    {showNewPass ? <EyeOff size={17} /> : <Eye size={17} />}
                  </button>
                </div>
                {fieldErrors.newPassword && (
                  <span className="mt-1 block text-xs text-red-400">
                    {fieldErrors.newPassword}
                  </span>
                )}
              </div>

              <div>
                <label
                  htmlFor="profile-confirm-password"
                  className="mb-1 block text-sm font-medium text-slate-300"
                >
                  Confirm new password
                </label>
                <input
                  id="profile-confirm-password"
                  type="password"
                  value={confirmPassword}
                  onChange={(e) => {
                    setConfirmPassword(e.target.value);
                    setFieldErrors((prev) => ({ ...prev, confirmPassword: "" }));
                  }}
                  autoComplete="new-password"
                  disabled={loading}
                  className={`w-full rounded-lg border bg-slate-800 px-3 py-2 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 ${
                    fieldErrors.confirmPassword
                      ? "border-red-500 focus:ring-red-500"
                      : "border-slate-700 focus:border-emerald-500 focus:ring-emerald-500"
                  }`}
                />
                {fieldErrors.confirmPassword && (
                  <span className="mt-1 block text-xs text-red-400">
                    {fieldErrors.confirmPassword}
                  </span>
                )}
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="mt-6 inline-flex items-center gap-2 rounded-lg border border-slate-700 bg-slate-800 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-slate-700 disabled:cursor-not-allowed disabled:opacity-50"
            >
              Update password
            </button>
          </form>
        </section>
      </div>
    </main>
  );
}
