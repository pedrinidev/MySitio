"""Invariantes del modelo de juegos.

La barra de menús dibuja un solo nivel de submenú. Estas reglas impiden
guardar una jerarquía que ese menú no podría representar: sin ellas el fallo
aparecería al generar el sitio, lejos de donde se cometió.
"""

import pytest
from django.core.exceptions import ValidationError

from modules.games.models import Game, GameKind, Score

pytestmark = pytest.mark.django_db


@pytest.fixture
def plataforma():
    return Game.objects.create(
        slug="plataforma",
        kind=GameKind.SITE,
        name_es="Plataforma",
        description_es="x",
        embed_url="https://ejemplo.test",
        listed=False,
    )


def test_a_game_cannot_host_itself(plataforma):
    plataforma.parent = plataforma
    with pytest.raises(ValidationError) as error:
        plataforma.clean()
    assert "parent" in error.value.message_dict


def test_hierarchy_is_only_one_level_deep(plataforma):
    hijo = Game.objects.create(
        slug="hijo",
        kind=GameKind.SITE,
        name_es="Hijo",
        description_es="x",
        embed_url="https://ejemplo.test/games/hijo",
        parent=plataforma,
    )
    nieto = Game(
        slug="nieto",
        kind=GameKind.SITE,
        name_es="Nieto",
        description_es="x",
        embed_url="https://ejemplo.test/games/nieto",
        parent=hijo,
    )
    with pytest.raises(ValidationError) as error:
        nieto.clean()
    assert "parent" in error.value.message_dict


def test_a_site_game_still_needs_an_address(plataforma):
    plataforma.embed_url = ""
    with pytest.raises(ValidationError) as error:
        plataforma.clean()
    assert "embed_url" in error.value.message_dict


def test_a_platform_with_games_cannot_move_under_another(plataforma):
    """El nieto por el otro lado: mover una plataforma que YA tiene hijos.

    Comprobar solo que el padre nuevo no sea hijo de nadie deja pasar esto, y
    los hijos de la plataforma quedan a dos niveles, fuera del menú.
    """
    Game.objects.create(
        slug="hijo",
        kind=GameKind.SITE,
        name_es="Hijo",
        description_es="x",
        embed_url="https://ejemplo.test/games/hijo",
        parent=plataforma,
    )
    otra = Game.objects.create(slug="otra", name_es="Otra", description_es="x")
    plataforma.parent = otra
    with pytest.raises(ValidationError) as error:
        plataforma.clean()
    assert "parent" in error.value.message_dict


def test_saving_a_game_schedules_a_site_rebuild(monkeypatch, plataforma):
    """El menú y la rejilla son HTML estático: un juego cambiado en el
    administrador no se ve hasta que el sitio se reconstruye."""
    pedidas = []
    monkeypatch.setattr("modules.games.models.schedule_site_rebuild", pedidas.append)
    plataforma.listed = True
    plataforma.save()
    assert pedidas == ["juego:plataforma"]


def test_playing_does_not_schedule_a_rebuild(monkeypatch, plataforma):
    """Cada partida guarda una puntuación: si eso reconstruyera el sitio, un
    rato de juego gastaría minutos de GitHub Actions sin cambiar nada."""
    pedidas = []
    monkeypatch.setattr("modules.games.models.schedule_site_rebuild", pedidas.append)
    Score.objects.create(game=plataforma, nickname="ana", score=10, ip_hash="h")
    assert pedidas == []
