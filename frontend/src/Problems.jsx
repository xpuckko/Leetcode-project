import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "./api";
import "./Problems.css";

export default function Problems() {
  const [problems, setProblems] = useState([]);
  const [error, setError] = useState("");
  const navigate = useNavigate();

  useEffect(() => {
    api("/problems/").then(setProblems).catch((err) => setError(err.message));
  }, []);

  if (error) return <p>{error}</p>;

  return (
    <>
      <h1>Problems</h1>
      <table className="problems-table">
        <thead>
          <tr>
            <th>#</th>
            <th>Title</th>
            <th>Difficulty</th>
          </tr>
        </thead>
        <tbody>
          {problems.map((p, i) => (
            <tr key={p.id} onClick={() => navigate(`/problems/${p.id}`)}>
              <td>{i + 1}</td>
              <td>
                <Link to={`/problems/${p.id}`} onClick={(e) => e.stopPropagation()}>
                  {p.title}
                </Link>
              </td>
              <td className={`difficulty difficulty-${p.difficulty}`}>{p.difficulty}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </>
  );
}

