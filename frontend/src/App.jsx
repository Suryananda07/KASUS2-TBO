import React, { useRef, useState } from "react";
import SentenceForm from "./components/SentenceForm.jsx";
import ValidationResult from "./components/ValidationResult.jsx";
import { parseSentence } from "./services/parser.js";

export default function App() {
  const [sentence, setSentence] = useState("");
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const input = useRef(null);
  const request = useRef(null);

  async function check(text) {
    if (request.current) return;
    setError("");
    setResult(null);
    if (!text.trim()) {
      setError("Masukkan kalimat Bahasa Bali untuk diperiksa.");
      input.current.focus();
      return;
    }

    const controller = new AbortController();
    request.current = controller;
    setLoading(true);
    try {
      const data = await parseSentence(text, controller.signal);
      if (request.current === controller) setResult(data);
    } catch (failure) {
      if (request.current === controller) setError(failure.message);
    } finally {
      if (request.current === controller) {
        request.current = null;
        setLoading(false);
      }
    }
  }

  function clear(event) {
    event.preventDefault();
    request.current?.abort();
    request.current = null;
    setSentence("");
    setResult(null);
    setError("");
    setLoading(false);
    input.current.focus();
  }

  return (
    <>
      <SentenceForm
        input={input} sentence={sentence} loading={loading} onChange={setSentence}
        onSubmit={event => { event.preventDefault(); check(sentence); }}
        onClear={clear}
        onExample={example => { setSentence(example); check(example); }}
      />
      <main className="main">
        <div className="container" aria-busy={loading}>
          {loading && <p className="notice" role="status">Memeriksa kalimat…</p>}
          {error && <p className="notice error" role="alert">{error}</p>}
          {result && <ValidationResult result={result} />}
        </div>
      </main>
    </>
  );
}
