"""El contrato de la API de juegos no puede filtrar las respuestas correctas."""

import pytest
from django.urls import reverse

from modules.games.models import Game, GameKind, QuizOption, QuizQuestion, Score

pytestmark = pytest.mark.django_db


@pytest.fixture
def quiz():
    game = Game.objects.create(slug="quiz", kind=GameKind.QUIZ, name_es="Quiz", description_es="x")
    question = QuizQuestion.objects.create(game=game, text_es="Pregunta", difficulty=1)
    QuizOption.objects.create(question=question, text_es="Sí", is_correct=True)
    QuizOption.objects.create(question=question, text_es="No", is_correct=False)
    return game


def test_questions_never_expose_the_answer(api_client, quiz):
    """Si `is_correct` sale por la API, el juego entero deja de tener sentido."""
    response = api_client.get(reverse("v1:quiz-questions", args=["quiz"]))
    assert "is_correct" not in response.content.decode()


def test_disabled_game_is_not_listed(api_client, quiz):
    Game.objects.create(slug="oculto", name_es="Oculto", description_es="x", enabled=False)
    slugs = [g["slug"] for g in api_client.get(reverse("v1:game-list")).json()]
    assert slugs == ["quiz"]


def test_session_endpoint_returns_a_token(api_client, quiz):
    response = api_client.post(reverse("v1:game-session", args=["quiz"]))
    assert response.status_code == 201
    assert response.json()["token"]


def test_submitting_without_a_token_fails_validation(api_client, quiz):
    response = api_client.post(
        reverse("v1:score-submit", args=["quiz"]), {"nickname": "p"}, format="json"
    )
    assert response.status_code == 400
    assert "token" in response.json()["errors"]


def test_full_quiz_submission_through_the_api(api_client, quiz):
    """Recorre la ruta completa vista → servicio → respuesta.

    Existe porque las pruebas del servicio, al llamarlo directamente, no
    detectaron que la vista pasaba un argumento que la firma no aceptaba.
    Probar las capas por separado deja huecos justo en las costuras.
    """
    question = quiz.questions.first()
    correct = question.options.get(is_correct=True)

    token = api_client.post(reverse("v1:game-session", args=["quiz"])).json()["token"]

    response = api_client.post(
        reverse("v1:score-submit", args=["quiz"]) + "?lang=es",
        {
            "token": token,
            "nickname": "pedro",
            "answers": [{"question": question.pk, "option": correct.pk}],
        },
        format="json",
    )

    assert response.status_code == 201
    body = response.json()
    assert body["score"] == 10  # dificultad 1 → 10 puntos
    assert body["correct"] == 1
    assert body["rank"] == 1
    # El repaso solo aparece DESPUÉS de corregir, nunca en /questions/.
    assert body["details"][0]["was_correct"] is True
    assert body["details"][0]["correct_option"] == correct.pk


def test_arcade_submission_through_the_api(api_client):
    """La misma costura, para el otro tipo de juego."""
    Game.objects.create(
        slug="snake",
        kind=GameKind.ARCADE,
        name_es="Snake",
        description_es="x",
        max_plausible_score=5000,
        min_duration_ms=3000,
    )
    token = api_client.post(reverse("v1:game-session", args=["snake"])).json()["token"]

    response = api_client.post(
        reverse("v1:score-submit", args=["snake"]),
        {"token": token, "nickname": "pedro", "score": 300, "duration_ms": 40_000},
        format="json",
    )

    assert response.status_code == 201
    assert response.json()["score"] == 300


@pytest.fixture
def arcade():
    return Game.objects.create(
        slug="arcade",
        kind=GameKind.ARCADE,
        name_es="Arcade",
        description_es="x",
        max_plausible_score=100_000,
        min_duration_ms=1_000,
    )


def test_las_estadisticas_extra_se_guardan_con_la_puntuacion(api_client, arcade):
    """Mejor racha y rondas viajan junto al récord.

    Sin ellas la tabla solo dice «cuántos puntos», que en un juego de combos
    esconde cómo se consiguieron: 420 encadenando vale distinto que 420 a
    trompicones.
    """
    token = api_client.post(reverse("v1:game-session", args=[arcade.slug])).data["token"]

    respuesta = api_client.post(
        reverse("v1:score-submit", args=[arcade.slug]),
        {
            "token": token,
            "nickname": "ana",
            "score": 420,
            "duration_ms": 40_000,
            "stats": {"best_combo": 7, "rounds": 12, "correct": 12, "total": 15},
        },
        format="json",
    )
    assert respuesta.status_code == 201
    assert Score.objects.get().meta == {
        "best_combo": 7,
        "rounds": 12,
        "correct": 12,
        "total": 15,
    }


def test_las_claves_desconocidas_no_entran_en_la_base(api_client, arcade):
    """El diccionario llega del navegador. Guardarlo tal cual dejaría que
    cualquiera escribiera lo que quisiera en la base con una petición."""
    token = api_client.post(reverse("v1:game-session", args=[arcade.slug])).data["token"]

    api_client.post(
        reverse("v1:score-submit", args=[arcade.slug]),
        {
            "token": token,
            "nickname": "ana",
            "score": 10,
            "duration_ms": 40_000,
            "stats": {"best_combo": 3, "basura": 999, "otra_cosa": 1},
        },
        format="json",
    )

    assert Score.objects.get().meta == {"best_combo": 3}


def test_unlisted_game_is_still_served(api_client, quiz):
    """Lo contrario de `enabled=False`: sigue en la respuesta, no en la rejilla.

    La barra de menús necesita ver la plataforma para dibujar su submenú, y
    la rejilla la descarta leyendo `listed`. Si el servidor la filtrara, el
    menú se quedaría sin su propio título.
    """
    Game.objects.create(
        slug="plataforma",
        kind=GameKind.SITE,
        name_es="Plataforma",
        description_es="x",
        embed_url="https://ejemplo.test",
        listed=False,
    )
    juegos = {g["slug"]: g for g in api_client.get(reverse("v1:game-list")).json()}
    assert juegos["plataforma"]["listed"] is False


def test_child_game_reports_its_platform_by_slug(api_client, quiz):
    padre = Game.objects.create(
        slug="plataforma",
        kind=GameKind.SITE,
        name_es="Plataforma",
        description_es="x",
        embed_url="https://ejemplo.test",
        listed=False,
    )
    Game.objects.create(
        slug="hijo",
        kind=GameKind.SITE,
        name_es="Hijo",
        description_es="x",
        embed_url="https://ejemplo.test/games/hijo",
        parent=padre,
    )
    juegos = {g["slug"]: g for g in api_client.get(reverse("v1:game-list")).json()}
    assert juegos["hijo"]["parent"] == "plataforma"
    assert juegos["plataforma"]["parent"] is None
