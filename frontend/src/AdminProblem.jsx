import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "./api";
import "./Admin.css";

export default function AdminProblem() {
    const { id } = useParams();
    const [problem, setProblem] = useState(null);
    const [tests, setTests] = useState([]);
    const [message, setMessage] = useState("");
    const [input, setInput] = useState("");
    const [expectedOutput, setExpectedOutput] = useState("");
    const [isVisible, setIsVisible] = useState(false);

    useEffect(() => {
        Promise.all([
            api(`/problems/${id}`),
            api(`/admin/problems/${id}/test-cases/`),
        ])
        .then(([problemData, testData]) => {
            setProblem(problemData);
            setTests(testData);
        })
        .catch((err) => setMessage(err.message));
    }, [id]);

    async function handleAddTest(e) {
        e.preventDefault();
        setMessage("");
        try {
            const test = await api(`/problems/${id}/test-cases/`, {
            method: "POST",
            body: JSON.stringify({
                input,
                expected_output: expectedOutput,
                is_visible: isVisible,
            }),
            });
            setTests([...tests,test]);
            setInput("");
            setExpectedOutput("");
            setIsVisible(false);
        } catch (err) {
            setMessage(err.message);
        }
        }

    async function toggleVisible() {
        setMessage("");
        try {
            const updated = await api(`/problems/${id}`, {
                method: "PUT",
                body: JSON.stringify({ ...problem, is_visible: !problem.is_visible }),
            });
            setProblem(updated);
        } catch (err) {
            setMessage(err.message);
        }
    }

    if (!problem) return <p>{message || "Loading..."}</p>;

    return (
        <div className="panel">
            <Link to="/admin">Back to admin</Link>
            <h2>{problem.title}</h2>
            <label className="switch">
                Public
                <input
                    type="checkbox"
                    checked={problem.is_visible}
                    onChange={toggleVisible}
                />
            </label>
            <h3>Test cases ({tests.length})</h3>
            <ul className="admin-list">
                {tests.map((t) => (
                    <li key={t.id}>
                        <pre>{t.input}</pre>
                        <pre>{t.expected_output}</pre>
                        <span>{t.is_visible ? "Example" : "Hidden"}</span>
                    </li>
                ))}
            </ul>
            <form className="admin-form" onSubmit={handleAddTest}>
                <h3>Add test case</h3>
                <label>Input
                    <textarea value={input} onChange={(e) => setInput(e.target.value)} rows={4} />
                </label>
                <label>Expected output
                    <textarea value={expectedOutput} onChange={(e) => setExpectedOutput(e.target.value)} rows={4} required />
                </label>
                <label className="switch">Show as example
                    <input type="checkbox" checked={isVisible} onChange={(e) => setIsVisible(e.target.checked)} />
                </label>
                <button type="submit">Add</button>
                {message && <p>{message}</p>}
                </form>
        </div>
    );
}