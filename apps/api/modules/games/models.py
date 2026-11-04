"""Juegos interactivos y sus puntuaciones."""

from __future__ import annotations

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.utils.translation import gettext_lazy as _

from core.models import OrderedModel, TimeStampedModel
from core.webhooks import schedule_site_rebuild


class GameKind(models.TextChoices):
    """Cómo se puntúa el juego.

    QUIZ se corrige en el servidor a partir de las respuestas; ARCADE recibe
    una puntuación ya calculada por el cliente y solo puede validarse por
    plausibilidad. Son dos modelos de confianza distintos y el código tiene
    que distinguirlos explícitamente.

    SITE no se juega aquí: es un proyecto con su propio servidor, su propia
    base de datos y su propio ranking, que se abre a pantalla completa. No
    envía puntuaciones a esta API, así que no tiene tabla de récords — la
    suya es suya.
    """

    QUIZ = "quiz", _("Cuestionario (se corrige en el servidor)")
    ARCADE = "arcade", _("Arcade (puntuación enviada por el cliente)")
    SITE = "site", _("Sitio propio (se abre a pantalla completa)")


class Game(OrderedModel):
    slug = models.SlugField(_("slug"), max_length=40, unique=True)
    kind = models.CharField(
        _("tipo"),
        max_length=10,
        choices=GameKind.choices,
        default=GameKind.ARCADE,
    )
    name_es = models.CharField(_("nombre (ES)"), max_length=80)
    name_en = models.CharField(_("nombre (EN)"), max_length=80, blank=True)
    description_es = models.CharField(_("descripción (ES)"), max_length=255)
    description_en = models.CharField(_("descripción (EN)"), max_length=255, blank=True)
    icon = models.CharField(_("icono"), max_length=40, blank=True)
    cover = models.ImageField(
        _("portada"),
        upload_to="games/",
        blank=True,
        help_text=_("La que se ve en la tarjeta del listado de juegos."),
    )
    repo_url = models.URLField(
        _("repositorio"),
        blank=True,
        help_text=_(
            "Si el juego tiene su propio repositorio, se enlaza junto a la "
            "descripción. Vale para los que se desarrollaron aparte y luego "
            "se integraron aquí."
        ),
    )
    embed_url = models.URLField(
        _("sitio incrustado"),
        blank=True,
        help_text=_(
            "Solo para el tipo «sitio propio»: la dirección que se abre a "
            "pantalla completa. El destino debe permitir expresamente que "
            "pedrinidev.com lo muestre dentro de un marco."
        ),
    )
    enabled = models.BooleanField(_("activo"), default=True, db_index=True)

    # ── pertenencia a una plataforma ──────────────────────────────────
    #
    # Un sitio propio puede traer sus propios juegos dentro. ManiType es el
    # caso: la plataforma se abre entera, pero cada uno de sus juegos tiene
    # enlace directo y merece tarjeta en la rejilla. Declarar la relación
    # aquí —en vez de listar los hijos a mano en la barra de menús— deja que
    # añadir un cuarto juego sea un registro en el administrador y no un
    # despliegue.
    parent = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        related_name="children",
        null=True,
        blank=True,
        verbose_name=_("plataforma"),
        help_text=_(
            "Si este juego vive dentro de otro sitio propio, el juego que lo "
            "aloja. Los hermanos se agrupan juntos en la barra de menús."
        ),
    )
    listed = models.BooleanField(
        _("en el listado"),
        default=True,
        help_text=_(
            "Si se desmarca, el juego conserva su página pero desaparece de "
            "la rejilla de Juegos. Es lo que corresponde a una plataforma "
            "que ya tiene su propia entrada en el menú."
        ),
    )

    max_plausible_score = models.PositiveIntegerField(
        _("puntuación máxima creíble"),
        default=10_000,
        help_text=_("Cualquier envío por encima de este valor se rechaza."),
    )
    min_duration_ms = models.PositiveIntegerField(
        _("duración mínima (ms)"),
        default=3_000,
        help_text=_("Una partida más corta que esto no es humana."),
    )

    class Meta(OrderedModel.Meta):
        verbose_name = _("juego")
        verbose_name_plural = _("juegos")

    def clean(self) -> None:
        # Sin esta barrera, un juego de tipo «sitio propio» sin dirección se
        # guardaría sin protestar y la página de detalle quedaría en blanco.
        # Falla al guardar, que es cuando hay alguien mirando.
        if self.kind == GameKind.SITE and not self.embed_url:
            raise ValidationError(
                {"embed_url": _("Un juego de tipo «sitio propio» necesita una dirección.")}
            )

        if self.parent_id is None:
            return

        # La barra de menús dibuja UN nivel de submenú. Estas dos barreras no
        # son celo: sin ellas, un ciclo o un nieto producirían un menú que no
        # se puede dibujar, y el fallo aparecería al generar el sitio —lejos
        # de donde se cometió— en vez de al guardar.
        if self.parent_id == self.pk:
            raise ValidationError({"parent": _("Un juego no puede alojarse a sí mismo.")})

        if self.parent.parent_id is not None:
            raise ValidationError(
                {
                    "parent": _(
                        "«%(padre)s» ya vive dentro de otra plataforma. El menú "
                        "solo dibuja un nivel de submenú."
                    )
                    % {"padre": self.parent.name_es}
                }
            )

        # El mismo nieto, visto desde el otro extremo: meter DENTRO de otra
        # plataforma un juego que ya aloja a otros. Sin esta comprobación,
        # mover ManiType bajo Snake pasaba sin protestar y sus tres juegos
        # quedaban a dos niveles —fuera del menú—.
        if self.pk is not None and self.children.exists():
            raise ValidationError(
                {
                    "parent": _(
                        "«%(nombre)s» ya aloja otros juegos, así que no puede vivir "
                        "dentro de otra plataforma. El menú solo dibuja un nivel."
                    )
                    % {"nombre": self.name_es}
                }
            )

    def save(self, *args, **kwargs) -> None:
        super().save(*args, **kwargs)
        # Cualquier cambio de un juego cambia HTML estático: la rejilla, su
        # página y, si pertenece a una plataforma, el submenú de la barra. A
        # diferencia de un proyecto, se reconstruye también al desactivarlo o
        # al sacarlo del listado: desaparecer es un cambio. Las puntuaciones
        # (`Score`) no pasan por aquí, así que jugar no dispara nada.
        schedule_site_rebuild(f"juego:{self.slug}")

    def __str__(self) -> str:
        return self.name_es


class QuizQuestion(OrderedModel):
    game = models.ForeignKey(
        Game,
        on_delete=models.CASCADE,
        related_name="questions",
        verbose_name=_("juego"),
    )
    text_es = models.TextField(_("pregunta (ES)"))
    text_en = models.TextField(_("pregunta (EN)"), blank=True)
    explanation_es = models.TextField(
        _("explicación (ES)"),
        blank=True,
        help_text=_("Se muestra después de responder. Es lo que convierte el juego en algo útil."),
    )
    explanation_en = models.TextField(_("explicación (EN)"), blank=True)
    difficulty = models.PositiveSmallIntegerField(
        _("dificultad"),
        default=1,
        choices=[(1, _("Fácil · 10 pts")), (2, _("Media · 20 pts")), (3, _("Difícil · 30 pts"))],
    )
    enabled = models.BooleanField(_("activa"), default=True)

    class Meta(OrderedModel.Meta):
        verbose_name = _("pregunta")
        verbose_name_plural = _("preguntas")

    def __str__(self) -> str:
        return self.text_es[:70]

    @property
    def points(self) -> int:
        return self.difficulty * 10


class QuizOption(OrderedModel):
    question = models.ForeignKey(
        QuizQuestion,
        on_delete=models.CASCADE,
        related_name="options",
        verbose_name=_("pregunta"),
    )
    text_es = models.CharField(_("opción (ES)"), max_length=255)
    text_en = models.CharField(_("opción (EN)"), max_length=255, blank=True)
    is_correct = models.BooleanField(_("es correcta"), default=False)

    class Meta(OrderedModel.Meta):
        verbose_name = _("opción")
        verbose_name_plural = _("opciones")

    def __str__(self) -> str:
        return self.text_es


class Score(TimeStampedModel):
    game = models.ForeignKey(
        Game,
        on_delete=models.CASCADE,
        related_name="scores",
        verbose_name=_("juego"),
    )
    nickname = models.CharField(_("apodo"), max_length=16)
    score = models.PositiveIntegerField(_("puntuación"), validators=[MinValueValidator(0)])
    duration_ms = models.PositiveIntegerField(_("duración (ms)"), default=0)
    meta = models.JSONField(_("detalle"), default=dict, blank=True)
    # Hash con sal, nunca la IP. Sirve igual para limitar abuso y deja de ser
    # un dato personal identificable.
    ip_hash = models.CharField(max_length=64, editable=False, db_index=True)

    class Meta:
        ordering = ("-score", "created_at")
        verbose_name = _("puntuación")
        verbose_name_plural = _("puntuaciones")
        indexes = [
            # Exactamente la consulta del ranking: filtrar por juego y ordenar
            # por puntuación descendente. Sin este índice, SQLite ordena la
            # tabla entera en cada petición.
            models.Index(fields=["game", "-score", "created_at"], name="score_ranking_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.nickname}: {self.score}"
