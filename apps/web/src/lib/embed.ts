/**
 * Dirección del sitio incrustado ↔ dirección del portafolio.
 *
 * Un juego de tipo `site` se abre dentro de un marco. La barra del navegador
 * muestra la dirección de ESTA página, no la del marco: al navegar por dentro
 * la barra no se movía, recargar devolvía a la pantalla inicial y el enlace
 * no servía para compartir. Desde aquí no se puede leer dónde está el marco
 * —el navegador lo prohíbe entre orígenes—, así que el sitio de dentro avisa
 * con un mensaje en cada cambio de pantalla (protocolo `embed:route`, ver el
 * `embed.ts` de ManiType) y esta página lo refleja.
 *
 * Son funciones puras para que la regla se lea entera en un sitio; el
 * cableado con el DOM vive en `GameDetail.astro`.
 */

export const ROUTE_MESSAGE = 'embed:route';
const MAX_PATH = 512;
const MAX_TITLE = 120;

export interface EmbedConfig {
  /** Origen del sitio incrustado: lo único de lo que se aceptan avisos. */
  origin: string;
  /** Base de la sección de juegos en el idioma de la página, p. ej. `/es/juegos`. */
  base: string;
  /** Slug de la plataforma: el destino de cualquier ruta sin página propia. */
  platform: string;
  /** Ruta dentro del sitio incrustado → slug de su página aquí. `/` es la plataforma. */
  pages: Record<string, string>;
}

/** Una ruta relativa al origen incrustado, sin trucos para salir de él. */
function isSafePath(path: string): boolean {
  return (
    path.startsWith('/') &&
    !path.startsWith('//') &&
    !path.includes('\\') &&
    path.length <= MAX_PATH
  );
}

/**
 * Valida un aviso recibido. Lo que no tenga exactamente la forma esperada se
 * descarta: esta función decide qué texto acaba en la barra y en la pestaña.
 */
export function parseRouteMessage(data: unknown): { path: string; title: string } | null {
  if (!data || typeof data !== 'object') return null;
  const { type, path, title } = data as Record<string, unknown>;
  if (type !== ROUTE_MESSAGE || typeof path !== 'string' || !isSafePath(path)) return null;
  const clean = typeof title === 'string' ? title.replace(/[\u0000-\u001f\u007f]/g, '').trim() : '';
  return { path, title: clean.slice(0, MAX_TITLE) };
}

/**
 * Dónde debe estar la barra para una ruta del marco.
 *
 * Si la ruta es exactamente la de un juego que tiene página aquí, su página:
 * `/games/word-kites` → `/es/juegos/word-kites`. Cualquier otra pantalla vive
 * bajo la plataforma, con la ruta en el ancla: `/practice` →
 * `/es/juegos/manitype#/practice`. El ancla y no `?ruta=`: no crea URLs
 * nuevas para el servidor ni para los buscadores, y el sitio es estático.
 */
export function addressFor(path: string, config: EmbedConfig): string {
  const slug = config.pages[path];
  if (slug) return `${config.base}/${slug}`;
  return `${config.base}/${config.platform}#${path}`;
}

/**
 * Dirección para el marco a partir del ancla de esta página, o `null` si no
 * hay una ruta válida. Se exige que el resultado siga en el origen
 * incrustado: un enlace manipulado no puede convertir esta página en un marco
 * de otro sitio.
 */
export function frameSrcFor(hash: string, origin: string): string | null {
  if (!hash.startsWith('#')) return null;
  // Sin decodificar: `new URL` ya entiende rutas codificadas, y un `%` mal
  // formado haría saltar `decodeURIComponent`. La comprobación de origen de
  // abajo es la que de verdad protege, decodifique quien decodifique.
  const path = hash.slice(1);
  if (!isSafePath(path)) return null;
  try {
    const url = new URL(path, origin);
    return url.origin === origin ? url.href : null;
  } catch {
    return null;
  }
}
