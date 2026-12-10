import { useEffect, useState } from "react";
import { api } from "./api";

export default function Problems() {
  const [problems, setProblems] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    api("/problems/").then(setProblems).catch((err) => setError(err.message));
  }, []);

  if (error) return <p>{error}</p>;

  return (
    <ul>
      {problems.map((p) => (
        <li key={p.id}>
          {p.title} ({p.difficulty})
        </li>
      ))}
    </ul>
  );
}