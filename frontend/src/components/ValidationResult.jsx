import React from "react";

function Fact({ icon, label, children }) {
  return (
    <div className="fact">
      <dt><span className="fact-icon" aria-hidden="true">{icon}</span>{label}</dt>
      <dd>{children}</dd>
    </div>
  );
}

function Chips({ items, categories = false }) {
  return (
    <div className={categories ? "chips categories" : "chips"}>
      {items.map((item, i) => <span className="chip" key={i}>{item ?? "Tidak dikenal"}</span>)}
    </div>
  );
}

const functions = { S: "Subjek", P: "Predikat", Ket: "Keterangan" };

export default function ValidationResult({ result }) {
  const tree = result.accepted ? result.parse_tree : null;
  return (
    <div className="results">
      <section className="card result-card" aria-label="Hasil validasi">
        <div className={result.accepted ? "status" : "status rejected"} role="status">
          <span className="status-icon" aria-hidden="true">{result.accepted ? "✓" : "×"}</span>
          <div>
            <h2>{result.accepted ? "DITERIMA" : "DITOLAK"}</h2>
            {result.accepted
              ? <p>Kalimat sesuai dengan pola kalimat berpredikat NP.</p>
              : result.diagnostic && <p>{result.diagnostic}</p>}
          </div>
        </div>
        <dl className="facts">
          <Fact icon="▤" label="Kalimat">{result.sentence}</Fact>
          {result.tokens?.length > 0 && (
            <Fact icon="≋" label="Tokenisasi"><Chips items={result.tokens} /></Fact>
          )}
          {result.word_categories?.length > 0 && (
            <Fact icon="◇" label="Kategori Kata"><Chips items={result.word_categories} categories /></Fact>
          )}
          {result.accepted && (
            <>
              <Fact icon="⊞" label="Pola Kalimat">{result.pattern}</Fact>
              <Fact icon="☷" label="Segmentasi Fungsi">
                <div className="segments">
                  {result.segments?.map(({ fungsi, teks, awal, akhir }) => (
                    <span key={fungsi}>
                      <strong>{fungsi} ({functions[fungsi]})</strong>: {teks} ({awal === akhir ? awal : `${awal}–${akhir}`})
                    </span>
                  ))}
                </div>
              </Fact>
              <Fact icon="▱" label="Kategori Predikat">
                {result.predicate_category === "NP" ? "NP (Frasa Nomina)" : result.predicate_category}
              </Fact>
            </>
          )}
        </dl>
      </section>
      <section className="card tree-card" aria-labelledby="tree-title">
        <h2 id="tree-title"><span className="tree-icon" aria-hidden="true"><i /><i /><i /></span>Parse Tree</h2>
        {tree
          ? <pre tabIndex={0} aria-label="Pohon sintaksis">{tree}</pre>
          : <p className="tree-empty">Pohon sintaksis tidak tersedia.</p>}
      </section>
    </div>
  );
}
