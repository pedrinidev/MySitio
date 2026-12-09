# QA

Registro de las revisiones de calidad del portafolio: qué se probó, qué se
encontró y cómo se corrigió. Mismo formato que `docs/qa.md` de ManiType.

---

## Publicación del 2026-12-09 — ManiRed 2.1.4

Alcance: el ZIP de `public/descargas/` (misma serie v2.1 y mismo nombre) y `VERSION` en
`lib/manired.ts`, según [deployment.md](deployment.md#publicar-una-versión-nueva-de-manired). La
2.1.4 corrige los 9 hallazgos de la revisión de calidad de ManiRed: una sola ventana a la vez, datos
protegidos si otro programa tiene abierto el archivo, menos esperas en Windows y detalles de mensajes
(el detalle está en el proyecto de ManiRed). La licencia no cambió.

| Pasada | Resultado |
|---|---|
| ZIP | 61 410 bytes, los mismos 3 archivos dentro de «ManiRed Analizador de red/», sin errores (`unzip -t`) |
| Barreras | `astro check` (0 errores, 0 avisos, 0 sugerencias) y `prettier --check` |
| Compilación | `astro build` de producción con la API de producción (solo lecturas): 36 páginas. Las 26 con cabecera dicen «Versión 2.1.4», 60 KB y el SHA-256 `EFD27F4254605D432C7B9FAD6DF9632ECB7730FA75C1968155234C768102607C`, el mismo del ZIP de `dist/descargas/`, en español e inglés. Ninguna página conserva la versión o el hash anteriores |

Después del despliegue se comprueba el ZIP publicado con `shasum`, como indica `deployment.md`.

---

## Revisión del 2026-12-08 — ManiRed en la barra

Alcance: el ícono de ManiRed Analizador de red en la barra y su tarjeta de
descarga (ADR-024): `Header.astro`, `lib/manired.ts`, la sección `manired` de
`es.json` y `en.json`, y `public/descargas/`.

### Método

| Pasada | Cómo |
|---|---|
| Barreras | `astro check` (0 errores, 0 avisos) y `prettier --check` |
| Navegador | Chrome sin interfaz por CDP sobre `astro dev` con la API de producción (solo lecturas): 30 comprobaciones a 1280, 900 y 390 px, en español e inglés, tema claro y oscuro |
| Descarga | El ZIP pedido al servidor: 200, 57 815 bytes y el mismo SHA-256 que publica la tarjeta; la licencia abre |
| Compilación | `astro build` de producción: 36 páginas |
| Contraste | Los colores de la tarjeta calculados contra WCAG AA en los dos temas |

### Hallazgos y correcciones

| # | Severidad | Área | Problema | Corrección | Prueba |
|---|---|---|---|---|---|
| 26 | Baja | Visual | El ícono quedaba 3 px más alto que «ManiType»: un SVG no tiene línea base y se apoyaba en la del texto. | `vertical-align: middle` en el resumen. En el panel del teléfono no hace nada: ahí el resumen es un bloque flex. | Diferencia entre centros: de 3 px a 1 px; captura |

### Comprobado sin incidencias

- El ícono va entre ManiType y EN, en el HTML y en pantalla. En la barra ancha solo se ve el ícono; su nombre accesible y su texto emergente son «ManiRed Analizador de red».
- Abre con clic y con Enter; se cierra con un clic fuera y con Escape, que devuelve el foco al ícono. Abrir ManiRed cierra el submenú de ManiType.
- La tarjeta cabe a 1280 y 900 px sin desborde y sale a la misma altura que el submenú de ManiType. En el teléfono es un acordeón dentro del panel, con fila de 44 px.
- Tamaño (56 KB), versión y SHA-256 de la tarjeta coinciden con el archivo; se guarda con el nombre completo del producto.
- Con la tarjeta abierta no se descarga nada: ni el ZIP ni la licencia se precargan.
- En inglés, mismos datos y el aviso de que la aplicación está en español. Las claves `manired` son las mismas en `es.json` y `en.json`.
- Consola sin errores.
- Compilación: las 26 páginas con cabecera llevan la tarjeta. Las otras 10 (la redirección de la raíz, el 404 y los juegos a pantalla completa) no tienen cabecera. `descargas/` sale con el ZIP y la licencia, con el mismo hash.
- Contraste AA: texto atenuado 5,91:1 (claro) y 8,17:1 (oscuro); enlace 4,88:1 y 6,68:1; botón con texto blanco 4,88:1 y 4,91:1 (6,87:1 y 5,56:1 al pasar el puntero); ícono sobre su fondo 4,28:1 y 5,41:1 (un ícono pide 3:1).

### Después del despliegue

Publicado el mismo día (`deploy.yml`, todos los trabajos en verde, 4,5 min). Las mismas 30
comprobaciones en Chrome contra https://pedrinidev.com, con el Nginx y la CSP de producción: todas
pasan. El ZIP sale como `application/zip`, 57 815 bytes, `max-age=0, must-revalidate` y el mismo
SHA-256; la licencia, como `text/plain` sin juego de caracteres, se lee bien porque empieza con BOM.

### No cubierto en esta revisión

- WebKit, Firefox y axe.
- La descarga en un Windows real («Desbloquear», el aviso de Windows al abrir lo descargado): queda para las pruebas de ManiRed en Windows.

### Del entorno de prueba, no de producción

- En Chrome reciente, el contenido de un `<details>` cerrado sigue midiendo en `getBoundingClientRect` (vive en `::details-content`, oculto con `content-visibility`). Para saber si se ve: `checkVisibility()`.
- Las posiciones de un panel se miden con su animación de entrada terminada: a medio camino, el submenú de ManiType sale 5 px más arriba.

---

## Revisión del 2026-11-03 — reposicionamiento, ManiType y menú

Alcance: todo lo cambiado en la sesión (ADR-017 a ADR-020): textos de
estudio, animaciones del hero y las tarjetas, ManiType incrustado, sus tres
juegos con submenú en la barra, la retirada de Experiencia; y en ManiType,
`FRAME_ANCESTORS` y el plegado de la cabecera de las lecciones.

### Método

Se probó la **compilación de producción** (`astro build`, 36 páginas), no el
servidor de desarrollo: el de desarrollo no aplica las cabeceras de nginx ni
genera el HTML definitivo, y es justo ahí donde apareció el fallo crítico.

| Pasada | Cómo |
|---|---|
| Barreras | `pytest`, `ruff`, `astro check`, `prettier`, `makemigrations --check`; en ManiType `vitest` y `tsc` |
| Estática | Las 36 páginas compiladas: enlaces internos, `title`, `description`, `canonical`, `hreflang`, un `h1`, `alt`, ids duplicados, botones sin nombre, texto residual de pasantía/blog/CV |
| Navegador | Playwright con Chrome sobre la compilación: consola y red en 17 páginas; desborde horizontal en 8 anchos (360–1440); submenú con teclado y con clic fuera; móvil apaisado; sin JavaScript; movimiento reducido; red de seguridad del titular |
| Cabeceras | La compilación servida con la **CSP exacta** de `infra/nginx/security_headers.conf` |
| Fallos | ManiType caído (conexión cortada a la fuerza) |
| Datos | Migración ida y vuelta (0005 → 0004 → 0005); semilla dos veces seguidas; paridad de claves ES/EN |
| Rendimiento | Peso por tipo de recurso en las páginas principales |
| Tokens | Todo `var(--…)` usado contra lo que de verdad se define |

### Hallazgos y correcciones

| # | Severidad | Área | Problema | Corrección | Prueba |
|---|---|---|---|---|---|
| 1 | **Crítica** | Seguridad / CSP | La CSP de producción no tenía `frame-src`: el marco caía en `default-src 'self'` y **el navegador bloqueaba ManiType**. Las cuatro entradas (la plataforma y sus tres juegos) se habrían publicado rotas. En local no se veía porque Astro en desarrollo no aplica las cabeceras de nginx. | `frame-src https://manitype.pedrinidev.com` — un único origen ajeno. | Compilación servida con la CSP real: antes, «Framing … violates default-src 'self'»; después, ManiType carga y cero violaciones |
| 2 | Media | Móvil | En un teléfono apaisado (844×390) con el submenú abierto, el panel medía más que la pantalla y «Contacto» quedaba a 495 px **sin poder alcanzarse**: el panel vive en una cabecera `sticky` y desplazar la página no lo mueve. | El panel no pasa de `100dvh − 3,75rem` (la fila de la marca, medida) y se desplaza solo. | Playwright 844×390 |
| 3 | Media | Visual | `GameDetail` usaba `--color-bg`, que **no existe**: la declaración se descartaba y los botones flotantes del marco quedaban sin fondo, ilegibles sobre la página de error gris del navegador — justo cuando hay que poder leer «Volver». | `--color-surface`. Un barrido de todo el frontend no encontró ningún otro token huérfano. | Captura con ManiType caído; barrido de tokens |
| 4 | Baja | Marco | El «plan B» bajo el marco nunca aparecía en un fallo: el navegador pinta su propia página de error dentro del marco, opaca, y lo tapa. Lo prometía un comentario. | Rehecho como lo que de verdad es: marcador de carga. La salida en un fallo son los botones flotantes, que quedan por encima de todo. | ManiType caído a la fuerza |
| 5 | Media | Datos | `clean()` impedía crear nietos por un lado —un padre que ya es hijo— pero no por el otro: **mover una plataforma que ya tiene juegos** dentro de otra. Sus juegos quedaban a dos niveles, fuera del menú. El ADR-019 decía que el modelo lo impedía. | Segunda barrera: un juego con hijos no puede tener padre. | `test_a_platform_with_games_cannot_move_under_another` |
| 6 | Alta | Seguridad (ManiType) | `FRAME_ANCESTORS` se aceptaba sin validar: un `*`, `https:` o un comodín habrían dejado enmarcar ManiType a cualquiera. | `parseFrameAncestors()`. Detalle en el `docs/qa.md` de ManiType, hallazgo 32. | 15 pruebas nuevas en ManiType |
| 7 | Media | Marco · Safari | En Safari el foco se quedaba en la página del portafolio: el juego decía «pulsa una tecla para empezar» y la tecla no llegaba a ninguna parte hasta hacer clic dentro. Chrome y Firefox pasan el foco al marco solos. | Al cargar el marco se le da el foco. La página entera es el sitio incrustado: llevar el foco a lo principal es lo esperado. | WebKit 26.6, Chrome y Firefox 155: una tecla arranca el juego sin clic |
| 8 | Media | Lecciones (ManiType) | La cabecera de la lección se desplegaba al pausar (Esc) y al reiniciar (Tab): la página saltaba ~400 px en cada pausa y el teclado volvía a salirse. | El pliegue dura todo el intento, de la primera tecla a la evaluación. Detalle en el `docs/qa.md` de ManiType, hallazgo 33. | Texto inmóvil en 279 px al pausar, reanudar y reiniciar |
| 9 | Media | Marco · navegación | Al navegar por el menú de ManiType dentro del marco, la barra no cambiaba, recargar volvía al juego, la pestaña conservaba el título y «Abrir aparte» abría siempre el inicio. **No lo encontró el QA: lo encontró el propietario.** El QA probó el marco como ventana de juego (carga, teclado, partida, cookies), no como un sitio que se navega. | Sincronización por `postMessage` (ADR-021). | 3 motores × 10 casos, incluidos un enlace manipulado y un aviso falso |
| 10 | Media | Accesibilidad · contraste | Seis combinaciones por debajo de 4,5:1 (gris tenue en los dos temas, acento claro como texto, botones de acento en oscuro con 3,01:1). Ya estaban en producción. | Colores movidos lo mínimo y token `--color-accent-fill` para rellenos con texto blanco (ADR-022). | axe sin infracciones en los dos temas; los cuatro caminos de tema comprobados |
| 11 | Baja | Accesibilidad | El selector de idioma mostraba «ES» con un nombre accesible sin «ES» (WCAG 2.5.3). | El nombre empieza por lo visible. | axe |
| 12 | Media | Lecciones (ManiType) | Dentro del portafolio, al entrar a practicar, el teclado guía aparecía cortado (captura del propietario). | En ManiType: tarjetas plegadas tras un botón, título compacto, desplazamiento solo si hace falta y teclas que se encogen con el alto. Detalle en su `docs/qa.md`, hallazgos 35 y 36. | Teclado entero de 1850×963 a 1366×650 |
| 13 | Baja | Desarrollo | La barra de herramientas de Astro (píldora fija abajo en el centro, solo en `astro dev`) quedaba encima de ManiType a pantalla completa y tapaba las teclas G, H y J. No afecta a producción, pero revisar en local tiene que parecerse a producción. | `devToolbar: { enabled: false }` en `astro.config.mjs`. | Ausente en el HTML de desarrollo |

### Segunda pasada

La primera pasada solo usó Chrome y no tocó la suite de ManiType. Se amplió con:

| Pasada | Cómo |
|---|---|
| Otros motores | WebKit 26.6 (Safari) y Firefox 155, mismas comprobaciones que en Chrome, con la CSP de producción |
| Partida real en el marco | Una carrera de Typing Rally completa dentro del portafolio; foco del teclado; cookies del marco hacia su API; solapes de los botones flotantes con los controles de los tres juegos, en escritorio y en teléfono |
| Lecciones | Las 60 lecciones en reposo a 360, 768 y 1440 px; pausa, reanudación y reinicio; teléfono |
| Accesibilidad | axe-core, WCAG 2.1 AA, en los dos temas: 8 páginas, submenú abierto y panel móvil. Comparado con producción para separar lo nuevo de lo anterior |
| Estabilidad visual | CLS de Inicio, Juegos y Sobre mí |
| ManiType | Suite E2E completa (Playwright, instancia aislada) |

### Comprobado sin incidencias

- Cero enlaces internos rotos, cero `hreflang` rotos, `alt` en todas las imágenes, ningún id duplicado, ningún botón sin nombre accesible.
- Ningún resto de «pasantía», «Experiencia», «Descargar CV» ni `/blog` en ninguna página, en los dos idiomas. El sitemap no incluye el blog.
- Consola limpia y ninguna petición fallida en las 17 páginas recorridas.
- Sin desborde horizontal entre 360 y 1440 px; el submenú cabe en la ventana en todos los anchos.
- Submenú con teclado: Tab lo alcanza, Enter lo abre, Tab entra, Escape lo cierra y **devuelve el foco** al resumen. Un clic fuera lo cierra.
- Sin JavaScript: el titular se ve, el submenú abre, ningún elemento queda invisible.
- Movimiento reducido: el titular no se parte en líneas y se ve de inmediato.
- Red de seguridad del titular: a los 3,2 s todas las líneas están en su sitio.
- Migración 0005 reversible; semilla idempotente (7 juegos, 3 hijos, 0 experiencia en las dos pasadas); `makemigrations --check` limpio; mismas claves en `es.json` y `en.json`.
- HTML ligero: 17 KB Juegos, 48 KB Inicio, 17 KB Sobre mí.
- CLS 0,000 en Inicio, Juegos y Sobre mí: partir el titular en líneas no desplaza nada.
- WebKit y Firefox: submenú, panel apaisado, titular, marco bajo la CSP de producción y botones legibles, sin hallazgos.
- Dentro del marco, en los tres motores, la cookie `mt_csrf` se guarda y todas las peticiones a la API de ManiType la llevan: la sesión de una cuenta viaja igual, y su récord llega a la misma tabla.
- Ningún botón flotante tapa controles de Typing Rally, Cometas ni Heladería, a 1440×900 ni a 390×844.
- Ninguna de las 60 lecciones queda recortada en reposo por la cota del pliegue: la más alta mide 762 px contra 960.
- Suite E2E de ManiType: **21 de 21** con la máquina libre (2,9 min); la de capturas se omite por diseño (`MANITYPE_SCREENSHOTS`). Una primera corrida con la máquina cargada dio 3 fallos por tiempo de espera (26,8 min); los tres pasan aislados y en la corrida limpia, incluida la lección, que ejercita el cambio del hallazgo 8.
- Las portadas de producción se sirven por `https://pedrinidev.com/media/…`, el propio origen: la CSP (`img-src 'self'`) las admite. El bloqueo que se vio en local era del montaje de prueba (`http://localhost:8000`).

### Anterior a esta sesión, sin corregir

Los problemas de contraste y del selector de idioma que figuraban aquí se corrigieron: hallazgos 10 y 11, ADR-022.

| Severidad | Problema |
|---|---|
| Media | Las portadas de proyecto son PNG pesados: IsaBosk 482 KB y MentePro 296 KB. Inicio carga 1 MB de imágenes. En WebP bajarían a una fracción. |
| Baja | Las páginas de MenteRush tienen dos `h1`: el de la página y el del logotipo dentro del juego (`HomeScreen.tsx`). |
| Baja | «MenteRush — PedriniDev» es el `title` de dos páginas distintas del mismo idioma: la del proyecto y la del juego. |
| Baja | «Sobre mí» dice «cinco proyectos»; Proyectos lista seis. |
| Baja | `devops-quiz` está desactivado en la base de datos. No consta si fue a propósito. |
| Baja | ManiType: la lección muestra el teclado aunque el ajuste «Mostrar teclado» esté apagado; prueba, práctica y desafíos sí lo respetan. |

---

## Revisión previa a producción — 2026-11-03

Pedida explícitamente antes de subir. Las pasadas anteriores fallaron justo
en lo que localhost no enseña (la CSP de nginx, el marco que se navega,
Safari), así que esta se organizó alrededor de una pregunta: **¿qué puede
romperse en producción que en localhost no se ve?**

### Método

| Pasada | Cómo |
|---|---|
| El despliegue | Lectura de `deploy.yml`, `ci.yml` y `content-rebuild.yml`: qué ejecuta de verdad producción |
| Paridad con CI | Exactamente lo que corre CI: `ruff`, **`black --check`**, `pytest`, `prettier`, `astro check` |
| Producción simulada | ManiType **compilado y en `NODE_ENV=production`**, detrás de **nginx con TLS** (certificado autofirmado) con `TRUST_PROXY` y cookies `Secure`; el portafolio compilado servido por el mismo nginx con el `security_headers.conf` de producción y `/api` pasando a Django |
| nginx real | `site.conf` de producción completo (`nginx -t` + cabeceras emitidas por ruta), con certificados de prueba en la ruta de Let's Encrypt |
| Cuenta real en el marco | Registro, recarga, partida de Typing Rally y récord, en Chrome, WebKit y Firefox |
| `www` | El portafolio servido desde un segundo origen, como `www.pedrinidev.com` |
| Visitante | Formulario de contacto de punta a punta, con el envío interceptado: no salió nada |
| Teclado de lecciones | Tres motores × cuatro tamaños sobre la simulación TLS |
| Regresión | Todas las baterías anteriores sobre la compilación final |

### Hallazgos y correcciones

| # | Severidad | Área | Problema | Corrección | Prueba |
|---|---|---|---|---|---|
| 14 | **Alta** | Despliegue | El *workflow* migra pero **no carga contenido**, y casi todo lo de esta versión vive en la base de datos. El sitio se compila desde la API de producción: habría salido con el código nuevo y los datos viejos (sin ManiType en el menú, con la pasantía). | Procedimiento exacto en `deployment.md` 11.4: desplegar → `seed_content` en el droplet → reconstrucción. Con las comprobaciones `curl` validadas contra la compilación. | Comandos del procedimiento ejecutados contra el `dist` |
| 15 | **Alta** | Configuración | Producción sirve el sitio **con y sin `www`** (sin redirección), pero `FRAME_ANCESTORS` documentaba solo `https://pedrinidev.com`: entrando por `www`, el marco de ManiType quedaba bloqueado. | `FRAME_ANCESTORS` con los dos orígenes, como ya tenían `DJANGO_ALLOWED_HOSTS` y `DJANGO_CSRF_TRUSTED_ORIGINS`. | Reproducido con un segundo origen (bloqueado en Chrome y WebKit) y resuelto (carga y sincroniza en ambos) |
| 16 | Media | Datos | La semilla borraba **toda** la experiencia, no solo la pasantía: un puesto cargado en el Admin de producción habría desaparecido la siguiente vez que alguien la ejecutara. | Borra solo la fila de la pasantía. | Contra la base real: borra la pasantía y respeta un puesto cargado a mano |
| 17 | Media | Reconstrucción | Guardar un **juego** no reconstruía el sitio: el ADR-019 prometía «añadir un juego es un registro en el administrador», y el menú y la rejilla no se enteraban. | `Game.save()` dispara la reconstrucción en cualquier cambio; las puntuaciones no. | 2 pruebas nuevas |
| 18 | Media | Marco · dirección | Cambiar **solo el ancla** (pegar otro enlace de ManiType en la misma pestaña) no recarga la página: la barra decía una pantalla y el marco mostraba otra. | Se atiende `hashchange`. | Chrome, WebKit y Firefox sobre TLS |
| 19 | Baja | Documentación | `deployment.md` 11.2 seguía prometiendo el «plan B» que el hallazgo 4 demostró inexistente. | Corregido; `architecture.md` gana la sección 8.1 sobre incrustación y 4.3 dice qué dispara la reconstrucción. | — |
| 20 | **Alta** | Configuración (ManiType) | El `docker-compose.yml` de ManiType **no pasaba `FRAME_ANCESTORS` al contenedor**: compose solo entrega las variables que nombra. Desplegado con `--profile prod`, la variable del `.env` se habría ignorado y el marco quedaba bloqueado. Apareció midiendo la memoria. | La variable se nombra en `app.environment`. | `docker compose config`: ahora llega con los dos orígenes |
| 21 | Media | Memoria (ManiType) | Sin límites de memoria: Node dimensionaba su montón según la memoria de la máquina y Postgres reservaba 128 MB de caché. Con carga extrema, 294 MB; y sin tope, un desborde podía arrastrar procesos del portafolio. | Topes (app 256 MB, Postgres 160 MB), `NODE_OPTIONS=--max-old-space-size=192`, `shared_buffers=64MB`, `max_connections=30`. | Misma carga: 106 MB de pico, mismo rendimiento, sin errores ni contenedores muertos; dos rondas con el mismo pico (sin fuga) |
| 22 | **Alta** | Despliegue | La guía de ManiType era incompleta y no habría funcionado: el bloque de Nginx para `manitype.pedrinidev.com` no existía (y Nginx va dentro de la imagen, no se edita en el droplet); Nginx no podía alcanzar a ManiType, en otra red de Docker; su compose publicaba el puerto 3000 a internet; y compilaba en el droplet. | Despliegue con push como el portafolio (ADR-023): imagen en GHCR, `infra/compose.prod.yml` sin puertos y en la red `mysite_internal`, bloque en `site.conf`, guía nueva (11.2–11.7). | Producción reproducida con los nombres reales: Nginx real, ManiType con su compose de producción y Postgres |
| 23 | **Alta** | Disponibilidad | Con un `proxy_pass` fijo a ManiType, Nginx resuelve el nombre al arrancar: con ManiType caído o sin desplegar, **Nginx no arrancaría y tumbaría pedrinidev.com**. Y un certificado de `manitype` olvidado haría lo mismo. | Resolución por petición (DNS de Docker): ManiType caído es un 502 solo en su dominio. Y `nginx -t` antes de sustituir el contenedor en `deploy.yml` y `content-rebuild.yml`: un fallo detiene el despliegue y deja la versión anterior. | ManiType caído + Nginx reiniciado: el portafolio sigue en 200. Sin el certificado: `nginx -t` sale con 1 y el Nginx en marcha ni se entera |
| 24 | Media | Seguridad | Con `TRUST_PROXY`, ManiType toma la IP de `X-Forwarded-For`; si Nginx la **añadiera** a lo que manda el cliente (como hace `proxy_params.conf` para Django), bastaría inventarla para saltarse el límite de peticiones. | El bloque de ManiType la **sobrescribe** con la IP real. | Cuatro IP inventadas comparten el mismo contador (298 → 295) |
| 25 | **Crítica** | TLS | **El certificado de pedrinidev.com no se iba a renovar.** Se emitió en septiembre con `--standalone` (init-ssl.sh) y certbot guarda ese método; el cron renovaba sin indicar otro, así que intentaba levantar su propio servidor en el puerto 80, ocupado por Nginx, y recibía 404. Habría fallado en silencio dos veces al día desde el 10 de noviembre y el certificado caducaba el **10 de diciembre de 2026**. El comentario de init-ssl.sh daba por hecho que las renovaciones ya usaban webroot. Lo destapó un `certbot renew --dry-run` después del despliegue. | En el droplet: renovación forzada con `--webroot`, que deja ese método guardado (vence ahora el 2 de febrero de 2027). En el repo: el cron de `droplet-setup.sh` pide `--webroot` explícitamente y el comentario de `init-ssl.sh` dice la verdad. | Certificado nuevo verificado desde fuera; `renew --dry-run` con webroot correcto |

### Comprobado sin incidencias

- **Paridad con CI**: `black --check`, que CI usa y que las pasadas anteriores no corrían, también pasa.
- **Producción simulada, en los tres motores**: ManiType carga en las cuatro páginas bajo las dos CSP; el menú de ManiType entero sincroniza la barra; registro dentro del marco; la sesión (`Secure`, `SameSite=Strict`) sobrevive a la recarga; la partida se acepta (201) y el récord es **el mismo** dentro del marco y en ManiType abierto aparte.
- `Cross-Origin-Opener-Policy` y `Cross-Origin-Resource-Policy` de ManiType no impiden el marco.
- **nginx real**: `nginx -t` correcto y `frame-src https://manitype.pedrinidev.com` en páginas, recursos y API.
- **Contacto**: el botón del hero lleva al formulario; vacío o con correo inválido no se envía; válido manda los campos, el señuelo antispam y el tiempo de rellenado, y muestra el aviso de éxito.
- **Teclado de lecciones** entero en Chrome, WebKit y Firefox a 1850×963, 1440×900, 1280×720 y 1366×650.
- **Regresión**: navegador, estática, axe (sin infracciones) y CLS 0 sobre la compilación final.

### Del entorno de prueba, no de producción

Para que la próxima revisión no los persiga:

- **Safari aplica `upgrade-insecure-requests` también a `localhost`**: sobre http pide los recursos de ManiType por https y no arranca. Y **no guarda cookies `Secure` sobre `http://localhost`**: el registro da 403. Chrome y Firefox hacen excepción con `localhost`. La compilación de producción de ManiType solo se puede probar en Safari con TLS.
- Firefox anota como error las descargas que **cancela** al cambiar de página a medio cargar (`NS_BINDING_ABORTED`): no son fallos.
- La tabla de récords de ManiType tiene una caché de 60 s (`LEADERBOARD_TTL_SECONDS`): un récord recién hecho tarda hasta un minuto en verse.
- Con un enlace profundo, el marco empieza a cargar la raíz de ManiType antes de que el guion lo lleve a la ruta: una petición de más, solo en ese caso.
