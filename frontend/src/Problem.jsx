import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "./api";

export default function Problem() {
  const { id } = useParams();
  const [problem, setProblem] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api(`/problems/${id}`)
      .then(setProblem)
      .catch((err) => setError(err.message));
  }, [id]);

  if (error) {
    return (
      <>
        <p>{error}</p>
        <Link to="/">Back to problems</Link>
      </>
    );
  }

  if (!problem) return <p>Loading...</p>;

  return (
    <>
      <Link to="/">Back to problems</Link>
      <h1>{problem.title}</h1>
      <p>Difficulty: {problem.difficulty}</p>
      <p>
        Time limit: {problem.time_limit_sec}s · Memory limit:{" "}
        {Math.round(problem.memory_limit_kb / 1024)} MB
      </p>
      <p>{problem.description}</p>
    </>
  );
}

