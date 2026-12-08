# Registro de decisiones de arquitectura (ADR)

> Trazabilidad del sistema. Toda decisión estructural se anota aquí con su fecha, su motivo y su costo.
> Una decisión sin costo anotado es una decisión mal entendida.

---

### ADR-001 · Astro estático con islas React, en lugar de SSR — 2026-09-10 · **aceptada**

**Contexto.** El destino tiene 512 MB de RAM. Un proceso Node para SSR consume 80–120 MB adicionales
sobre un presupuesto que ya está al 75 % de ocupación.

**Decisión.** Astro compila a HTML estático en GitHub Actions, consumiendo la API de Django en tiempo de
build. Solo las partes verdaderamente dinámicas se hidratan como islas React.

**Consecuencias.** ✅ Cero RAM adicional · ✅ SEO completo · ✅ el sitio sobrevive a la caída de Django.
❌ Publicar contenido cuesta ~2 minutos de rebuild · ❌ aparece una dependencia de orden en el primer
despliegue: la API debe estar en pie antes de construir el frontend.

---

### ADR-002 · Los builds ocurren en CI, nunca en el droplet — 2026-09-10 · **aceptada**

**Contexto.** `docker build` de Astro tiene picos de 400–800 MB de RAM y los layers acumulados llenan
un disco de 10 GB en semanas.

**Decisión.** GitHub Actions construye y publica las imágenes en GHCR. El droplet solo ejecuta
`docker compose pull && up -d`.

**Consecuencias.** ✅ El droplet nunca queda sin memoria durante un despliegue · ✅ rollback inmediato
cambiando de tag · ✅ el pipeline es en sí mismo parte del portafolio.
❌ Depende de la disponibilidad de GHCR · ❌ requiere gestionar secretos de registro.

---

### ADR-003 · Campos por idioma en lugar de django-modeltranslation — 2026-09-10 · **aceptada**

**Decisión.** Cada modelo declara `campo_es` y `campo_en` explícitamente. Un mixin de serializador aplana
según `?lang=`.

**Consecuencias.** ✅ Sin dependencias ni magia · ✅ migraciones legibles · ✅ Admin comprensible.
❌ Añadir un tercer idioma (aymara, que sería un diferenciador real dado que es lengua nativa del autor)
exige una migración con columnas nuevas por cada modelo. **Costo aceptado conscientemente.**

---

### ADR-004 · SQLite en modo WAL en lugar de PostgreSQL — 2026-09-10 · **aceptada**

**Decisión.** SQLite con WAL, sobre volumen Docker persistente y respaldo diario mediante `.backup`.

**Consecuencias.** ✅ ~120 MB de RAM ahorrados · ✅ latencia menor (sin red ni proceso servidor) ·
✅ respaldo = un archivo. ❌ Sin escrituras concurrentes reales · ❌ migrar a Postgres si algún día hay
tráfico serio · ❌ el volumen es un punto único de fallo, mitigado con el respaldo diario.

---

### ADR-005 · Three.js excluido del MVP — 2026-09-10 · **aceptada**

**Decisión.** No se incluye en la primera versión.

**Motivo.** ~150 KB comprimidos compiten directamente con el objetivo de LCP < 1,5 s en móvil, que es
el escenario principal de un reclutador. Se reevalúa en M11, y solo con importación diferida y
activación bajo demanda.

---

### ADR-006 · Búsqueda con `icontains` antes que FTS5 — 2026-09-10 · **aceptada**

**Decisión.** Búsqueda simple en el MVP; FTS5 planificado para M11.

**Motivo.** Con menos de 200 posts, `icontains` responde en milisegundos. Construir un índice de texto
completo antes de tener contenido que lo justifique es optimización prematura.

---

### ADR-007 · `mobile_flow.md` documenta la web móvil, no una app nativa — 2026-09-10 · **aceptada**

**Motivo.** Las reglas del proyecto exigen el documento; el sistema no tiene app nativa. Se documenta la
ausencia y se cubre lo que sí aplica, en lugar de inventar capas MVVM sin sujeto. Ver `mobile_flow.md`.

---

### ADR-008 · Montaje de `/proc` del host en modo lectura — 2026-09-10 · **aceptada con riesgo**

**Decisión.** El contenedor `api` monta `/proc`, `/sys` y `/` del host en modo solo lectura para que
`psutil` mida el droplet real y no el contenedor.

**Riesgo asumido.** Expone la lista de procesos del host al contenedor. Aceptable en un droplet de un
solo inquilino y de un solo propietario. **No sería aceptable** en infraestructura compartida o
multi-tenant. Queda registrado para que la decisión no se herede sin revisar.

---

### ADR-009 · Los wheels se montan, no se copian, en la imagen de la API — 2026-09-10 · **aceptada**

**Contexto.** La primera versión hacía `COPY --from=builder /wheels /wheels`
seguido de `pip install && rm -rf /wheels`. La imagen medía **287 MB**.

**Problema.** El `COPY` graba los wheels en su propia capa de forma permanente.
El `rm` posterior solo los oculta en las capas siguientes: no recupera un byte.

**Decisión.** Consumirlos con `RUN --mount=type=bind,from=builder`, que los
expone durante la ejecución del comando sin dejar rastro en ninguna capa.

**Resultado medido.** 287 MB → **226 MB**. La imagen del sitio queda en 77 MB.

---

### ADR-010 · Las cabeceras de seguridad viven en un archivo incluido — 2026-09-10 · **aceptada**

**Contexto.** Estaban declaradas en el bloque `server` de Nginx. Una prueba
end-to-end reveló que **ninguna llegaba al navegador**.

**Causa.** En Nginx, `add_header` se hereda del nivel superior *solo si el
nivel actual no define ninguna*. El `location /` añadía su propio
`Cache-Control` y, con eso, descartaba silenciosamente HSTS, CSP,
`X-Frame-Options` y el resto.

**Decisión.** Extraerlas a `security_headers.conf` e incluirlo explícitamente
en el `server` **y en cada location** que añada cabeceras propias.

**Por qué importa.** Es un fallo que no da ningún error: la configuración
carga, el sitio funciona y se publica sin protecciones. Solo se detecta
mirando las cabeceras de una respuesta real — razón por la que la
comprobación quedó incorporada a la lista de verificación posterior al
despliegue.

---

### ADR-011 · Un 404 debe responder 404 — 2026-09-10 · **aceptada**

**Contexto.** `try_files $uri $uri/index.html $uri.html /404.html;` servía la
página de error **con código 200**.

**Consecuencia.** Google indexaría cada URL rota como una página válida, y
cualquier monitorización externa vería el sitio sano mientras sirve errores.

**Decisión.** `try_files ... =404;` combinado con `error_page 404 /404.html;`,
que entrega la página propia con el código correcto.

---

### ADR-012 · React, no Preact, pese al coste — 2026-09-10 · **aceptada con reserva**

**Contexto.** El runtime de React son **65,5 KB comprimidos**. Preact con
`compat` haría lo mismo en ~11 KB: unos 55 KB de ahorro en toda página con una
isla.

**Decisión.** Se mantiene React, que es lo que especifica el encargo.

**Mitigación.** Ninguna isla es bloqueante: la home entrega **1,8 KB** de
JavaScript inicial y todo lo demás (GSAP 44,8 KB, React 65,5 KB) se carga de
forma diferida o al entrar en pantalla. El LCP no se ve afectado.

**Cuándo revisarlo.** Si una auditoría en un móvil de gama media sobre 4G real
no alcanza el objetivo de LCP < 1,5 s, el cambio a Preact es la primera
palanca: sustituir la integración en `astro.config.mjs` y añadir los alias de
tipos. Los componentes no cambian.

---

### ADR-013 · El build se exime del límite de peticiones — 2026-09-10 · **aceptada**

**Contexto.** Al construir el sitio contra la API real, el build falló con
**HTTP 429**. Prerenderizar 22 páginas en dos idiomas son ~22 peticiones en
pocos segundos desde una sola IP: exactamente el patrón que el límite anónimo
de 60/min existe para frenar.

**Gravedad.** No era un problema local. En GitHub Actions el runner sale por
una única IP y habría fallado igual, **rompiendo todos los despliegues**.
Ninguna prueba unitaria lo detectaba porque ninguna ejercitaba ese patrón:
solo apareció al construir de verdad contra la API de verdad.

**Decisión.** Dos medidas complementarias:

1. **Memoria de peticiones durante el build** (`apps/web/src/lib/api.ts`).
   El despachador de rutas y cada página pedían los mismos listados por
   separado. Deduplicar bajó de **54 a 22 peticiones**.
2. **Cabecera `X-Build-Token`** que exime del límite, comparada en tiempo
   constante con `secrets.compare_digest`. Viaja como *secreto de BuildKit*,
   nunca como build-arg: un build-arg queda en `docker history` y, con el
   repositorio público, sería legible desde GHCR.

**Salvaguarda.** Con `BUILD_API_TOKEN` vacío —el valor por defecto— la
exención queda desactivada por completo. Una configuración incompleta no
puede convertirse en una puerta abierta.

**Verificado.** 70 peticiones con token válido → 70 × 200. Con token
incorrecto → 429 a partir de la 61.ª. Cubierto por
`core/tests/test_throttling.py`.

---

### ADR-014 · Las lecturas y las escrituras usan cachés de throttling distintas — 2026-09-10 · **aceptada**

**Contexto.** Con toda la limitación apoyada en `DatabaseCache`, medir las
consultas reveló que **cada petición pagaba ~5 consultas a SQLite solo para
llevar la cuenta**. El endpoint de métricas —que no toca la base de datos—
gastaba 6 consultas por llamada, y lo consulta cada visitante cada 15 s.

**Decisión.**

- **Lecturas → `LocMemCache`.** El límite de 60/min existe para frenar
  rastreadores, no para contar con precisión. Con 2 workers el límite efectivo
  es 120/min, que sigue cumpliendo su función.
- **Escrituras → `DatabaseCache`.** Aquí la precisión sí importa: «3 mensajes
  por hora» que en realidad son 6 —uno por worker— deja de ser un límite. Son
  endpoints de volumen bajísimo, así que el coste no se nota.

**Resultado medido.** Métricas 6 → **0** consultas. Listados 9 → **3**.
Perfil 18 → **5**. Peor caso de toda la API: 5 consultas.

---

### ADR-015 · Las páginas de sección emiten h1, no h2 — 2026-09-10 · **aceptada**

**Contexto.** Una auditoría sobre el HTML generado encontró **10 páginas sin
ningún `<h1>`**: el componente `SectionHeading` emitía siempre `h2`, y las
páginas de sección lo usaban como titular principal.

**Impacto.** Quien navega con lector de pantalla pierde el punto de entrada al
documento, y Google se queda sin la señal más clara del tema de la página.

**Decisión.** `SectionHeading` acepta `level`, con `2` por defecto (el uso más
frecuente) y `1` explícito en las cinco páginas de sección.

**Lección de método.** El defecto no se veía revisando el código —cada
componente parecía correcto por separado— sino auditando el HTML final. Las
comprobaciones sobre la salida real encuentran cosas que la lectura del
código no.

---

### ADR-016 · El aviso del formulario sale por Telegram, no por correo — 2026-09-11 · **aceptada**

**Contexto.** El formulario de contacto es la única vía por la que llega una
oferta, y su aviso falló dos veces seguidas por motivos distintos:

1. **SMTP por Zoho.** DigitalOcean bloquea los puertos 25, 465, 587 y 2525 en
   sus droplets. Se comprobó desde el servidor: el 443 abierto, los de correo
   muertos. No es configurable — el bloqueo está en la red del proveedor.
2. **API de Resend.** Esquiva el bloqueo porque viaja por el 443, pero exige
   verificar el dominio con registros DKIM antes de poder enviar desde
   `contacto@pedrinidev.com`.

**Decisión.** El canal por defecto pasa a ser la API de bots de Telegram, y la
elección se hace con `NOTIFY_CHANNELS` — en plural, porque **se pueden activar
varios a la vez**. Razones, en orden:

- **No pide nada.** Ni dominio verificado, ni registros DNS, ni cuenta de
  correo transaccional. Un token de @BotFather y un id de conversación.
- **Avisa donde se mira.** El aviso llega al teléfono, no a una bandeja que se
  revisa cada tres días. Para una oferta de pasantía, esa diferencia es el
  motivo por el que existe el formulario.
- **Mismo camino que ya funcionaba.** HTTPS al 443, igual que Resend.

El canal de correo **no se elimina**: sigue disponible añadiendo `email` a
`NOTIFY_CHANNELS`, con los dos backends ya escritos y probados (Resend y SMTP).

**Varios canales, y qué cuenta como entregado.** Con dos canales activos el
aviso sale por ambos, y un canal caído no impide el envío por el otro — si no
fuera así, tener dos duplicaría la superficie de fallo sin ganar nada. El
mensaje se da por entregado con que **uno** lo consiga; solo se marca como no
entregado cuando fallan todos, que es el único caso en que nadie se entera.
Cada fallo se registra por separado con el nombre del canal: un canal roto
mientras el otro funciona no produce ningún síntoma visible, y ese es
justamente el fallo que ya costó dos rondas.

**Consecuencia de diseño.** Se separa *qué se dice* de *cómo se entrega*. El
módulo de contacto compone una `Notification` con datos estructurados —título,
pares etiqueta/valor, cuerpo— y `core/notifications.py` decide el canal. Sumar
uno nuevo es una clase y una línea en `CANALES`; el formulario no se entera.

Los datos viajan **sin maquetar** a propósito: Telegram solo acepta un
subconjunto de HTML que no incluye `<h2>`, `<p>` ni `<hr>`, así que reutilizar
el HTML del correo habría llegado como etiquetas literales.

**Un descuido que cazó una prueba.** El token del bot viaja **dentro de la
URL**, y el texto de las excepciones de `requests` incluye la URL. El
notificador de Telegram lo limpiaba antes de registrarlo, pero al añadir el
bucle multicanal éste volvía a registrar la excepción *original* — y con ella
la credencial. La corrección no fue limpiar también en el bucle, sino que el
notificador lance una excepción ya saneada (`ErrorDeEntrega`): quien conoce la
credencial es el único que puede garantizar que no se escape, y cualquier
código que la registre después queda a salvo sin tener que saberlo.

**Lección de método.** Las tres veces el fallo fue el mismo en el fondo: el
aviso no salía y **parecía que sí**. El mensaje se guardaba, la petición
devolvía 201 y el error quedaba en un registro que nadie lee. Por eso ahora el
arranque en producción se niega si faltan las credenciales del canal elegido:
un aviso que no avisa es peor que uno que falla a gritos.

---

### ADR-017 · El sitio deja de buscar empleo y pasa a ser un estudio — 2026-11-03 · **aceptada**

**Contexto.** El portafolio se construyó para conseguir una pasantía. Ya está
conseguida, así que todo el andamiaje de búsqueda —«incorporación inmediata»,
el CV descargable, «¿una pasantía?» en el formulario— había dejado de ser
cierto. Un sitio que pide algo que ya no necesita se lee como desactualizado.

**Decisión.** PedriniDev pasa a ser **el estudio bajo el que se publican los
proyectos**. Cambia el texto, no la arquitectura:

- El perfil (rol, titular, biografía, disponibilidad) se reescribe en el seed.
  Vive en la base de datos, así que se edita desde el Admin sin tocar código.
- `availability` deja de decir «incorporación inmediata» y pasa a «abierto a
  propuestas y encargos»: sigue siendo una señal de apertura, pero comercial.
- Se retira el CV descargable del hero y de Sobre mí. Un PDF de CV es el gesto
  más inequívoco de «busco trabajo».
- Se retira el blog de la navegación y del enrutado.

**Qué NO se hizo.** No se borró nada. El blog conserva su modelo, su API, su
componente y su artículo publicado; solo desapareció de la lista de rutas que
`[section].astro` genera. Volver a publicarlo es añadir `'blog'` a un array.
Borrar contenido para esconderlo es irreversible; dejar de enlazarlo no.

---

### ADR-018 · ManiType se incrusta a pantalla completa, no se reimplementa — 2026-11-03 · **aceptada con riesgo**

**Contexto.** ManiType tenía que entrar en la sección de Juegos. Pero no es un
juego: es una plataforma con API propia en Fastify, WebSockets para carreras en
tiempo real, cuentas de usuario, PostgreSQL y su propio ranking. MenteRush se
pudo copiar dentro del sitio porque era código de cliente y nada más; aquí eso
es imposible sin reescribir el producto entero.

**Alternativas descartadas.**

| Opción | Por qué no |
|---|---|
| Portar solo el motor de escritura como isla | Se pierden cuentas, rankings, multijugador y certificados: casi todo el producto |
| Marco dentro de la página, con la cabecera del portafolio arriba | Dos cabeceras y dos menús compitiendo en la misma pantalla |
| Enlace a pestaña nueva | Funciona, pero echa al visitante fuera del sitio |

**Decisión.** Un tipo de juego nuevo, `GameKind.SITE`, con un campo
`embed_url`. La página de detalle de un juego de este tipo usa el layout en
modo `bare` —sin cabecera ni pie— y ocupa la ventana entera con el sitio
incrustado, más dos botones flotantes: volver y abrir aparte.

Un juego `site` **no tiene tabla de récords aquí**: no manda puntuaciones a
esta API, y enseñarle un ranking vacío mentiría sobre lo que hay detrás. El
suyo es suyo.

**El riesgo, y por qué se acepta.** ManiType declaraba
`frame-ancestors 'none'`: prohibía que cualquier sitio lo enmarcara. Es la
defensa correcta contra el secuestro de clics en un sitio con sesión iniciada.
Para incrustarlo hubo que abrir esa puerta, y se abrió **lo mínimo**:

- Una variable de entorno nueva, `FRAME_ANCESTORS`, **vacía por defecto**. Sin
  configurarla, ManiType sigue prohibiendo el marco exactamente como antes.
- En producción lleva un único origen: `https://pedrinidev.com`. Ningún otro
  sitio puede enmarcarlo.
- `X-Frame-Options` se retira cuando hay orígenes configurados: esa cabecera
  solo sabe decir «nadie» o «yo mismo», así que dejarla puesta contradiría a
  la CSP sin aportar nada.

La superficie de ataque queda reducida a pedrinidev.com, que es del mismo
dueño. Si ese sitio cayera en manos ajenas, ManiType sería lo de menos.

**Detalle que sí funciona a favor.** `pedrinidev.com` y
`manitype.pedrinidev.com` comparten dominio registrable, así que el marco es
contexto *same-site*: la cookie de sesión de ManiType viaja con normalidad
dentro del marco y el inicio de sesión funciona. Con un dominio distinto sería
una cookie de terceros, que Safari bloquea y Chrome está retirando.

**Plan B visible.** Debajo del marco hay un mensaje con enlace para abrir
ManiType aparte. Si algún día la política cambiara y el marco quedara en
blanco, el visitante vería una salida en vez de un rectángulo mudo.

**Corrección tras el QA (2026-11-03).** Esta decisión solo verificó la mitad
de ManiType del acuerdo (`frame-ancestors`). La otra mitad —que este sitio
acepte mostrar un marco ajeno— no estaba: la CSP de nginx no tenía
`frame-src`, el marco caía en `default-src 'self'` y el navegador lo habría
bloqueado en producción. Se añadió `frame-src https://manitype.pedrinidev.com`.
También se comprobó que el aviso bajo el marco no sirve como plan B: un marco
que falla muestra la página de error del navegador, opaca. La salida en un
fallo son los botones flotantes. Ver `docs/qa.md`, hallazgos 1 y 4.

### ADR-019 · Los juegos de una plataforma cuelgan de ella en el menú, no en la rejilla — 2026-11-03 · **aceptada**

**Contexto.** ManiType entró en Juegos como una tarjeta más (ADR-018) y ahí
quedaba incómoda: una plataforma entera compitiendo por atención con un Snake.
Además ManiType trae tres juegos de mecanografía propios —Typing Rally,
Cometas de Palabras y Heladería de Palabras— que tienen enlace directo y
merecen tarjeta, pero que no son hermanos de la plataforma: son sus hijos.

**Alternativas descartadas.**

| Opción | Por qué no |
|---|---|
| Reimplementar los tres juegos dentro del sitio | Obligaría a copiar el motor de escritura, las fórmulas de WPM y el antitrampas, y a mantener **dos marcadores** que habría que sincronizar |
| Listar los tres a mano en la barra de menús | Añadir un cuarto juego pasaría a ser un despliegue en vez de un registro en el administrador |
| Dejar la plataforma y sus juegos juntos en la rejilla | Cuatro tarjetas del mismo sitio seguidas, sin decir que una contiene a las otras tres |

**Decisión.** Dos campos en `Game`:

- `parent` (auto-referencia) — la plataforma que aloja a este juego.
- `listed` — si sale en la rejilla de Juegos. No es lo mismo que `enabled`:
  un juego no listado **conserva su página**, solo desaparece de la rejilla.

Con eso, ManiType queda con `listed=False` y sus tres juegos con
`parent=manitype`. La barra de menús dibuja, al final, una entrada por cada
juego que tenga hijos, con un submenú: la plataforma entera primero y sus
juegos debajo. La rejilla muestra los `listed`.

La API devuelve **todos** los juegos activos con ambos campos, y es el cliente
quien decide: la misma respuesta alimenta la rejilla y el menú. Filtrar
`listed` en el servidor obligaría a dos peticiones para pintar una cabecera.

**Las puntuaciones son las mismas porque hay un solo marcador.** Los tres
juegos son de tipo `site` igual que su plataforma: el motor, las métricas y el
ranking viven en ManiType, y lo que se ve dentro del marco es su tabla. No hay
nada que sincronizar porque no hay dos.

**El submenú es un `<details>`, no JavaScript.** Se abre al pulsar, el teclado
y los lectores de pantalla ya saben qué es un `<summary>`, y sin guion alguno
sigue funcionando. El guion solo añade lo que un panel flotante necesita y el
elemento no trae: cerrarse al pulsar fuera y con Escape — y solo por encima de
900 px, donde el submenú flota. Por debajo es un acordeón dentro del panel del
menú, y ahí quedarse abierto es lo correcto.

**Coste aceptado.** La cabecera pasa a depender de la API, cuando antes no
dependía de nada. No introduce un modo de fallo nuevo: la rejilla de Juegos ya
dependía de ella, así que si la API no responde la generación se detiene en
vez de publicar un sitio incompleto.

**Reconstrucción (corrección del QA previo a producción).** «Añadir un cuarto juego es un registro en
el administrador» no era cierto: guardar un juego no reconstruía el sitio, así que el menú y la
rejilla no se enteraban. Ahora `Game.save()` dispara la reconstrucción en cualquier cambio —también
al desactivarlo o sacarlo del listado—. Requiere el webhook activo en producción; si no, se lanza a
mano (ver `architecture.md` 4.3).

**Barreras.** `clean()` rechaza que un juego se aloje a sí mismo y que haya
nietos —en las dos direcciones: ni un padre que ya es hijo, ni mover dentro de
otra plataforma un juego que ya aloja a otros—. El menú dibuja un solo nivel,
y sin estas reglas el fallo aparecería al generar el sitio en vez de al
guardar. La segunda dirección faltaba y la encontró el QA (hallazgo 5).

### ADR-020 · La sección de Experiencia desaparece — 2026-11-03 · **aceptada**

**Contexto.** El único puesto listado era la pasantía en el GAMEA
(oct–nov 2024). Tras ADR-017 el sitio dejó de buscar pasantías, y una sección
de Experiencia con una pasantía dentro devolvía la página al registro de un
currículum.

**Decisión.** Se quita el contenido, no el modelo. `ExperienceItem`, su API y
su bloque en «Sobre mí» siguen en pie, y el bloque ya se ocultaba solo cuando
la lista venía vacía. La semilla **borra** lo que quede: `update_or_create` no
limpia, y sin ese borrado la sección reaparecería en cualquier servidor ya
sembrado.

Si algún día hay un puesto que contar, se añade en la semilla y la sección
vuelve sola.

### ADR-021 · La barra de direcciones sigue al sitio incrustado — 2026-11-03 · **aceptada**

**Contexto.** Con ManiType dentro de un marco (ADR-018), al navegar por su
menú la barra seguía diciendo `/es/juegos/typing-rally` mientras el marco
mostraba Practicar o Aprender. Recargar devolvía al juego, el enlace no se
podía compartir, la pestaña seguía titulada «Typing Rally» y «Abrir aparte»
abría siempre la pantalla inicial. Lo encontró el propietario usando el
sitio; el QA no, porque probó el marco como ventana de juego y no como un
sitio que se navega.

La causa es el propio marco: la barra muestra la página de fuera, el marco
navega por su cuenta, y el navegador prohíbe leer la dirección de un marco de
otro origen.

**Alternativas descartadas.**

| Opción | Por qué no |
|---|---|
| Salir del marco al tocar el menú de ManiType | Dirección siempre correcta, pero el visitante abandona el sitio en el primer clic |
| Incrustar los juegos sin el menú de ManiType | Elimina la navegación en los juegos, pero «Abrir ManiType» sigue mostrando la plataforma entera con el mismo problema |
| Dejarlo documentado | El enlace compartido y la recarga son comportamientos básicos de una web |

**Decisión.** El sitio incrustado **avisa** de cada cambio de pantalla y esta
página lo refleja. Leer la dirección de un marco ajeno está prohibido;
recibir un mensaje suyo, no.

- **Protocolo** `embed:route`: `{ type, path, title }` por `postMessage`.
  Neutro a propósito: cualquier sitio propio futuro puede hablarlo.
- **ManiType** (`apps/web/src/app/embed.ts`) avisa desde `mount()` del
  enrutador, por donde pasa toda navegación. El mensaje va dirigido **solo al
  origen que lo contiene** —`ancestorOrigins`, o el del referrer en Firefox,
  guardado en `sessionStorage` por si el marco se recarga por dentro—, nunca
  a `*`: la ruta puede llevar el código de una carrera.
- **Esta página** (`lib/embed.ts` + `GameDetail.astro`) acepta el aviso solo
  si viene de su marco (`event.source`) y de su origen (`event.origin`), y
  valida la forma; el título se limpia de caracteres de control y se recorta.
- **Mapeo.** Una ruta que tiene página aquí va a su página
  (`/games/word-kites` → `/es/juegos/word-kites`); cualquier otra, a la
  plataforma con la ruta en el ancla (`/es/juegos/manitype#/practice`). El
  ancla y no `?ruta=`: no crea URLs nuevas para el servidor ni para los
  buscadores. La tabla se construye desde los datos de los juegos.
- **`replaceState`, no `pushState`.** El marco ya apunta sus entradas en el
  historial; sumar otras obligaría a pulsar «Atrás» dos veces.
- **Al recargar o abrir un enlace**, el ancla se valida antes de usarla: solo
  rutas que, resueltas, sigan en el origen incrustado. Un enlace con
  `#//otro-sitio` no convierte la página en un marco ajeno (además lo
  impediría `frame-src`).

**Cambio de ancla sin recarga (corrección del QA previo a producción).** Pegar otro enlace de
ManiType en la misma pestaña, o editar el ancla a mano, no recarga la página: el navegador solo
cambia el ancla. Leerla solo al cargar dejaba la barra en una pantalla y el marco en otra. Ahora la
página atiende `hashchange` y lleva el marco a la ruta nueva. No hay bucle: `replaceState` no
dispara ese evento.

**Límite conocido.** ManiType elige idioma por el navegador, no por la URL:
en `/es/` con un navegador en inglés, el marco sale en inglés.

**Verificación.** Chrome, WebKit y Firefox, 10 de 10 cada uno, sobre la
compilación servida con la CSP de producción: navegar, título, «Abrir
aparte», «Atrás», recargar, pasar a otro juego, enlace manipulado, aviso falso
desde otra ventana e inglés. Funciones puras: 6 pruebas en ManiType
(`test/embed.test.ts`) y 27 comprobaciones del lado del portafolio.

### ADR-022 · La paleta cumple contraste WCAG AA — 2026-11-03 · **aceptada**

**Contexto.** axe (WCAG 2.1 AA) encontró seis combinaciones de color por
debajo de 4,5:1, todas presentes ya en producción, y un nombre accesible que
no contenía el texto visible. El propietario delegó la decisión.

**Decisión.** Mover cada color lo mínimo para cumplir, sin cambiar la cara del
sitio:

| Token | Tema | Antes | Ahora | Contraste |
|---|---|---|---|---|
| `--color-text-faint` | claro | `#8f939d` | `#6d717b` | 4,89:1 sobre blanco |
| `--color-text-faint` | oscuro | `#6c707a` | `#787c86` | 4,82:1 sobre `#06070a` |
| `--color-accent` | claro | `#0071e3` | `#006ee0` | 4,52:1 como texto sobre `#f6f6f8` |
| `--color-accent-fill` (nuevo) | oscuro | `#2997ff` | `#0870d4` | 4,91:1 con texto blanco |
| `--color-accent-fill-hover` (nuevo) | oscuro | `#5cb0ff` | `#0767c7` | 5,56:1 con texto blanco |

- **Un token aparte para los rellenos con texto blanco** (botones, chip
  activo, enlace de salto, selección). En oscuro el acento no puede ser el
  mismo en los dos usos: el brillante se lee bien *como texto* sobre fondo
  oscuro (6,6:1), pero con texto blanco *encima* da 3,01:1. En claro
  coinciden (`--color-accent-fill: var(--color-accent)`). El subrayado del
  menú y la barra de progreso siguen con el brillante: no llevan texto.
- **Texto blanco, no negro.** Texto casi negro sobre el azul brillante daba
  6,68:1 sin tocar el fondo, pero cambiaba la cara de los botones respecto al
  tema claro.
- **No el mínimo exacto.** `#0876de` llega justo a 4,51:1; con suavizado de
  fuentes y redondeos eso queda en el filo. `#0870d4` deja margen.
- **El *hover* oscuro oscurece en vez de aclarar.** El anterior (`#5cb0ff`)
  bajaba a 2,3:1 con texto blanco; axe no lo detectaba porque no prueba
  estados de *hover*.
- **La jerarquía se mantiene.** El gris intermedio sigue por encima del
  tenue (5,91 frente a 4,89 en claro; 8,17 frente a 4,82 en oscuro). La
  jerarquía la llevan también el tamaño y el peso, no solo el contraste.
- **Selector de idioma.** Su nombre accesible empieza por lo visible
  («ES · View in Spanish»): quien usa control por voz dice lo que ve (WCAG 2.5.3).

**Verificación.** axe sin infracciones en los dos temas (8 páginas, submenú
abierto, panel móvil); los cuatro caminos de tema —sistema y elección manual,
claro y oscuro— resuelven los valores nuevos; CLS sigue en 0.

### ADR-023 · ManiType se despliega con push, como el portafolio — 2026-11-04 · **aceptada**

**Contexto.** ManiType comparte el droplet de 1 GB. La guía que había
(`deployment.md` 11.3) no habría funcionado: Nginx va dentro de la imagen del
portafolio y no se edita en el droplet; el contenedor de Nginx no veía al de
ManiType, en otra red; el compose de ManiType publicaba el puerto 3000 a
internet; y compilaba en el droplet. El propietario quería, además, que los
dos se desplegaran solo con push.

**Alternativas descartadas.**

| Opción | Por qué no |
|---|---|
| Compilar ManiType en el droplet | `npm ci` y la compilación compiten por la memoria con el portafolio en marcha; cada actualización exige entrar por SSH; contradice el principio del compose de producción («el droplet no construye nada») |
| Un único push que despliegue los dos | Acopla dos productos que cambian por separado: un cambio en uno redesplegaría el otro sin motivo |
| Publicar el puerto de ManiType en `127.0.0.1` y llegar por el host | Desde el contenedor de Nginx, `127.0.0.1` es él mismo; habría que exponerlo en la pasarela de Docker, más frágil que una red compartida |

**Decisión.**

- **Cada repo, su *workflow*.** ManiType copia el esquema del portafolio:
  calidad → imagen en GHCR (una etiqueta por versión, sin `latest`) → SSH al
  droplet, que descarga y levanta. La versión queda escrita en
  `/srv/manitype/.env`, que es también el interruptor para volver atrás.
- **Red compartida, sin puertos.** `infra/compose.prod.yml` de ManiType une la
  app a `mysite_internal` (la red del portafolio, declarada `external`) con el
  alias `manitype-app`; Postgres queda en una red propia.
- **El bloque de Nginx en `site.conf`**, con tres reglas: no incluye
  `security_headers.conf` (su `X-Frame-Options: DENY` impediría el marco; las
  cabeceras las pone ManiType); resuelve `manitype-app` **en cada petición**
  con el DNS de Docker, para que ManiType caído no impida arrancar a Nginx; y
  **sobrescribe** `X-Forwarded-For` con la IP real, porque ManiType confía en el
  proxy para su límite de peticiones. `/ws/` con tiempos largos para las
  carreras.
- **`nginx -t` antes de sustituir Nginx**, con los volúmenes reales, en
  `deploy.yml` y `content-rebuild.yml`. Un certificado olvidado o un error de
  sintaxis detienen el despliegue y dejan la versión anterior sirviendo.

**Verificación.** Producción reproducida en local con los nombres reales
(`pedrinidev.com`, `www`, `manitype`): el Nginx real del repo con TLS,
ManiType con su compose de producción y Postgres 18. El marco, el menú, el
registro, la sesión y la partida (201) pasan; una carrera multijugador con el
anfitrión dentro del marco y el invitado directo se ve en tiempo real a través
del proxy; las cabeceras son las de ManiType, sin `X-Frame-Options`; una IP
inventada no se cuela; y con ManiType caído y Nginx reiniciado, el portafolio
sigue en 200.

**Coste aceptado.** El primer despliegue lleva preparación a mano —DNS,
certificado, `.env`, secretos, hacer público el paquete— y un orden fijo
(`deployment.md` 11.3 y 11.4). A partir de ahí, solo push.

### ADR-024 · ManiRed se descarga desde un ícono de la barra — 2026-12-08 · **aceptada**

**Contexto.** ManiRed Analizador de red es una herramienta para Windows 10 y
11 (PowerShell, un ZIP de 56 KB) que muestra qué IP de un segmento están en
uso y cuáles libres. El propietario quiere ofrecerla en el sitio con un ícono
de red en la barra, entre ManiType y el selector de idioma, que al pulsarlo
muestre una descripción y un botón de descarga. Eligió un panel desplegable,
no una página aparte. No es un juego ni un proyecto con ficha: es un archivo
para descargar.

**Alternativas descartadas.**

| Opción | Por qué no |
|---|---|
| Una página propia | El propietario prefirió el panel: la descripción cabe en una tarjeta y se ahorra un clic |
| Cargarla en la API como `Project` o `Game` | Ningún modelo tiene archivo descargable: haría falta un campo de subida, una migración y un volumen servido para un único archivo |
| Servir el ZIP desde Django o `/media/` | Pasaría por un proceso con memoria contada (ADR-001); Nginx sirve un estático sin costo |
| Escribir a mano el tamaño y el SHA-256 | Basta cambiar el ZIP y olvidar el hash para publicar uno que no coincide, lo contrario de lo que promete |

**Decisión.**

- **Un `<details>` más en la barra**, como el submenú de ManiType (ADR-019):
  abre sin JavaScript, el teclado y los lectores de pantalla lo entienden, y
  el guion que ya existía lo cierra al pulsar fuera y con Escape. Pulsar el
  ícono es pulsar fuera del otro, así que nunca quedan dos abiertos.
- **En la barra ancha, solo el ícono.** El nombre del producto está oculto a
  la vista pero es el nombre accesible y el texto emergente. En el panel del
  teléfono se ven ícono y nombre, y la tarjeta se abre como acordeón.
- **La tarjeta** dice nombre, versión y sistema; qué hace; el botón
  «Descargar ZIP · 56 KB»; los dos pasos para abrirla (desbloquear el ZIP y
  abrir `Analizar red.cmd`); la licencia y el aviso de usarla solo en redes
  propias; y el SHA-256 del ZIP. Los textos están en `es.json` y `en.json`
  (sección `manired`); en inglés avisa que la aplicación está en español.
- **El ZIP es un archivo estático** en `apps/web/public/descargas/`, junto a
  la licencia (`manired-licencia.txt`). Nginx lo sirve con
  `max-age=0, must-revalidate`: una versión nueva se ve en la siguiente visita.
- **Tamaño y SHA-256 salen del propio archivo al compilar** (`lib/manired.ts`).
  La versión se escribe a mano, porque el nombre del ZIP dice «v2.1» para toda
  la serie 2.1.x. Si falta el ZIP o la licencia, el build se detiene, igual
  que cuando la API no responde (`lib/api.ts`).
- **Sin precarga.** El sitio precarga todo enlace visible (`prefetchAll`); el
  botón y la licencia llevan `data-astro-prefetch="false"`, o cada visita
  bajaría el ZIP sin pedirlo.
- **`download`** con el nombre completo del producto, para que se guarde con él.
- **Licencia gratuita y sin garantía.** Uso libre; se puede compartir el ZIP
  sin cambios y gratis; no se puede vender ni publicar modificada. Va dentro
  del ZIP (`LICENCIA.txt`) y enlazada desde la tarjeta.

**Verificación.** 30 comprobaciones en Chrome sobre el servidor de desarrollo
y una compilación de producción: las 26 páginas con cabecera llevan la
tarjeta, y `descargas/` sale con el ZIP y la licencia, con el mismo hash. Ver
`docs/qa.md`, revisión del 2026-12-08.

**Coste aceptado.** Publicar una versión nueva de ManiRed es un cambio en el
repositorio y un push, no un registro en el administrador (`deployment.md`
9). Cada versión suma unos 56 KB al historial de git. El ZIP no está firmado:
Windows marca lo descargado de internet y puede bloquear el guion o avisar
antes de abrirlo; por eso la tarjeta explica cómo desbloquearlo.
