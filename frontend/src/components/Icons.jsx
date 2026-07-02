/* Iconografía SVG formal (trazos, sin relleno) — sin dependencias externas */

const base = {
  fill: "none",
  stroke: "currentColor",
  strokeWidth: 1.8,
  strokeLinecap: "round",
  strokeLinejoin: "round",
};

export function IconLungs({ size = 26 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" {...base}>
      <path d="M12 3v8" />
      <path d="M9 11c0-2 -1.5-4 -3.5-4C3.5 7 3 9.5 3 12.5V17c0 2 1 3 2.5 3S9 19 9 16.5V11z" />
      <path d="M15 11c0-2 1.5-4 3.5-4 2 0 2.5 2.5 2.5 5.5V17c0 2-1 3-2.5 3S15 19 15 16.5V11z" />
      <path d="M12 11c-1 0-3 .5-3 2" />
      <path d="M12 11c1 0 3 .5 3 2" />
    </svg>
  );
}

export function IconUpload({ size = 40 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" {...base}>
      <path d="M12 16V4" />
      <path d="M7 9l5-5 5 5" />
      <path d="M4 16v3a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-3" />
    </svg>
  );
}

export function IconShield({ size = 15 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" {...base}>
      <path d="M12 3l8 3v6c0 4.5-3.5 7.5-8 9-4.5-1.5-8-4.5-8-9V6l8-3z" />
      <path d="M9 12l2 2 4-4" />
    </svg>
  );
}

export function IconDownload({ size = 17 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" {...base}>
      <path d="M12 3v12" />
      <path d="M8 11l4 4 4-4" />
      <path d="M5 21h14" />
    </svg>
  );
}

export function IconDocument({ size = 40 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" {...base}>
      <path d="M14 3H6a1 1 0 0 0-1 1v16a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V8l-5-5z" />
      <path d="M14 3v5h5" />
      <path d="M9 13h6M9 17h6" />
    </svg>
  );
}
