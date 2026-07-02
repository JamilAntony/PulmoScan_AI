import { IconLungs } from "./Icons.jsx";

export default function Header() {
  return (
    <header className="topbar">
      <div className="brand">
        <div className="brand-mark">
          <IconLungs size={28} />
        </div>
        <div>
          <h1>
            PulmoScan <span>AI</span>
          </h1>
          <p className="tagline">
            Asistencia diagnóstica de neumonía · Modelos híbridos cuántico-clásicos
          </p>
        </div>
      </div>
      <div className="badges">
        <span className="badge">Código abierto · Licencia MIT</span>
        <span className="badge">Acceso libre, sin registro</span>
        <span className="badge primary">Modelo PEQML</span>
      </div>
    </header>
  );
}
