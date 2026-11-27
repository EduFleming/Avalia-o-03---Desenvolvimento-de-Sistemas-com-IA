from app.recommender import recommend, tokenize


def make_item(item_id, title, genres, description, rating=4.0, popularity=0.5):
    return {
        "id": item_id,
        "title": title,
        "genres": genres,
        "description": description,
        "year": 2020,
        "average_rating": rating,
        "popularity": popularity,
    }


def test_tokenize_normalizes_accents_and_case():
    assert tokenize("Ficção Científica") == ["ficcao", "cientifica"]


def test_recommendation_excludes_rated_items_and_prefers_similar_content():
    items = [
        make_item("fantasia", "Mundo Mágico", ["fantasia", "aventura"], "Uma jornada encantada."),
        make_item("romance", "Amor na Cidade", ["romance"], "Um casal se apaixona."),
        make_item("fantasia-2", "Floresta Encantada", ["fantasia"], "Criaturas vivem em uma floresta."),
    ]

    result = recommend(
        items,
        ratings=[{"item_id": "fantasia", "rating": 5}],
        preferences=[],
        limit=10,
    )

    recommended_ids = [entry["item"]["id"] for entry in result]
    assert "fantasia" not in recommended_ids
    assert recommended_ids[0] == "fantasia-2"


def test_preferences_drive_content_recommendations_for_new_user():
    items = [
        make_item("space", "Viagem Espacial", ["ficcao cientifica"], "Uma missão explora o espaço."),
        make_item("love", "História de Amor", ["romance"], "Um casal começa uma vida juntos."),
    ]

    result = recommend(items, ratings=[], preferences=["ficção científica"], limit=5)

    assert result[0]["item"]["id"] == "space"
    assert result[0]["score"] > result[1]["score"]


def test_recommend_returns_empty_for_empty_catalog_or_nonpositive_limit():
    assert recommend([], [], [], limit=5) == []
    assert recommend([make_item("one", "Um", ["drama"], "Descrição")], [], [], limit=0) == []
