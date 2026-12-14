import { useState } from "react";
import { Link } from "react-router-dom";
import { api } from "./api";

export default function Register() {
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [done, setDone] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    try {
      await api("/users/", {
        method: "POST",
        body: JSON.stringify({ username, email, password }),
      });
      setDone(true);
    } catch (err) {
      setError(err.message);
    }
  }

  if (done) {
    return (
      <>
        <p>Account created!</p>
        <Link to="/">Log in</Link>
      </>
    );
  }

  return (
    <form onSubmit={handleSubmit}>
      <h1>Register</h1>
      <input
        value={username}
        onChange={(e) => setUsername(e.target.value)}
        placeholder="Username (3-30 characters)"
        minLength={3}
        maxLength={30}
        required
      />
      <input
        type="email"
        value={email}
        onChange={(e) => setEmail(e.target.value)}
        placeholder="Email"
        required
      />
      <input
        type="password"
        value={password}
        onChange={(e) => setPassword(e.target.value)}
        placeholder="Password (at least 15 characters)"
        minLength={15}
        maxLength={128}
        required
      />
      <button type="submit">Register</button>
      {error && <p style={{ color: "red" }}>{error}</p>}
      <p>
        Already have an account? <Link to="/">Log in</Link>
      </p>
    </form>
  );
}

