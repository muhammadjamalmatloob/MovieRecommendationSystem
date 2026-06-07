import { useState } from "react";
import { FiEye, FiEyeOff } from "react-icons/fi";
import { Link } from "react-router-dom";

export default function StepOne({ data, update, onNext }) {
  const [errors, setErrors] = useState({});
  const [showPass, setShowPass] = useState(false);
  const [showConfirmPass, setShowConfirmPass] = useState(false);

  const validate = () => {
    const e = {};

    if (!data.firstName?.trim()) {
      e.firstName = "First name is required";
    } else if (!/^[a-zA-Z][a-zA-Z\s'-]*$/.test(data.firstName.trim())) {
      e.firstName = "Use letters only";
    }

    if (!data.lastName?.trim()) {
      e.lastName = "Last name is required";
    } else if (!/^[a-zA-Z][a-zA-Z\s'-]*$/.test(data.lastName.trim())) {
      e.lastName = "Use letters only";
    }

    // 🌟 Updated validation check to reject spaces anywhere in the username
    if (!data.name.trim()) {
      e.name = "Username is required";
    } else if (/\s/.test(data.name)) {
      e.name = "Username cannot contain spaces";
    }

    if (!data.email.match(/^[^\s@]+@[^\s@]+\.[^\s@]+$/))
      e.email = "Enter a valid email address";
    if (data.password.length < 8)
      e.password = "Password must be at least 8 characters";
    
    if (!data.confirmPassword) {
      e.confirmPassword = "Please confirm your password";
    } else if (data.password !== data.confirmPassword) {
      e.confirmPassword = "Passwords do not match";
    }
    return e;
  };

  const handleNext = () => {
    const e = validate();
    if (Object.keys(e).length > 0) {
      setErrors(e);
      return;
    }
    onNext();
  };

  const field = (name, label, type = "text", placeholder = "") => (
    <div className={`input-group ${errors[name] ? "has-error" : ""}`}>
      <label htmlFor={name}>{label}</label>
      <input
        id={name}
        type={type}
        placeholder={placeholder}
        value={data[name] ?? ""}

        // 🌟 1. Catch the exact moment they press the spacebar
        onKeyDown={(e) => {
          if (name === "name" && e.key === " ") {
            setErrors((prev) => ({
              ...prev,
              name: "Spaces are not allowed in usernames"
            }));
          }
        }}

        onChange={(e) => {
          let val = e.target.value;
          
          // Real-time space stripping fallback (handles copy-pasting text with spaces)
          if (name === "name") {
            val = val.replace(/\s/g, "");
          }

          update({ [name]: val });
          
          // 🌟 2. Only clear the error if they typed a valid non-space character
          if (name !== "name" || !/\s/.test(e.target.value)) {
            setErrors((prev) => ({ ...prev, [name]: "" }));
          }
        }}
        autoComplete={name === "password" ? "new-password" : name}
      />
      {errors[name] && <span className="error-msg">{errors[name]}</span>}
    </div>
  );

  return (
    <div className="step-content">
      <div className="step-header">
        <h2>
          <span className="accent-word">Create your account</span>
        </h2>
        <p>Your personal movie universe starts here. It takes 30 seconds.</p>
        <p className="signin-link">
          Already have an account?&nbsp;<Link to="/login">Sign in</Link>
        </p>
      </div>

      <div className="signup-name-row">
        <div className={`input-group ${errors.firstName ? "has-error" : ""}`}>
          <label htmlFor="firstName">First Name</label>
          <input
            id="firstName"
            type="text"
            placeholder="John"
            value={data.firstName ?? ""}
            onChange={(e) => {
              update({ firstName: e.target.value });
              setErrors((prev) => ({ ...prev, firstName: "" }));
            }}
            autoComplete="given-name"
          />
          {errors.firstName && <span className="error-msg">{errors.firstName}</span>}
        </div>

        <div className={`input-group ${errors.lastName ? "has-error" : ""}`}>
          <label htmlFor="lastName">Last Name</label>
          <input
            id="lastName"
            type="text"
            placeholder="Doe"
            value={data.lastName ?? ""}
            onChange={(e) => {
              update({ lastName: e.target.value });
              setErrors((prev) => ({ ...prev, lastName: "" }));
            }}
            autoComplete="family-name"
          />
          {errors.lastName && <span className="error-msg">{errors.lastName}</span>}
        </div>
      </div>

      {field("name", "Username", "text", "johndoe")}
      {field("email", "Email Address", "email", "john@example.com")}

      {/* Password with strength meter */}
      <div className={`input-group ${errors.password ? "has-error" : ""}`}>
        <label htmlFor="password">Password</label>
        <div className="password-wrap">
          <input
            id="password"
            type={showPass ? "text" : "password"}
            placeholder="Min. 8 characters"
            value={data.password}
            onChange={(e) => {
              update({ password: e.target.value });
              setErrors((prev) => ({ ...prev, password: "", confirmPassword: "" }));
            }}
            autoComplete="new-password"
          />
          <button
            type="button"
            className="toggle-pass"
            onClick={() => setShowPass((v) => !v)}
            aria-label="Toggle password visibility"
          >
            {showPass ? (
              <FiEyeOff size={18} color="var(--text-secondary)" />
            ) : (
              <FiEye size={18} color="var(--text-secondary)" />
            )}
          </button>
        </div>
        {errors.password && (
          <span className="error-msg">{errors.password}</span>
        )}
        {data.password && <PasswordStrength password={data.password} />}
      </div>

      {/* Confirm Password Input Block */}
      <div className={`input-group ${errors.confirmPassword ? "has-error" : ""}`}>
        <label htmlFor="confirmPassword">Confirm Password</label>
        <div className="password-wrap">
          <input
            id="confirmPassword"
            type={showConfirmPass ? "text" : "password"}
            placeholder="Repeat your password"
            value={data.confirmPassword}
            onChange={(e) => {
              update({ confirmPassword: e.target.value });
              setErrors((prev) => ({ ...prev, confirmPassword: "" }));
            }}
            autoComplete="new-password"
          />
          <button
            type="button"
            className="toggle-pass"
            onClick={() => setShowConfirmPass((v) => !v)}
            aria-label="Toggle confirm password visibility"
          >
            {showConfirmPass ? (
              <FiEyeOff size={18} color="var(--text-secondary)" />
            ) : (
              <FiEye size={18} color="var(--text-secondary)" />
            )}
          </button>
        </div>
        {errors.confirmPassword && (
          <span className="error-msg">{errors.confirmPassword}</span>
        )}
      </div>

      <button className="btn-primary" onClick={handleNext} style={{ marginTop: "10px" }}>
        Continue →
      </button>
    </div>
  );
}

function PasswordStrength({ password }) {
  const score =
    (password.length >= 8 ? 1 : 0) +
    (/[A-Z]/.test(password) ? 1 : 0) +
    (/[0-9]/.test(password) ? 1 : 0) +
    (/[^A-Za-z0-9]/.test(password) ? 1 : 0);

  const labels = ["", "Weak", "Fair", "Good", "Strong"];
  const colors = ["", "#ff4060", "#ffbe0b", "#c77dff", "#0bf0a8"];

  return (
    <div className="password-strength">
      <div className="strength-bars">
        {[1, 2, 3, 4].map((i) => (
          <div
            key={i}
            className="strength-bar"
            style={{
              background:
                i <= score ? colors[score] : "rgba(255,255,255,0.07)",
            }}
          />
        ))}
      </div>
      <span className="strength-label" style={{ color: colors[score] }}>
        {labels[score]}
      </span>
    </div>
  );
}