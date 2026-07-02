export default function QuantumPanel({ info }) {
  const q = info?.modelo_principal?.cuantico;

  return (
    <section className="panel full-width">
      <div className="panel-title">
        <span className="step">3</span>
        <h2>Configuración cuántica desplegada</h2>
      </div>

      {!q ? (
        <p className="empty-state">
          {info === null
            ? "Cargando configuración..."
            : "No se pudo obtener la configuración desde la API."}
        </p>
      ) : (
        <>
          <div className="quantum-grid">
            <Item label="Número de qubits" value={q.n_qubits} />
            <Item label="Profundidad" value={`${q.profundidad_capas} capas`} />
            <Item label="Entrelazamiento" value={q.entrelazamiento.split(" (")[0]} />
            <Item label="Codificación" value={q.codificacion.split(" (")[0]} />
            <Item
              label="Parámetros PEQML"
              value={q.parametros_entrenables.toLocaleString("es-PE")}
            />
            <Item label="Simulador" value="lightning.qubit" />
          </div>
          <p className="q-note">{q.nota_investigacion}</p>
        </>
      )}
    </section>
  );
}

function Item({ label, value }) {
  return (
    <div className="q-item">
      <span className="q-label">{label}</span>
      <span className="q-value">{value}</span>
    </div>
  );
}
