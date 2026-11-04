/**
 * Animaciones — presets de GSAP centralizados.
 *
 * Todas las animaciones del sitio salen de aquí. Es intencional: cuando cada
 * componente inventa sus propias duraciones y curvas, el sitio deja de
 * sentirse como una sola pieza. Un único módulo también significa un único
 * sitio donde comprobar `prefers-reduced-motion`.
 *
 * Regla de rendimiento: se anima **solo `transform` y `opacity`**. Animar
 * `width`, `height`, `top` o `left` fuerza al navegador a recalcular el
 * diseño en cada fotograma, y en un Android de gama media eso son 20 fps.
 */

import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';

gsap.registerPlugin(ScrollTrigger);

/** Curva de referencia del sitio: arranque decidido, frenada larga. */
export const EASE = 'power3.out';

const MOBILE_BREAKPOINT = 768;

export function prefersReducedMotion(): boolean {
  return window.matchMedia('(prefers-reduced-motion: reduce)').matches;
}

export function isMobileViewport(): boolean {
  return window.innerWidth < MOBILE_BREAKPOINT;
}

/**
 * Revela los elementos marcados con `data-reveal` al entrar en pantalla.
 *
 * Si el visitante pidió menos movimiento, no anima: hace visible el contenido
 * de inmediato. Nunca se deja un elemento invisible por no haberse disparado
 * la animación — es la forma más fácil de publicar una página en blanco.
 */
export function initRevealAnimations(root: ParentNode = document): void {
  const elements = root.querySelectorAll<HTMLElement>('[data-reveal]');
  if (elements.length === 0) return;

  if (prefersReducedMotion()) {
    gsap.set(elements, { opacity: 1, y: 0 });
    return;
  }

  const mobile = isMobileViewport();

  elements.forEach((element) => {
    const delay = Number(element.dataset.revealDelay ?? 0);
    gsap.to(element, {
      opacity: 1,
      y: 0,
      duration: mobile ? 0.5 : 0.9,
      delay,
      ease: EASE,
      scrollTrigger: {
        trigger: element,
        // Se dispara cuando al elemento le falta el 12 % de la ventana para
        // entrar: la animación ya está en marcha cuando el ojo llega.
        start: 'top 88%',
        once: true,
      },
    });
  });
}

/**
 * Parte un texto en sus líneas REALES y devuelve el interior de cada una,
 * ya envuelto en una máscara que recorta lo que sobresale.
 *
 * No se adivina dónde rompe el texto: se escribe palabra por palabra, se le
 * pregunta al navegador a qué altura quedó cada una, y las que comparten
 * altura forman una línea. Así funciona con cualquier idioma, cualquier
 * ancho de pantalla y cualquier tipografía.
 *
 * Si algo sale mal se devuelve una lista vacía y el texto se queda tal cual
 * estaba: un titular sin animar se lee; un titular roto, no.
 */
function splitIntoLines(element: HTMLElement): HTMLElement[] {
  const original = element.textContent ?? '';
  if (!original.trim()) return [];

  const words = original.trim().split(/\s+/);
  element.textContent = '';

  const spans = words.map((word) => {
    const span = document.createElement('span');
    span.textContent = word;
    // `inline-block` para que cada palabra sea indivisible al medirla.
    span.style.display = 'inline-block';
    element.append(span, document.createTextNode(' '));
    return span;
  });

  // Agrupar por altura. Dos palabras de la misma línea comparten offsetTop;
  // el margen de 2 px absorbe los redondeos subpíxel.
  const lines: string[][] = [];
  let previousTop: number | null = null;
  for (const span of spans) {
    const top = span.offsetTop;
    if (previousTop === null || Math.abs(top - previousTop) > 2) {
      lines.push([]);
      previousTop = top;
    }
    lines[lines.length - 1]!.push(span.textContent ?? '');
  }

  if (lines.length === 0) {
    element.textContent = original;
    return [];
  }

  element.textContent = '';
  return lines.map((line) => {
    const mask = document.createElement('span');
    mask.style.display = 'block';
    mask.style.overflow = 'hidden';
    // Sin esto, las letras con rasgo descendente (g, j, p) se recortan.
    mask.style.paddingBottom = '0.12em';
    mask.style.marginBottom = '-0.12em';

    const inner = document.createElement('span');
    inner.style.display = 'block';
    inner.style.willChange = 'transform';
    inner.textContent = line.join(' ');

    mask.append(inner);
    element.append(mask);
    return inner;
  });
}

/**
 * Entrada del hero: escalonada, sin scroll, al cargar la página.
 * Es lo primero que se ve, así que no se delega a ScrollTrigger.
 *
 * El titular recibe un trato aparte: en vez de fundirse como el resto, sus
 * líneas SUBEN desde detrás de una máscara. La diferencia entre un título
 * que «aparece» y uno que «entra» es la que separa una plantilla de algo
 * hecho a mano — y cuesta una función, no un rediseño.
 */
export function playHeroIntro(container: HTMLElement): void {
  const all = Array.from(container.querySelectorAll<HTMLElement>('[data-hero-item]'));
  if (all.length === 0) return;

  const title = container.querySelector<HTMLElement>('[data-hero-title]');

  if (prefersReducedMotion()) {
    gsap.set(all, { opacity: 1, y: 0 });
    return;
  }

  const lines = title ? splitIntoLines(title) : [];
  // Si el titular se partió, se anima por líneas y sale del lote general.
  const rest = lines.length > 0 ? all.filter((element) => element !== title) : all;

  const tl = gsap.timeline({ delay: 0.1 });

  if (lines.length > 0 && title) {
    gsap.set(title, { opacity: 1, y: 0 });
    tl.fromTo(
      lines,
      { yPercent: 118 },
      { yPercent: 0, duration: 1.05, ease: 'power4.out', stagger: 0.075 },
      0,
    );
  }

  tl.fromTo(
    rest,
    { opacity: 0, y: 40 },
    { opacity: 1, y: 0, duration: 1.1, ease: EASE, stagger: 0.09 },
    lines.length > 0 ? 0.18 : 0,
  );

  // Red de seguridad.
  //
  // Un titular partido en líneas empieza ESCONDIDO detrás de su máscara. Si
  // la línea de tiempo no llegara a completarse —GSAP que falla, una pestaña
  // en segundo plano que no recibe fotogramas, un navegador que congela el
  // reloj— el titular se quedaría invisible para siempre. Eso es peor que no
  // animar nada, y contradice la regla del sitio: si el JavaScript no se
  // ejecuta, el contenido se ve igual.
  //
  // A los 2,5 s se fuerza el estado final. Si la animación terminó —el caso
  // normal— el temporizador se cancela y esto nunca llega a ejecutarse.
  const red = window.setTimeout(() => {
    if (lines.length > 0) gsap.set(lines, { yPercent: 0 });
    gsap.set(rest, { opacity: 1, y: 0 });
  }, 2500);
  tl.eventCallback('onComplete', () => window.clearTimeout(red));
}

/**
 * El resplandor del hero sigue al puntero, con mucha inercia.
 *
 * Es el efecto más barato que existe para que una página deje de sentirse
 * impresa: nada se mueve hasta que el visitante mueve el ratón, y entonces
 * el fondo responde. Se anima una variable CSS, no una propiedad de
 * disposición, así que el navegador solo repinta el degradado.
 *
 * Solo con puntero fino: en una pantalla táctil no hay cursor que seguir, y
 * registrar el evento sería gastar batería a cambio de nada.
 */
export function initPointerGlow(root: ParentNode = document): void {
  const glow = root.querySelector<HTMLElement>('[data-glow]');
  if (!glow) return;
  if (prefersReducedMotion() || !window.matchMedia('(pointer: fine)').matches) return;

  // Se interpolan NÚMEROS en un objeto y la unidad se añade al escribir. Es
  // más directo que pedirle a GSAP que tiña una variable CSS con unidades, y
  // deja el tipo en `number`, que es lo que quickTo espera.
  const posicion = { x: 50, y: 0 };
  const escribir = () => {
    glow.style.setProperty('--glow-x', `${posicion.x}%`);
    glow.style.setProperty('--glow-y', `${posicion.y}%`);
  };

  const moveX = gsap.quickTo(posicion, 'x', {
    duration: 1.2,
    ease: 'power2.out',
    onUpdate: escribir,
  });
  const moveY = gsap.quickTo(posicion, 'y', {
    duration: 1.2,
    ease: 'power2.out',
    onUpdate: escribir,
  });

  window.addEventListener(
    'pointermove',
    (event) => {
      moveX((event.clientX / window.innerWidth) * 100);
      // Amplitud corta en vertical: el resplandor nace arriba y debe
      // quedarse arriba. Moverlo entero convertiría un detalle en un truco.
      moveY((event.clientY / window.innerHeight) * 14);
    },
    { passive: true },
  );
}

/**
 * Foco que sigue al cursor dentro de las tarjetas.
 *
 * Un solo escuchador delegado para todas: cada tarjeta publica la posición
 * relativa del puntero en dos variables CSS y el estilo decide qué hacer con
 * ellas. Añadir una tarjeta nueva no exige tocar este archivo.
 */
export function initSpotlight(root: ParentNode = document): void {
  if (prefersReducedMotion() || !window.matchMedia('(pointer: fine)').matches) return;

  const host = root instanceof Document ? root.body : (root as HTMLElement);
  if (!host) return;

  host.addEventListener(
    'pointermove',
    (event) => {
      const target = (event.target as HTMLElement | null)?.closest<HTMLElement>('[data-spotlight]');
      if (!target) return;
      const box = target.getBoundingClientRect();
      target.style.setProperty('--mx', `${((event.clientX - box.left) / box.width) * 100}%`);
      target.style.setProperty('--my', `${((event.clientY - box.top) / box.height) * 100}%`);
    },
    { passive: true },
  );
}

/**
 * Parallax vertical ligado al scroll.
 *
 * Se **desactiva por completo en móvil**: `scrub` obliga al navegador a
 * recalcular en cada evento de scroll, y en un teléfono compite con el
 * desplazamiento nativo produciendo tirones. En escritorio la amplitud es
 * deliberadamente pequeña — un parallax que se nota es un parallax mal hecho.
 */
export function initParallax(root: ParentNode = document): void {
  if (prefersReducedMotion() || isMobileViewport()) return;

  root.querySelectorAll<HTMLElement>('[data-parallax]').forEach((element) => {
    const strength = Number(element.dataset.parallax ?? 0.15);
    gsap.to(element, {
      yPercent: strength * 100,
      ease: 'none',
      scrollTrigger: {
        trigger: element.parentElement ?? element,
        start: 'top bottom',
        end: 'bottom top',
        scrub: 0.6,
      },
    });
  });
}

/**
 * Cuenta un número hasta su valor final cuando entra en pantalla.
 * Usado en las métricas del servidor y en los datos de los proyectos.
 */
export function initCounters(root: ParentNode = document): void {
  root.querySelectorAll<HTMLElement>('[data-counter]').forEach((element) => {
    const target = Number(element.dataset.counter ?? 0);
    const decimals = Number(element.dataset.counterDecimals ?? 0);

    if (prefersReducedMotion()) {
      element.textContent = target.toFixed(decimals);
      return;
    }

    const state = { value: 0 };
    gsap.to(state, {
      value: target,
      duration: 1.6,
      ease: 'power2.out',
      scrollTrigger: { trigger: element, start: 'top 90%', once: true },
      onUpdate: () => {
        element.textContent = state.value.toFixed(decimals);
      },
    });
  });
}

/** Arranca todas las animaciones de la página. Se llama una sola vez. */
export function initPageAnimations(): void {
  document.documentElement.classList.add('js');
  initRevealAnimations();
  initParallax();
  initCounters();
  initPointerGlow();
  initSpotlight();

  const hero = document.querySelector<HTMLElement>('[data-hero]');
  if (hero) playHeroIntro(hero);
}

export { gsap, ScrollTrigger };
