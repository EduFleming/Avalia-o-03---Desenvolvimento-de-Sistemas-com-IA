from fastapi.testclient import TestClient

from app.main import create_app


def make_client(tmp_path):
    return TestClient(create_app(tmp_path / "test.db"))


def test_catalog_and_recommendation_flow(tmp_path):
    with make_client(tmp_path) as client:
        catalog = client.get("/items")
        assert catalog.status_code == 200
        assert len(catalog.json()) >= 10

        created = client.post("/users", json={"id": "ana", "name": "Ana"})
        assert created.status_code == 201
        assert created.json()["preferences"] == []

        rating = client.post("/users/ana/ratings", json={"item_id": "filme-001", "rating": 5})
        assert rating.status_code == 200

        response = client.get("/recommendations/ana?limit=5")
        assert response.status_code == 200
        suggestions = response.json()["recommendations"]
        assert 1 <= len(suggestions) <= 5
        assert all(item["item"]["id"] != "filme-001" for item in suggestions)
        assert suggestions[0]["item"]["id"] in {"filme-002", "filme-009", "filme-012"}


def test_add_item_update_preferences_and_validation(tmp_path):
    with make_client(tmp_path) as client:
        assert client.post("/users", json={"id": "bia", "name": "Bia"}).status_code == 201
        updated = client.put(
            "/users/bia/preferences", json={"preferences": ["ficção científica", "aventura"]}
        )
        assert updated.status_code == 200
        assert updated.json()["preferences"] == ["ficção científica", "aventura"]

        item = {
            "id": "filme-novo",
            "title": "Exploradores do Espaço",
            "genres": ["ficcao cientifica", "aventura"],
            "description": "Uma tripulação parte em uma missão espacial distante.",
            "year": 2025,
            "average_rating": 4.0,
            "popularity": 0.5,
        }
        assert client.post("/items", json=item).status_code == 201
        assert client.post("/items", json=item).status_code == 409

        recommendations = client.get("/recommendations/bia?limit=50").json()["recommendations"]
        assert any(
            recommendation["item"]["id"] == "filme-novo"
            for recommendation in recommendations
        )
        assert client.post(
            "/users/bia/ratings", json={"item_id": "filme-novo", "rating": 6}
        ).status_code == 422


def test_unknown_user_and_item_return_not_found(tmp_path):
    with make_client(tmp_path) as client:
        assert client.get("/recommendations/inexistente").status_code == 404
        assert client.post(
            "/users/inexistente/ratings", json={"item_id": "filme-001", "rating": 4}
        ).status_code == 404
