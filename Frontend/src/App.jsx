import { Routes, Route, Navigate } from "react-router-dom";
import SignupPage from "./components/Signup/SignupPage";
import SigninPage from "./components/Signup/SigninPage"; // Ensure path matches your file

function App() {
  return (
    <Routes>
      {/* Root path defaults to signup */}
      <Route path="/" element={<Navigate to="/login" replace />} />

      <Route path="/signup" element={<SignupPage />} />
      <Route path="/login" element={<SigninPage />} />
    </Routes>
  );
}

export default App;