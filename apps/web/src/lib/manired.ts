/**
 * ManiRed Analizador de red: los datos de su descarga, para el panel de la
 * barra (ver docs/decisions.md, ADR-024).
 *
 * El ZIP vive en `public/descargas/` y Nginx lo sirve como cualquier otro
 * archivo estático: no pasa por Django ni ocupa memoria del droplet.
 *
 * El tamaño y el SHA-256 NO se escriben a mano: se calculan del archivo al
 * generar el sitio. Así el hash publicado nunca contradice al ZIP que se
 * descarga, que es justo lo que el hash promete. La versión sí va a mano,
 * porque el nombre del ZIP solo dice «v2.1» para toda la serie 2.1.x.
 *
 * Al publicar una versión nueva: reemplazar el ZIP y cambiar `VERSION`.
 *
 * Solo se usa en el build (frontmatter de Astro). Lee el disco con Node, así
 * que importarlo desde una isla del navegador fallaría al compilar.
 */

import { createHash } from 'node:crypto';
import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';

const VERSION = '2.1.4';
const ARCHIVO_ZIP = 'ManiRed Analizador de red v2.1.zip';
const ARCHIVO_LICENCIA = 'manired-licencia.txt';

/**
 * `process.cwd()` y no `import.meta.url`: al compilar, Astro empaqueta este
 * módulo en otra carpeta y la ruta relativa dejaría de apuntar a `public/`.
 * Los scripts de npm y el Dockerfile (WORKDIR /app) arrancan en `apps/web`.
 */
const CARPETA = join(process.cwd(), 'public', 'descargas');

export interface DescargaManiRed {
  version: string;
  /** Nombre con el que se guarda: el nombre completo del producto. */
  nombreArchivo: string;
  url: string;
  licenciaUrl: string;
  bytes: number;
  /** En mayúsculas, como lo muestra `Get-FileHash` en Windows. */
  sha256: string;
}

let calculada: DescargaManiRed | undefined;

/**
 * Lee el ZIP una sola vez por build. Si falta el ZIP o la licencia, el build
 * se detiene: un botón de descarga que lleva a un 404 es peor que no
 * publicar, igual que una sección vacía (ver lib/api.ts).
 */
export function getDescargaManiRed(): DescargaManiRed {
  if (calculada) return calculada;

  const rutaZip = join(CARPETA, ARCHIVO_ZIP);
  if (!existsSync(rutaZip)) {
    throw new Error(`Falta la descarga de ManiRed: public/descargas/${ARCHIVO_ZIP}`);
  }
  if (!existsSync(join(CARPETA, ARCHIVO_LICENCIA))) {
    throw new Error(`Falta la licencia de ManiRed: public/descargas/${ARCHIVO_LICENCIA}`);
  }

  const datos = readFileSync(rutaZip);
  calculada = {
    version: VERSION,
    nombreArchivo: ARCHIVO_ZIP,
    url: `/descargas/${encodeURIComponent(ARCHIVO_ZIP)}`,
    licenciaUrl: `/descargas/${ARCHIVO_LICENCIA}`,
    bytes: datos.length,
    sha256: createHash('sha256').update(datos).digest('hex').toUpperCase(),
  };
  return calculada;
}
