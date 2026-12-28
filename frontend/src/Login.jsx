import { useState } from "react";
import { Link } from "react-router-dom";
import { api } from "./api";
import "./Auth.css";

export default function Login({ onLogin }) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");

  async function handleSubmit(e) {
    e.preventDefault();
    try {
      const data = await api("/login", {
        method: "POST",
        body: JSON.stringify({ username, password }),
      });
      localStorage.setItem("token", data.access_token);
      onLogin();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <form className="auth-card" onSubmit={handleSubmit}>
      <p className="auth-name">Verdict</p>
      <h1>Log in</h1>
      <input value={username} onChange={(e) => setUsername(e.target.value)} placeholder="Username" />
      <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Password" />
      <button type="submit">Log in</button>
      {error && <p className="auth-error">{error}</p>}
      <p>
        No account? <Link to="/register">Register</Link>
      </p>
    </form>
  );
}

