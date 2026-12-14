import { useState, useEffect } from "react";
import { Routes, Route, Navigate } from "react-router-dom";
import Login from "./Login";
import Register from "./Register";
import Problems from "./Problems";
import Problem from "./Problem";

export default function App() {
  const [loggedIn, setLoggedIn] = useState(!!localStorage.getItem("token"));

  useEffect(() => {
    const handleExpired = () => setLoggedIn(false);
    window.addEventListener("auth-expired", handleExpired);
    return () => window.removeEventListener("auth-expired", handleExpired);
  }, []);

  function logout() {
    localStorage.removeItem("token");
    setLoggedIn(false);
  }

  if (!loggedIn) {
    return (
      <Routes>
        <Route path="/register" element={<Register />} />
        <Route path="*" element={<Login onLogin={() => setLoggedIn(true)} />} />
      </Routes>
    );
  }

  return (
    <>
      <button onClick={logout}>Log out</button>
      <Routes>
        <Route path="/" element={<Problems />} />
        <Route path="/problems/:id" element={<Problem />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </>
  );
}
