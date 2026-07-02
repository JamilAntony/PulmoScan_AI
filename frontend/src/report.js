import { jsPDF } from "jspdf";

const AZUL = [20, 80, 140];
const GRIS = [91, 107, 127];
const NEGRO = [31, 41, 55];

const ETIQUETAS = {
  NORMAL: "Radiografia normal (sin signos de neumonia)",
  PNEUMONIA: "Signos de neumonia detectados",
  REVISION_HUMANA: "Resultado no concluyente - revision por especialista",
};

const NOMBRE_CLASE = { NORMAL: "Normal", PNEUMONIA: "Neumonia" };

/**
 * Genera un informe PDF del diagnóstico. Todo ocurre en el navegador;
 * la imagen y los resultados no se envían a ningún servicio externo.
 */
export function generarInformePDF({ result, info, previewUrl, fileName }) {
  const doc = new jsPDF({ unit: "mm", format: "a4" });
  const W = 210;
  const M = 18;
  let y = 0;

  // Encabezado
  doc.setFillColor(...AZUL);
  doc.rect(0, 0, W, 26, "F");
  doc.setTextColor(255, 255, 255);
  doc.setFont("helvetica", "bold");
  doc.setFontSize(18);
  doc.text("PulmoScan AI", M, 13);
  doc.setFont("helvetica", "normal");
  doc.setFontSize(9.5);
  doc.text("Informe de asistencia diagnostica de neumonia", M, 20);

  const fecha = new Date().toLocaleString("es-PE");
  doc.setFontSize(8.5);
  doc.text(`Generado: ${fecha}`, W - M, 20, { align: "right" });

  y = 38;

  // Datos del análisis
  doc.setTextColor(...GRIS);
  doc.setFontSize(9);
  doc.text(`Archivo analizado: ${fileName || "no especificado"}`, M, y);
  y += 9;

  // Vista previa de la imagen (si es imagen, no DICOM)
  let imgBottom = y;
  if (previewUrl) {
    try {
      const imgW = 55;
      const imgH = 55;
      doc.setDrawColor(...AZUL);
      doc.addImage(previewUrl, "JPEG", M, y, imgW, imgH);
      doc.rect(M, y, imgW, imgH);
      imgBottom = y + imgH;
    } catch {
      imgBottom = y;
    }
  }

  // Resultado principal (a la derecha de la imagen)
  const revision = result.revision_humana_requerida;
  const xR = previewUrl ? M + 63 : M;
  let yR = y + 2;

  doc.setFont("helvetica", "bold");
  doc.setFontSize(13);
  doc.setTextColor(...NEGRO);
  const etiqueta = ETIQUETAS[result.diagnostico] || result.diagnostico;
  doc.text(doc.splitTextToSize(etiqueta, W - xR - M), xR, yR);
  yR += etiqueta.length > 30 ? 13 : 8;

  doc.setFont("helvetica", "normal");
  doc.setFontSize(10);
  doc.setTextColor(...GRIS);
  doc.text(`Confianza: ${(result.confianza * 100).toFixed(1)} %`, xR, yR);
  yR += 6;
  doc.text(`Modelo utilizado: ${result.modelo_usado || "ninguno (umbral no alcanzado)"}`, xR, yR);
  yR += 6;
  const usoResnet = result.tiempos.resnet_ms !== null;
  doc.text(`Verificado por ResNet-18: ${usoResnet ? "si" : "no"}`, xR, yR);
  yR += 6;
  doc.text(`Tiempo de procesamiento: ${result.tiempos.total_ms} ms`, xR, yR);

  y = Math.max(imgBottom, yR) + 12;

  // Alerta
  if (result.alerta) {
    doc.setFillColor(253, 245, 226);
    const lines = doc.splitTextToSize(`Aviso: ${result.alerta}`, W - 2 * M - 6);
    const boxH = lines.length * 5 + 6;
    doc.rect(M, y, W - 2 * M, boxH, "F");
    doc.setTextColor(122, 91, 13);
    doc.setFontSize(9);
    doc.text(lines, M + 3, y + 6);
    y += boxH + 8;
  }

  // Probabilidades
  doc.setFont("helvetica", "bold");
  doc.setFontSize(11);
  doc.setTextColor(...AZUL);
  doc.text("Probabilidades por clase", M, y);
  y += 7;
  doc.setFont("helvetica", "normal");
  doc.setFontSize(10);
  doc.setTextColor(...NEGRO);

  const filaProb = (nombre, valor) => {
    doc.text(NOMBRE_CLASE[nombre] || nombre, M + 2, y);
    doc.text(`${(valor * 100).toFixed(1)} %`, M + 60, y, { align: "right" });
    y += 6;
  };
  if (revision) {
    for (const [modelo, probs] of Object.entries(result.probabilidades)) {
      doc.setFont("helvetica", "bold");
      doc.text(modelo, M + 2, y);
      doc.setFont("helvetica", "normal");
      y += 6;
      for (const [clase, p] of Object.entries(probs)) filaProb(clase, p);
    }
  } else {
    for (const [clase, p] of Object.entries(result.probabilidades)) filaProb(clase, p);
  }
  y += 4;

  // Configuración cuántica
  const q = info?.modelo_principal?.cuantico;
  if (q) {
    doc.setFont("helvetica", "bold");
    doc.setFontSize(11);
    doc.setTextColor(...AZUL);
    doc.text("Configuracion cuantica del modelo PEQML", M, y);
    y += 7;
    doc.setFont("helvetica", "normal");
    doc.setFontSize(9.5);
    doc.setTextColor(...NEGRO);
    const pares = [
      ["Qubits", q.n_qubits],
      ["Profundidad", `${q.profundidad_capas} capas`],
      ["Entrelazamiento", q.entrelazamiento.split(" (")[0]],
      ["Codificacion", q.codificacion.split(" (")[0]],
      ["Parametros entrenables", q.parametros_entrenables],
    ];
    for (const [k, v] of pares) {
      doc.setTextColor(...GRIS);
      doc.text(`${k}:`, M + 2, y);
      doc.setTextColor(...NEGRO);
      doc.text(String(v), M + 55, y);
      y += 5.5;
    }
    y += 4;
  }

  // Advertencia médica al pie
  const yFoot = 270;
  doc.setDrawColor(...AZUL);
  doc.line(M, yFoot, W - M, yFoot);
  doc.setFontSize(8);
  doc.setTextColor(...GRIS);
  const aviso =
    "Advertencia medica: PulmoScan AI es una herramienta de investigacion y asistencia. Sus " +
    "resultados NO sustituyen el diagnostico ni el criterio de un profesional medico calificado. " +
    "Universidad Peruana Union - Licencia MIT.";
  doc.text(doc.splitTextToSize(aviso, W - 2 * M), M, yFoot + 5);

  const nombreArchivo = `informe_pulmoscan_${result.diagnostico.toLowerCase()}_${Date.now()}.pdf`;
  doc.save(nombreArchivo);
}
