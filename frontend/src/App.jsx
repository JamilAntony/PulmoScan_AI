import { useEffect, useState } from "react";
import Header from "./components/Header.jsx";
import UploadPanel from "./components/UploadPanel.jsx";
import ResultPanel from "./components/ResultPanel.jsx";
import QuantumPanel from "./components/QuantumPanel.jsx";
import Footer from "./components/Footer.jsx";

const API = "/api";

export default function App() {
  const [file, setFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);
  const [info, setInfo] = useState(null);

  useEffect(() => {
    fetch(`${API}/info`)
      .then((res) => res.json())
      .then(setInfo)
      .catch(() => setInfo(undefined));
  }, []);

  function handleFile(f) {
    setFile(f);
    setResult(null);
    setError(null);
    if (f && !/\.(dcm|dicom)$/i.test(f.name)) {
      const reader = new FileReader();
      reader.onload = (e) => setPreviewUrl(e.target.result);
      reader.readAsDataURL(f);
    } else {
      setPreviewUrl(null);
    }
  }

  function handleClear() {
    setFile(null);
    setPreviewUrl(null);
    setResult(null);
    setError(null);
  }

  async function handleAnalyze() {
    if (!file || loading) return;
    setLoading(true);
    setResult(null);
    setError(null);

    const form = new FormData();
    form.append("imagen", file);

    try {
      const res = await fetch(`${API}/diagnosticar`, { method: "POST", body: form });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Error del servidor");
      setResult(data);
    } catch (err) {
      setError(err.message || "No se pudo conectar con el servidor.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <>
      <Header />
      <main>
        <UploadPanel
          file={file}
          previewUrl={previewUrl}
          onFile={handleFile}
          onClear={handleClear}
          onAnalyze={handleAnalyze}
          loading={loading}
        />
        <ResultPanel
          result={result}
          loading={loading}
          error={error}
          info={info}
          previewUrl={previewUrl}
          fileName={file?.name}
        />
        <QuantumPanel info={info} />
      </main>
      <Footer />
    </>
  );
}
