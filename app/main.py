"""Aplicação FastAPI do sistema de recomendação de filmes."""

import os
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query, status

from app.catalog import SAMPLE_MOVIES
from app.database import Database
from app.recommender import recommend
from app.schemas import (
    Item,
    ItemCreate,
    PreferencesUpdate,
    Rating,
    RatingCreate,
    RecommendationResponse,
    User,
    UserCreate,
)


def create_app(database_path: str | Path | None = None) -> FastAPI:
    path = database_path or os.getenv("DATABASE_PATH", "data/recommendations.db")
    database = Database(path)
    database.seed_items(SAMPLE_MOVIES)

    application = FastAPI(
        title="CineRecomenda API",
        description=(
            "Sistema de recomendação de filmes com perfil de conteúdo TF-IDF, similaridade "
            "do cosseno e popularidade. Cadastre usuários, avalie filmes e consulte sugestões."
        ),
        version="1.0.0",
    )
    application.state.database = database

    @application.get("/health", tags=["Sistema"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @application.post("/users", response_model=User, status_code=status.HTTP_201_CREATED, tags=["Usuários"])
    def create_user(payload: UserCreate) -> dict[str, Any]:
        user = database.create_user(payload)
        if user is None:
            raise HTTPException(status_code=409, detail="Já existe um usuário com esse id.")
        return user

    @application.get("/users/{user_id}", response_model=User, tags=["Usuários"])
    def get_user(user_id: str) -> dict[str, Any]:
        user = database.get_user(user_id)
        if user is None:
            raise HTTPException(status_code=404, detail="Usuário não encontrado.")
        return user

    @application.put("/users/{user_id}/preferences", response_model=User, tags=["Usuários"])
    def update_preferences(user_id: str, payload: PreferencesUpdate) -> dict[str, Any]:
        user = database.update_preferences(user_id, payload.preferences)
        if user is None:
            raise HTTPException(status_code=404, detail="Usuário não encontrado.")
        return user

    @application.get("/items", response_model=list[Item], tags=["Itens"])
    def list_items() -> list[dict[str, Any]]:
        return database.list_items()

    @application.post("/items", response_model=Item, status_code=status.HTTP_201_CREATED, tags=["Itens"])
    def add_item(payload: ItemCreate) -> dict[str, Any]:
        item = database.add_item(payload)
        if item is None:
            raise HTTPException(status_code=409, detail="Já existe um item com esse id.")
        return item

    @application.post(
        "/users/{user_id}/ratings",
        response_model=Rating,
        status_code=status.HTTP_200_OK,
        tags=["Preferências"],
    )
    def rate_item(user_id: str, payload: RatingCreate) -> dict[str, Any]:
        if not database.save_rating(user_id, payload.item_id, payload.rating):
            if database.get_user(user_id) is None:
                raise HTTPException(status_code=404, detail="Usuário não encontrado.")
            raise HTTPException(status_code=404, detail="Item não encontrado.")
        return {"user_id": user_id, "item_id": payload.item_id, "rating": payload.rating}

    @application.get(
        "/recommendations/{user_id}",
        response_model=RecommendationResponse,
        tags=["Recomendações"],
    )
    def get_recommendations(
        user_id: str,
        limit: int = Query(default=10, ge=1, le=50),
    ) -> dict[str, Any]:
        user = database.get_user(user_id)
        if user is None:
            raise HTTPException(status_code=404, detail="Usuário não encontrado.")
        return {
            "user_id": user_id,
            "recommendations": recommend(
                database.list_items(),
                database.get_ratings(user_id),
                user["preferences"],
                limit,
            ),
        }

    return application


app = create_app()
