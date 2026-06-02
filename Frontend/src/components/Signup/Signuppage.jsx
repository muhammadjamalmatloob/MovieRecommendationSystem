import { useState } from "react";
import StepOne from "./StepOne.jsx";
import StepTwo from "./StepTwo.jsx";
import StepThree from "./StepThree.jsx";
import { seedUserProfileFromSignup } from "../../hooks/useUserProfile";
import "./Signup.css";

const TOTAL_STEPS = 3;

const STEP_META = [
  { label: "Account" },
  { label: "Preferences" },
  { label: "Your Taste" },
];

export default function SignupPage() {
  const [step, setStep] = useState(1);
  const [loading, setLoading] = useState(false);
  const [formData, setFormData] = useState({
    firstName: "",
    lastName: "",
    name: "",             // Acts as username on backend registration
    email: "",
    password: "",
    confirmPassword: "",  // 🌟 Added to capture validation data tracking
    genres: [],
    language: "en",
    era: "",
    likedMovies: [],
  });

  const updateData = (fields) =>
    setFormData((prev) => ({ ...prev, ...fields }));

  const nextStep = () => setStep((s) => Math.min(s + 1, TOTAL_STEPS));
  const prevStep = () => setStep((s) => Math.max(s - 1, 1));

  // 👑 FIX: Now reads directly from the master state 'formData'
  const handleSubmit = async () => {
    setLoading(true);
    try {
      // 1. Send application registration payload as JSON string to FastAPI
      const response = await fetch("http://localhost:8000/auth/", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          username: formData.name,
          email: formData.email,
          password: formData.password,
          confirm_password: formData.confirmPassword,
          first_name: formData.firstName.trim(),
          second_name: formData.lastName.trim(),
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        // Catches database constraint flags or formatting errors
        throw new Error(data.detail || "Registration failed. Please check inputs.");
      }

      seedUserProfileFromSignup({
        firstName: formData.firstName,
        lastName: formData.lastName,
        username: formData.name,
        email: formData.email,
      });

      alert("Account created successfully! Let's get you logged in.");
      window.location.href = "/login";

    } catch (err) {
      console.error("Signup error details:", err.message);
      alert(err.message); 
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="signup-root">
      {/* Cinematic background layers */}
      <div className="signup-bg">
        <div className="bg-reel bg-reel-1" />
        <div className="bg-reel bg-reel-2" />
        <div className="bg-reel bg-reel-3" />
        <div className="bg-grain" />
      </div>

      <div className="signup-container">
        {/* ── Logo ── */}
        <div className="signup-logo">
          <span className="logo-text">Sentix</span>
        </div>

        {/* ── Progress Stepper ── */}
        <div className="progress-wrap">
          {[1, 2, 3].map((s) => (
            <div
              key={s}
              className={`progress-step ${s <= step ? "active" : ""} ${
                s < step ? "done" : ""
              }`}
            >
              <div className="progress-dot">
                {s < step ? "✓" : s}
              </div>
              <span className="progress-label">{STEP_META[s - 1].label}</span>
            </div>
          ))}
          <div className="progress-line">
            <div
              className="progress-fill"
              style={{ width: `${((step - 1) / (TOTAL_STEPS - 1)) * 100}%` }}
            />
          </div>
        </div>

        {/* ── Step Card ── */}
        <div className="step-card">
          {step === 1 && (
            <StepOne data={formData} update={updateData} onNext={nextStep} />
          )}
          {step === 2 && (
            <StepTwo
              data={formData}
              update={updateData}
              onNext={nextStep}
              onBack={prevStep}
            />
          )}
          {step === 3 && (
            <StepThree
              data={formData}
              update={updateData}
              onSubmit={handleSubmit}
              onBack={prevStep}
              loading={loading} // Allows StepThree UI component to disable clicks while processing network request
            />
          )}
        </div>
      </div>
    </div>
  );
}