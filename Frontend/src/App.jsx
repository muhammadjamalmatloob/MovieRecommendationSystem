import { useMemo, useRef, useState } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { FiFilm as Film, FiPlay as Play, FiPlus as Plus, FiSearch as Search, FiStar as Star, FiUserPlus as UserPlus, FiUsers as Users, FiX as X } from "react-icons/fi";
import SignupPage from "./components/Signup/SignupPage.jsx";
import SigninPage from "./components/Signup/SigninPage.jsx";
import SentixApp from "./components/Sentix/SentixApp";
import "./App.css";
function App() {
  return (
    <Routes>
      <Route path="/" element={<SentixApp />} />
      <Route path="/signup" element={<SignupPage />} />
      <Route path="/login" element={<SigninPage />} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default App;
