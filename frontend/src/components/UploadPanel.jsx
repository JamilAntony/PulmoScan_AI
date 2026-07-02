import { useRef, useState } from "react";
import { IconUpload, IconShield, IconDocument } from "./Icons.jsx";

const FORMATOS = ".jpg,.jpeg,.png,.bmp,.webp,.dcm,.dicom";

export default function UploadPanel({ file, previewUrl, onFile, onClear, onAnalyze, loading }) {
  const inputRef = useRef(null);
  const [dragover, setDragover] = useState(false);

  const esDicom = file && /\.(dcm|dicom)$/i.test(file.name);

  function handleClear() {
    if (inputRef.current) inputRef.current.value = "";
    onClear();
  }

  return (
    <section className="panel">
      <div className="panel-title">
        <span className="step">1</span>
        <h2>Cargar radiografía de tórax</h2>
      </div>

      <div
        className={`dropzone${dragover ? " dragover" : ""}`}
        role="button"
        tabIndex={0}
        onClick={() => inputRef.current?.click()}
        onKeyDown={(e) => {
          if (e.key === "Enter" || e.key === " ") inputRef.current?.click();
        }}
        onDragOver={(e) => {
          e.preventDefault();
          setDragover(true);
        }}
        onDragLeave={() => setDragover(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragover(false);
          onFile(e.dataTransfer.files[0]);
        }}
      >
        <input
          ref={inputRef}
          type="file"
          accept={FORMATOS}
          hidden
          onChange={(e) => onFile(e.target.files[0])}
        />

        {previewUrl ? (
          <img className="preview-img" src={previewUrl} alt="Vista previa de la radiografía" />
        ) : (
          <div className="dz-placeholder">
            <div className="dz-icon">{esDicom ? <IconDocument /> : <IconUpload />}</div>
            {esDicom ? (
              <p>
                <strong>{file.name}</strong>
                <br />
                Archivo DICOM listo para el análisis
              </p>
            ) : (
              <p>
                <strong>Arrastre y suelte</strong> la imagen aquí, o haga clic para
                seleccionarla
              </p>
            )}
            <p className="dz-formats">Formatos: JPG, PNG, BMP, WEBP, DICOM (.dcm) · Máximo 30 MB</p>
          </div>
        )}
      </div>

      {file && !esDicom && <p className="file-name">{file.name}</p>}

      <div className="actions">
        <button className="btn btn-primary" disabled={!file || loading} onClick={onAnalyze}>
          {loading ? "Analizando..." : "Analizar radiografía"}
        </button>
        {file && (
          <button className="btn btn-secondary" onClick={handleClear} disabled={loading}>
            Limpiar
          </button>
        )}
      </div>

      <p className="privacy-note">
        <IconShield />
        La imagen se procesa en memoria y no se almacena en ningún servidor.
      </p>
    </section>
  );
}
