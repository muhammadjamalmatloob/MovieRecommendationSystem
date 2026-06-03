import { useEffect, useRef, useState } from "react";
import { useOutletContext } from "react-router-dom";
import { FiCamera, FiEye, FiEyeOff, FiSave } from "react-icons/fi";
import ProfileAvatar from "../components/Sentix/ProfileAvatar";
import "./Profile.css";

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
    saveAvatar,
  } = userProfile;
  const fileInputRef = useRef(null);
  const [firstName, setFirstName] = useState(profile.firstName);
  const [lastName, setLastName] = useState(profile.lastName);
  const [username, setUsername] = useState(profile.username);
  const [email, setEmail] = useState(profile.email);
  const [avatarPreview, setAvatarPreview] = useState(null);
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

  useEffect(() => {
    return () => {
      if (avatarPreview) URL.revokeObjectURL(avatarPreview);
    };
  }, [avatarPreview]);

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
    });
  };

  const handlePasswordSubmit = async (event) => {
    event.preventDefault();
    setMessage(null);
    setError(null);
    if (!validatePassword()) return;
    try {
      await savePassword({
        currentPassword,
        newPassword,
      });
      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
      setFieldErrors({});
    } catch {
      // error surfaced via hook
    }
  };

  const handleAvatarPick = () => fileInputRef.current?.click();

  const handleAvatarChange = async (event) => {
    const file = event.target.files?.[0];
    if (!file) return;

    if (!file.type.startsWith("image/")) {
      setError("Please choose an image file.");
      return;
    }

    if (avatarPreview) URL.revokeObjectURL(avatarPreview);
    setAvatarPreview(URL.createObjectURL(file));
    setMessage(null);
    setError(null);

    try {
      await saveAvatar(file);
    } catch {
      // keep preview; backend may not be ready yet
    } finally {
      event.target.value = "";
    }
  };

  const displayAvatarUrl = avatarPreview || profile.avatarUrl;

  return (
    <main className="page-shell profile-page">
      <div className="view-tabs">
        <div>
          <h1>Profile settings</h1>
          <p className="page-subtitle profile-page__subtitle">
            Update how you appear on Sentix. Changes sync with the server when you save.
          </p>
        </div>
      </div>

      {(message || error) && (
        <div
          className={`profile-alert ${error ? "profile-alert--error" : "profile-alert--success"}`}
          role="status"
        >
          {error || message}
        </div>
      )}

      <div className="profile-layout">
        <section className="profile-card profile-card--avatar">
          <h2>Avatar</h2>
          <p className="profile-card__hint">
            Your default picture uses initials from your name (e.g.{" "}
            <strong>{firstName && lastName ? `${firstName[0]}${lastName[0]}`.toUpperCase() : "JD"}</strong>
            ). Upload a photo anytime to replace it.
          </p>
          <div className="profile-avatar-block">
            <ProfileAvatar
              username={username}
              firstName={firstName}
              lastName={lastName}
              avatarUrl={displayAvatarUrl}
              size="lg"
            />
            <button
              type="button"
              className="profile-avatar-upload"
              onClick={handleAvatarPick}
              disabled={loading}
            >
              <FiCamera size={16} />
              Change photo
            </button>
            <input
              ref={fileInputRef}
              type="file"
              accept="image/*"
              className="profile-avatar-input"
              onChange={handleAvatarChange}
            />
          </div>
        </section>

        <section className="profile-card">
          <h2>Account</h2>
          <form className="profile-form" onSubmit={handleAccountSubmit} noValidate>
            <div className="profile-field-row">
              <div className={`profile-field ${fieldErrors.firstName ? "has-error" : ""}`}>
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
                  <span className="profile-field-error">{fieldErrors.firstName}</span>
                )}
              </div>
              <div className={`profile-field ${fieldErrors.lastName ? "has-error" : ""}`}>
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
                  <span className="profile-field-error">{fieldErrors.lastName}</span>
                )}
              </div>
            </div>

            <div className={`profile-field ${fieldErrors.username ? "has-error" : ""}`}>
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
                <span className="profile-field-error">{fieldErrors.username}</span>
              )}
            </div>

            <div className={`profile-field ${fieldErrors.email ? "has-error" : ""}`}>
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
                <span className="profile-field-error">{fieldErrors.email}</span>
              )}
            </div>

            <button type="submit" className="profile-submit" disabled={loading || hydrating}>
              <FiSave size={16} />
              {loading ? "Saving…" : "Save account"}
            </button>
          </form>
        </section>

        <section className="profile-card">
          <h2>Password</h2>
          <form className="profile-form" onSubmit={handlePasswordSubmit} noValidate>
            <div className={`profile-field ${fieldErrors.currentPassword ? "has-error" : ""}`}>
              <label htmlFor="profile-current-password">Current password</label>
              <div className="profile-password-wrap">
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
                />
                <button
                  type="button"
                  className="profile-password-toggle"
                  onClick={() => setShowCurrentPass((v) => !v)}
                  aria-label="Toggle current password visibility"
                >
                  {showCurrentPass ? <FiEyeOff size={17} /> : <FiEye size={17} />}
                </button>
              </div>
              {fieldErrors.currentPassword && (
                <span className="profile-field-error">{fieldErrors.currentPassword}</span>
              )}
            </div>

            <div className={`profile-field ${fieldErrors.newPassword ? "has-error" : ""}`}>
              <label htmlFor="profile-new-password">New password</label>
              <div className="profile-password-wrap">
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
                />
                <button
                  type="button"
                  className="profile-password-toggle"
                  onClick={() => setShowNewPass((v) => !v)}
                  aria-label="Toggle new password visibility"
                >
                  {showNewPass ? <FiEyeOff size={17} /> : <FiEye size={17} />}
                </button>
              </div>
              {fieldErrors.newPassword && (
                <span className="profile-field-error">{fieldErrors.newPassword}</span>
              )}
            </div>

            <div className={`profile-field ${fieldErrors.confirmPassword ? "has-error" : ""}`}>
              <label htmlFor="profile-confirm-password">Confirm new password</label>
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
              />
              {fieldErrors.confirmPassword && (
                <span className="profile-field-error">{fieldErrors.confirmPassword}</span>
              )}
            </div>

            <button type="submit" className="profile-submit profile-submit--secondary" disabled={loading}>
              Update password
            </button>
          </form>
        </section>
      </div>
    </main>
  );
}
