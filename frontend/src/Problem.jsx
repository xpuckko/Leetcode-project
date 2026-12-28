import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import CodeMirror from "@uiw/react-codemirror";
import { python } from "@codemirror/lang-python";
import { api } from "./api";
import "./Problem.css";

export default function Problem() {
  const { id } = useParams();
  const [problem, setProblem] = useState(null);
  const [error, setError] = useState("");
  const [examples, setExamples] = useState([]);
  const [languages, setLanguages] = useState([]);
  const [language, setLanguage] = useState("");
  const [code, setCode] = useState("");
  const [submission, setSubmission] = useState(null)
  const [results, setResults] = useState([])

  useEffect(() => {
    api(`/problems/${id}`)
      .then(setProblem)
      .catch((err) => setError(err.message));
    
    api(`/problems/${id}/test-cases/`)
      .then(setExamples)
      .catch((err)=> setError(err.message));

    api("/languages/")
      .then(setLanguages)
      .catch((err) => setError(err.message));
  }, [id]);

  useEffect(() => {
    if (!submission) return;
    let timer;
    let stopped = false;

    async function check() {
      try {
        const data = await api(`/submissions/${submission.id}/results/`);
        if (stopped) return;
        setResults(data);
        if (data.some((r) => r. status === "pending")){
          timer = setTimeout(check,1000);
        }
      } catch(err) {
        if (!stopped) alert(err.message);
      }
    }

    check();
    return () => {
      stopped = true;
      clearTimeout(timer);
    };
  }, [submission]);

  async function handleSubmit(){
    try{
      const data = await api ("/submissions/", {
        method: "POST",
        body: JSON.stringify({
          problem_id: id,
          language_slug: language,
          source_code: code
        }),
      });
      setResults([]);
      setSubmission(data);
    } catch(err){
      alert(err.message);
    }
  }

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
      <div className="problem-page">
        <div className="panel">
          <h1>{problem.title}</h1>
          <p className={`difficulty difficulty-${problem.difficulty}`}>{problem.difficulty}</p>
          <p className="limits">
            Time limit: {problem.time_limit_sec}s · Memory limit:{" "}
            {Math.round(problem.memory_limit_kb / 1024)} MB
          </p>
          <p>{problem.description}</p>
          {examples.map((ex, i) => (
            <div key={ex.id}>
              <h3>Example {i + 1}</h3>
              <p>Input:</p>
              <pre>{ex.input}</pre>
              <p>Expected output:</p>
              <pre>{ex.expected_output}</pre>
            </div>
          ))}
        </div>
        <div className="panel">
          <div className="toolbar">
            <select value={language} onChange={(e) => setLanguage(e.target.value)}>
              <option value="">Choose a language</option>
              {languages.map((l) => (
                <option key={l.slug} value={l.slug}>
                  {l.name}
                </option>
              ))}
            </select>
            <button onClick={handleSubmit} disabled={!language || !code}>
              Submit
            </button>
          </div>
          <CodeMirror
            value={code}
            height="400px"
            theme="dark"
            extensions={[python()]}
            onChange={(value) => setCode(value)}
          />
          {results.map((r, i) => (
            <div key={r.test_case_id} className={`result result-${r.status}`}>
              <p>Test {i + 1}: {r.status.replaceAll("_", " ")}</p>
              {r.error_message && <pre>{r.error_message}</pre>}
            </div>
          ))}
        </div>
      </div>
    </>
  );
}

