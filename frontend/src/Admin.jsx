import { api } from "./api";
import "./Admin.css";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

export default function Admin(){
    const [title, setTitle] = useState("");
    const [description, setDescription] = useState("");
    const [difficulty, setDifficulty] = useState("easy");
    const [timeLimit, setTimeLimit] = useState(2);
    const [memoryMb, setMemoryMb] = useState(128);
    const [message, setMessage] = useState("");
    const [problems, setProblems] = useState([]);

    useEffect(() => {
        api("/problems/")
            .then(setProblems)
            .catch((err) => setMessage(err.message));
    }, []);

    async function handleSubmit(e){
        e.preventDefault();
        setMessage("");
        try{
            const problem = await api("/problems/", {
                method: "POST",
                body: JSON.stringify({
                    title,
                    description,
                    difficulty,
                    time_limit_sec: Number(timeLimit),
                    memory_limit_kb: Number(1024*memoryMb),
                    is_visible: false,
                })
            });

            setMessage(`Created "${problem.title}"`);
            setProblems([...problems, problem]);
        } catch (err){
            setMessage(err.message);
        }
    }

    return (
        <div className="problem-page">
            <form className="admin-form" onSubmit={handleSubmit}>
                <h2>New problem</h2>
                <label>Title
                    <input value={title} onChange={(e) => setTitle(e.target.value)} maxLength={200} required />
                </label>

                <label>Description
                    <textarea value={description} onChange={(e) => setDescription(e.target.value)} rows={6} required />
                </label>

                <label>Difficulty
                    <select value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
                        <option value="easy">Easy</option>
                        <option value="medium">Medium</option>
                        <option value="hard">Hard</option>
                    </select>
                </label>

                <label>Time limit (seconds)
                    <input
                        type="number"
                        min="1"
                        max="15"
                        value={timeLimit}
                        onChange={(e) => setTimeLimit(e.target.value)}
                        required
                    /> 
                </label>

                <label>Memory limit (MB)
                    <input
                    type="number"
                    min="16"
                    max="500"
                    value={memoryMb}
                    onChange={(e) => setMemoryMb(e.target.value)}
                    required
                    />   
                </label>
                <button type="submit">Create</button>
                {message && <p>{message}</p>}
            </form>

            <div className="panel">
                <h2>All problems</h2>
                <ul className="admin-list">
                    {problems.map((p) => (
                        <li key={p.id}>
                            <Link to={`/admin/problems/${p.id}`}>{p.title}</Link>
                            <span>{p.is_visible ? "Published" : "Hidden"}</span>
                        </li>
                    ))}
                </ul>
            </div>
        </div>
    );
}

