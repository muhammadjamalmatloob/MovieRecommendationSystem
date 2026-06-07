import { useEffect, useState } from "react";
import { useNavigate, useOutletContext } from "react-router-dom";
import { Eye, EyeOff, LogOut, Save } from "lucide-react";
import AvatarPickerGrid from "../components/Sentix/AvatarPickerGrid";
import "./Profile.css";

export default function ProfilePage() {
  const { userProfile, logout } = useOutletContext();
  const navigate = useNavigate();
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

  const handleLogout = () => {
    if (!window.confirm("Log out of Sentix?")) return;
    // useAuth.logout clears access_token, token_type, sentix_user_profile
    // in localStorage. JWT remains technically valid until it expires
    // server-side (TTL 20 min) but the next API call will be unauthenticated.
    logout();
    navigate("/login", { replace: true });
  };

  return (
    <main className="profile-page">
      <div className="profile-page__header">
        <h1>Profile settings</h1>
        <p className="profile-page__subtitle">
          Update how you appear on Sentix. Changes sync with the server when you
          save.
        </p>
      </div>

      {(message || error) && (
        <div
          className={`profile-alert ${
            error ? "profile-alert--error" : "profile-alert--success"
          }`}
          role="status"
        >
          {error || message}
        </div>
      )}

      <div className="profile-layout">
        {/* ── Avatar card ── */}
        <section className="profile-card">
          <h2>Avatar</h2>
          <p className="profile-card__hint">
            Choose from one of our 56 predefined avatars. Custom uploads are not
            supported.
          </p>
          <AvatarPickerGrid
            selected={selectedAvatar}
            onSelect={(filename) => {
              setSelectedAvatar(filename);
              setMessage(null);
              setError(null);
            }}
            currentAvatarUrl={profile.avatarUrl}
          />
        </section>

        {/* ── Account card ── */}
        <section className="profile-card">
          <h2>Account</h2>
          <form
            onSubmit={handleAccountSubmit}
            noValidate
            className="profile-form"
          >
            <div className="profile-field-row">
              <div
                className={`profile-field${
                  fieldErrors.firstName ? " has-error" : ""
                }`}
              >
                <label htmlFor="profile-first-name">First name</label>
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
                />
                {fieldErrors.firstName && (
                  <span className="profile-field-error">
                    {fieldErrors.firstName}
                  </span>
                )}
              </div>

              <div
                className={`profile-field${
                  fieldErrors.lastName ? " has-error" : ""
                }`}
              >
                <label htmlFor="profile-last-name">Last name</label>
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
                />
                {fieldErrors.lastName && (
                  <span className="profile-field-error">
                    {fieldErrors.lastName}
                  </span>
                )}
              </div>
            </div>

            <div
              className={`profile-field${
                fieldErrors.username ? " has-error" : ""
              }`}
            >
              <label htmlFor="profile-username">Username</label>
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
              />
              {fieldErrors.username && (
                <span className="profile-field-error">
                  {fieldErrors.username}
                </span>
              )}
            </div>

            <div
              className={`profile-field${
                fieldErrors.email ? " has-error" : ""
              }`}
            >
              <label htmlFor="profile-email">Email</label>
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
              />
              {fieldErrors.email && (
                <span className="profile-field-error">
                  {fieldErrors.email}
                </span>
              )}
            </div>

            <button
              type="submit"
              disabled={loading || hydrating}
              className="profile-submit"
            >
              <Save size={16} />
              {loading ? "Saving…" : "Save account"}
            </button>
          </form>
        </section>

        {/* ── Password card ── */}
        <section className="profile-card profile-card--full">
          <h2>Password</h2>
          <form
            onSubmit={handlePasswordSubmit}
            noValidate
            className="profile-form"
          >
            <div className="profile-field-row profile-field-row--3">
              <div
                className={`profile-field${
                  fieldErrors.currentPassword ? " has-error" : ""
                }`}
              >
                <label htmlFor="profile-current-password">
                  Current password
                </label>
                <div className="profile-password-wrap">
                  <input
                    id="profile-current-password"
                    type={showCurrentPass ? "text" : "password"}
                    value={currentPassword}
                    onChange={(e) => {
                      setCurrentPassword(e.target.value);
                      setFieldErrors((prev) => ({
                        ...prev,
                        currentPassword: "",
                      }));
                    }}
                    autoComplete="current-password"
                    disabled={loading}
                  />
                  <button
                    type="button"
                    onClick={() => setShowCurrentPass((v) => !v)}
                    className="profile-password-toggle"
                    aria-label="Toggle current password visibility"
                  >
                    {showCurrentPass ? (
                      <EyeOff size={17} />
                    ) : (
                      <Eye size={17} />
                    )}
                  </button>
                </div>
                {fieldErrors.currentPassword && (
                  <span className="profile-field-error">
                    {fieldErrors.currentPassword}
                  </span>
                )}
              </div>

              <div
                className={`profile-field${
                  fieldErrors.newPassword ? " has-error" : ""
                }`}
              >
                <label htmlFor="profile-new-password">New password</label>
                <div className="profile-password-wrap">
                  <input
                    id="profile-new-password"
                    type={showNewPass ? "text" : "password"}
                    value={newPassword}
                    onChange={(e) => {
                      setNewPassword(e.target.value);
                      setFieldErrors((prev) => ({
                        ...prev,
                        newPassword: "",
                      }));
                    }}
                    autoComplete="new-password"
                    disabled={loading}
                  />
                  <button
                    type="button"
                    onClick={() => setShowNewPass((v) => !v)}
                    className="profile-password-toggle"
                    aria-label="Toggle new password visibility"
                  >
                    {showNewPass ? (
                      <EyeOff size={17} />
                    ) : (
                      <Eye size={17} />
                    )}
                  </button>
                </div>
                {fieldErrors.newPassword && (
                  <span className="profile-field-error">
                    {fieldErrors.newPassword}
                  </span>
                )}
              </div>

              <div
                className={`profile-field${
                  fieldErrors.confirmPassword ? " has-error" : ""
                }`}
              >
                <label htmlFor="profile-confirm-password">
                  Confirm new password
                </label>
                <input
                  id="profile-confirm-password"
                  type="password"
                  value={confirmPassword}
                  onChange={(e) => {
                    setConfirmPassword(e.target.value);
                    setFieldErrors((prev) => ({
                      ...prev,
                      confirmPassword: "",
                    }));
                  }}
                  autoComplete="new-password"
                  disabled={loading}
                />
                {fieldErrors.confirmPassword && (
                  <span className="profile-field-error">
                    {fieldErrors.confirmPassword}
                  </span>
                )}
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="profile-submit profile-submit--secondary"
            >
              Update password
            </button>
          </form>
        </section>

        {/* ── Account actions (logout) ── */}
        <section className="profile-card profile-card--full profile-card--danger">
          <h2>Account actions</h2>
          <p className="profile-card__hint">
            Logging out ends your current session. Your data is preserved on the
            server. You will be returned to the login screen.
          </p>
          <button
            type="button"
            className="profile-submit profile-submit--danger"
            onClick={handleLogout}
          >
            <LogOut size={16} />
            Log out
          </button>
        </section>
      </div>
    </main>
  );
}
