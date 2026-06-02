import { useState } from "react";
import { FiEye, FiEyeOff } from "react-icons/fi";
import "./Signup.css"; 

export default function SigninPage() {
  // Changed state key from email to username
  const [credentials, setCredentials] = useState({ username: "", password: "" });
  const [errors, setErrors] = useState({});
  const [showPass, setShowPass] = useState(false);
  const [loading, setLoading] = useState(false);

  // Updated validation logic for a raw username string
  const validate = () => {
    const e = {};
    if (!credentials.username.trim()) {
      e.username = "Username is required";
    }
    if (!credentials.password) {
      e.password = "Password is required";
    }
    return e;
  };

  const handleSignIn = async (e) => {
    e.preventDefault();
    const eValidation = validate();
    if (Object.keys(eValidation).length > 0) {
      setErrors(eValidation);
      return;
    }

    setErrors({});
    setLoading(true);
    
    try {
      const formData = new URLSearchParams();
      // Passing the actual username value now
      formData.append("username", credentials.username); 
      formData.append("password", credentials.password);

      const response = await fetch("http://localhost:8000/auth/token", {
        method: "POST",
        headers: {
          "Content-Type": "application/x-www-form-urlencoded",
        },
        body: formData,
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Invalid login credentials.");
      }

      localStorage.setItem("access_token", data.access_token);
      localStorage.setItem("token_type", data.token_type);

      try {
        const cached = JSON.parse(localStorage.getItem("sentix_user_profile") || "{}");
        localStorage.setItem(
          "sentix_user_profile",
          JSON.stringify({
            ...cached,
            username: credentials.username,
          }),
        );
      } catch {
        // ignore cache merge errors
      }

      alert("Welcome back to Sentix! Redirecting to your feed...");
      window.location.href = "/"; 

    } catch (err) {
      setErrors({ server: err.message });
    } finally {
      setLoading(false);
    }
  };

  const handleChange = (field, value) => {
    setCredentials((prev) => ({ ...prev, [field]: value }));
    if (errors[field] || errors.server) {
      setErrors((prev) => ({ ...prev, [field]: "", server: "" }));
    }
  };

  return (
    <div className="signup-root">
      <div className="signup-bg">
        <div className="bg-reel bg-reel-1" />
        <div className="bg-reel bg-reel-2" />
        <div className="bg-reel bg-reel-3" />
        <div className="bg-grain" />
      </div>

      <div className="signup-container" style={{ marginTop: "40px" }}>
        <div className="signup-logo">
          <span className="logo-text">Sentix</span>
        </div>

        <div className="step-card">
          <form onSubmit={handleSignIn} className="step-content">
            <div className="step-header">
              <h2>
                <span className="accent-word">Welcome back</span>
              </h2>
              <p>Your personal cinematic universe is waiting.</p>
              <p className="signin-link">
                New to Sentix?&nbsp;<a href="/signup">Create an account</a>
              </p>
            </div>

            {/*Swapped out Email field completely for Username */}
            <div className={`input-group ${errors.username ? "has-error" : ""}`}>
              <label htmlFor="username">Username</label>
              <input
                id="username"
                type="text"
                placeholder="Enter your username"
                value={credentials.username}
                onChange={(e) => handleChange("username", e.target.value)}
                autoComplete="username"
                disabled={loading}
              />
              {errors.username && <span className="error-msg">{errors.username}</span>}
            </div>

            {/* Password Field */}
            <div className={`input-group ${errors.password ? "has-error" : ""}`}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <label htmlFor="password">Password</label>
              </div>
              <div className="password-wrap">
                <input
                  id="password"
                  type={showPass ? "text" : "password"}
                  placeholder="Enter your password"
                  value={credentials.password}
                  onChange={(e) => handleChange("password", e.target.value)}
                  autoComplete="current-password"
                  disabled={loading}
                />
                <button
                  type="button"
                  className="toggle-pass"
                  onClick={() => setShowPass((v) => !v)}
                  aria-label="Toggle password visibility"
                  disabled={loading}
                >
                  {showPass ? (
                    <FiEyeOff size={18} color="var(--text-secondary)" />
                  ) : (
                    <FiEye size={18} color="var(--text-secondary)" />
                  )}
                </button>
              </div>
              {errors.password && <span className="error-msg">{errors.password}</span>}
            </div>

            {errors.server && <p className="error-msg inline-error" style={{ marginTop: "10px" }}>{errors.server}</p>}

            <button 
              type="submit" 
              className={`btn-primary ${loading ? "loading" : ""}`} 
              disabled={loading}
            >
              {loading ? (
                <span className="spinner-wrap">
                  <span className="spinner" /> Verification in progress…
                </span>
              ) : (
                "Sign In"
              )}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}