
import { useEffect, useState } from "react";
import "./App.css";

function App() {
  const [health, setHealth] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    fetch("http://127.0.0.1:8000/api/v1/health")
      .then((response) => {
        if (!response.ok) {
          throw new Error("Backend connection failed");
        }
        return response.json();
      })
      .then((data) => setHealth(data))
      .catch((err) => setError(err.message));
  }, []);

  return (
    <main className="container">
      <h1>Enterprise AI Knowledge Intelligence</h1>
      <p>Platform foundation – Phase 1</p>

      <section className="status-card">
        <h2>Backend Connection</h2>

        {health ? (
          <>
            <p className="success">● Connected</p>
            <p>Status: {health.status}</p>
            <p>Backend: {health.backend}</p>
          </>
        ) : error ? (
          <p className="error">{error}</p>
        ) : (
          <p>Checking backend connection...</p>
        )}
      </section>
    </main>
  );
}

export default App;
