import { generarInformePDF } from "../report.js";
import { IconDownload } from "./Icons.jsx";

const ETIQUETAS = {
  NORMAL: {
    titulo: "Radiografía normal",
    detalle: "No se identifican signos de neumonía en la imagen analizada.",
  },
  PNEUMONIA: {
    titulo: "Signos de neumonía detectados",
    detalle: "La imagen presenta patrones compatibles con neumonía.",
  },
  REVISION_HUMANA: {
    titulo: "Resultado no concluyente",
    detalle:
      "El sistema no alcanzó una confianza suficiente para emitir un resultado. Se recomienda la evaluación de un especialista.",
  },
};

function tonoPorConfianza(conf, revision) {
  if (revision) return "danger";
  if (conf > 0.7) return "success";
  if (conf >= 0.5) return "warning";
  return "danger";
}

function FilaProb({ nombre, valor }) {
  return (
    <div className="prob-row">
      <span>{nombre === "PNEUMONIA" ? "Neumonía" : nombre === "NORMAL" ? "Normal" : nombre}</span>
      <strong>{(valor * 100).toFixed(1)} %</strong>
    </div>
  );
}

export default function ResultPanel({ result, loading, error, info, previewUrl, fileName }) {
  return (
    <section className="panel">
      <div className="panel-title">
        <span className="step">2</span>
        <h2>Resultado del análisis</h2>
      </div>

      {loading && (
        <div className="loading-state">
          <div className="spinner" />
          <p>Ejecutando el circuito cuántico PEQML...</p>
        </div>
      )}

      {!loading && error && <div className="error-box">{error}</div>}

      {!loading && !error && !result && (
        <p className="empty-state">
          Aún no hay resultados. Cargue una radiografía de tórax para iniciar el análisis.
        </p>
      )}

      {!loading && !error && result && (
        <Resultado r={result} info={info} previewUrl={previewUrl} fileName={fileName} />
      )}
    </section>
  );
}

function Resultado({ r, info, previewUrl, fileName }) {
  const revision = r.revision_humana_requerida;
  const tono = tonoPorConfianza(r.confianza, revision);
  const usoResnet = r.tiempos.resnet_ms !== null;

  const etiqueta = ETIQUETAS[r.diagnostico] || { titulo: r.diagnostico, detalle: "" };

  return (
    <div>
      <div className={`diag-card ${tono}`}>
        <span className="diag-kicker">Análisis completado · Diagnóstico</span>
        <div className="diag-header">
          <span className={`diag-label text-${tono}`}>{etiqueta.titulo}</span>
          <span className={`diag-conf text-${tono}`}>
            {(r.confianza * 100).toFixed(1)} % de confianza
          </span>
        </div>
        {etiqueta.detalle && <p className="diag-detalle">{etiqueta.detalle}</p>}
        <div className="conf-track">
          <div
            className={`conf-fill ${tono}`}
            style={{ width: `${(r.confianza * 100).toFixed(1)}%` }}
          />
        </div>
        <p className="diag-model">
          {r.modelo_usado
            ? `Modelo utilizado: ${r.modelo_usado}`
            : "Ningún modelo alcanzó el umbral de confianza establecido."}
        </p>
        {r.alerta && <div className="alert-box">{r.alerta}</div>}
      </div>

      <div className="detail-grid">
        <div className="detail-box">
          <h3>Probabilidades por clase</h3>
          {revision ? (
            Object.entries(r.probabilidades).map(([modelo, probs]) => (
              <div key={modelo}>
                <div className="prob-row">
                  <span className="model-name">{modelo}</span>
                </div>
                {Object.entries(probs).map(([clase, p]) => (
                  <FilaProb key={modelo + clase} nombre={clase} valor={p} />
                ))}
              </div>
            ))
          ) : (
            Object.entries(r.probabilidades).map(([clase, p]) => (
              <FilaProb key={clase} nombre={clase} valor={p} />
            ))
          )}
        </div>

        <div className="detail-box">
          <h3>Cascada de decisión</h3>
          <ul className="pipeline">
            <li>
              <span className="chip">PEQML</span>
              <span className="status">
                {usoResnet
                  ? `Ejecutado; confianza insuficiente (${r.tiempos.peqml_ms} ms)`
                  : `Resultado aceptado (${r.tiempos.peqml_ms} ms)`}
              </span>
            </li>
            <li>
              <span className="chip">ResNet-18</span>
              <span className="status">
                {usoResnet
                  ? revision
                    ? `Ejecutado; confianza insuficiente (${r.tiempos.resnet_ms} ms)`
                    : `Verificación aceptada (${r.tiempos.resnet_ms} ms)`
                  : "No fue necesario"}
              </span>
            </li>
          </ul>
          <p className="total-time">Tiempo total de procesamiento: {r.tiempos.total_ms} ms</p>
        </div>
      </div>

      <div className="export-actions">
        <button
          className="btn btn-export"
          onClick={() => generarInformePDF({ result: r, info, previewUrl, fileName })}
        >
          <IconDownload size={17} />
          Exportar informe en PDF
        </button>
      </div>
    </div>
  );
}
