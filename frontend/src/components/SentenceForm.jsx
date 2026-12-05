import React from "react";

const examples = [
  "I Bapa pegawe kantor.",
  "Guru puniki wali kelas ring warsa puniki.",
  "Mbok titiang bidan ring puskesmas.",
];

export default function SentenceForm({ input, sentence, loading, onChange, onSubmit, onClear, onExample }) {
  return (
    <header className="hero">
      <div className="landscape" aria-hidden="true">
        <div className="meru"><i /><i /><i /><i /><i /></div>
        <div className="gate" />
      </div>
      <div className="container hero-content">
        <h1>Validator Kalimat Bahasa Bali Berpredikat NP</h1>
        <p className="subtitle">Pengimplementasian aturan CFG, konversi CNF dan algoritma CYK</p>
        <form className="input-panel" onSubmit={onSubmit} onReset={onClear}>
          <label htmlFor="sentence">Masukkan kalimat Bahasa Bali</label>
          <div className="input-row">
            <input
              id="sentence" ref={input} value={sentence}
              placeholder="I Bapa pegawe kantor." autoComplete="off" spellCheck={false}
              onChange={event => onChange(event.target.value)}
            />
            <button className="button primary" type="submit" disabled={loading}>
              <span className="play" aria-hidden="true" />Periksa Kalimat
            </button>
            <button className="button clear" type="reset">
              <span className="reset" aria-hidden="true">↻</span>Hapus
            </button>
          </div>
          <div className="examples">
            <span>Contoh:</span>
            {examples.map(example => (
              <button key={example} className="example" type="button" disabled={loading}
                      onClick={() => onExample(example)}>
                {example}
              </button>
            ))}
          </div>
        </form>
      </div>
    </header>
  );
}
