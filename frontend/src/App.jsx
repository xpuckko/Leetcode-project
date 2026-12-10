import { useState } from "react";
import Login from "./Login";
import Problems from "./Problems";

export default function App() {
  const [loggedIn, setLoggedIn] = useState(!!localStorage.getItem("token"));

  function logout() {
    localStorage.removeItem("token");
    setLoggedIn(false);
  }

  if (!loggedIn) return <Login onLogin={() => setLoggedIn(true)} />;

  return (
    <>
      <button onClick={logout}>Log out</button>
      <Problems />
    </>
  );
}
