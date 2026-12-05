const apiUrl = (import.meta.env.VITE_API_URL?.trim() || "http://127.0.0.1:8000")
  .replace(/\/+$/, "");

export async function parseSentence(sentence, signal) {
  let response;
  try {
    response = await fetch(`${apiUrl}/parse`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ sentence }),
      signal,
    });
  } catch (error) {
    if (signal.aborted) throw error;
    throw new Error("Backend tidak dapat dihubungi. Pastikan server Python berjalan.");
  }

  const result = await response.json().catch(() => null);
  if (!response.ok) {
    throw new Error(result?.diagnostic || "Backend gagal memeriksa kalimat. Coba lagi.");
  }
  if (typeof result?.accepted !== "boolean") {
    throw new Error("Format respons backend tidak dikenali.");
  }
  return result;
}
