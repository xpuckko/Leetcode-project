import { useState, useEffect } from "react";
import { Routes, Route, Navigate, Link } from "react-router-dom";
import Login from "./Login";
import Register from "./Register";
import Problems from "./Problems";
import Problem from "./Problem";
import "./App.css";
import Admin from "./Admin";
import { api } from "./api";
import AdminProblem from "./AdminProblem"

export default function App() {
  const [loggedIn, setLoggedIn] = useState(!!localStorage.getItem("token"));
  const [user, setUser] = useState(null)
  useEffect(() => {
    const handleExpired = () =>{ 
      setLoggedIn(false);
      setUser(null);
    }
    window.addEventListener("auth-expired", handleExpired);
    return () => window.removeEventListener("auth-expired", handleExpired);
  }, []);

  useEffect(() => {
    if(!loggedIn) return;
    api("/users/me").then(setUser).catch(console.error);
  }, [loggedIn]);

  function logout() {
    localStorage.removeItem("token");
    setLoggedIn(false);
    setUser(null);
  }

  function adminOnly(page) {
  if (!user) return <p>Loading...</p>;
  if (user.role !== "admin") return <Navigate to="/" replace />;
  return page;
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
      <header className="topbar">
        <Link to="/" className="topbar-name">Verdict</Link>
        <div className="topbar-right">
          {user?.role==="admin" && <Link to="/admin">Admin</Link>}
          <button onClick={logout}>Log out</button>
        </div>
      </header>
      <Routes>
        <Route path="/" element={<Problems />} />
        <Route path="/problems/:id" element={<Problem />} />
        <Route path="/admin" element={adminOnly(<Admin />)} />
        <Route path="/admin/problems/:id" element={adminOnly(<AdminProblem />)} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </>
  );
}

