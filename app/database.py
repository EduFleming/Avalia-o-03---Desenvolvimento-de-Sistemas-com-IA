"""Persistência SQLite simples, suficiente para execução local e em contêiner."""

import json
import sqlite3
from pathlib import Path
from typing import Any

from app.schemas import ItemCreate, UserCreate


class Database:
    def __init__(self, path: str | Path):
        self.path = str(path)
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    def connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path, timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def initialize(self) -> None:
        with self.connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    preferences TEXT NOT NULL DEFAULT '[]'
                );
                CREATE TABLE IF NOT EXISTS items (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    genres TEXT NOT NULL,
                    description TEXT NOT NULL,
                    year INTEGER NOT NULL,
                    average_rating REAL NOT NULL,
                    popularity REAL NOT NULL
                );
                CREATE TABLE IF NOT EXISTS ratings (
                    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    item_id TEXT NOT NULL REFERENCES items(id) ON DELETE CASCADE,
                    rating REAL NOT NULL CHECK (rating >= 0.5 AND rating <= 5),
                    PRIMARY KEY (user_id, item_id)
                );
                """
            )

    def seed_items(self, items: list[ItemCreate]) -> None:
        with self.connect() as connection:
            connection.executemany(
                """INSERT OR IGNORE INTO items
                   (id, title, genres, description, year, average_rating, popularity)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                [self._item_values(item) for item in items],
            )

    @staticmethod
    def _item_values(item: ItemCreate) -> tuple[Any, ...]:
        return (
            item.id,
            item.title,
            json.dumps(item.genres, ensure_ascii=False),
            item.description,
            item.year,
            item.average_rating,
            item.popularity,
        )

    @staticmethod
    def _item(row: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": row["id"],
            "title": row["title"],
            "genres": json.loads(row["genres"]),
            "description": row["description"],
            "year": row["year"],
            "average_rating": row["average_rating"],
            "popularity": row["popularity"],
        }

    def create_user(self, user: UserCreate) -> dict[str, Any] | None:
        with self.connect() as connection:
            cursor = connection.execute(
                "INSERT OR IGNORE INTO users (id, name) VALUES (?, ?)",
                (user.id, user.name),
            )
            if cursor.rowcount == 0:
                return None
        return self.get_user(user.id)

    def get_user(self, user_id: str) -> dict[str, Any] | None:
        with self.connect() as connection:
            row = connection.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        if row is None:
            return None
        return {"id": row["id"], "name": row["name"], "preferences": json.loads(row["preferences"])}

    def update_preferences(self, user_id: str, preferences: list[str]) -> dict[str, Any] | None:
        normalized = list(dict.fromkeys(value.strip().lower() for value in preferences if value.strip()))
        with self.connect() as connection:
            cursor = connection.execute(
                "UPDATE users SET preferences = ? WHERE id = ?",
                (json.dumps(normalized, ensure_ascii=False), user_id),
            )
            if cursor.rowcount == 0:
                return None
        return self.get_user(user_id)

    def add_item(self, item: ItemCreate) -> dict[str, Any] | None:
        with self.connect() as connection:
            try:
                connection.execute(
                    """INSERT INTO items
                       (id, title, genres, description, year, average_rating, popularity)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    self._item_values(item),
                )
            except sqlite3.IntegrityError:
                return None
        return self.get_item(item.id)

    def get_item(self, item_id: str) -> dict[str, Any] | None:
        with self.connect() as connection:
            row = connection.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
        return self._item(row) if row else None

    def list_items(self) -> list[dict[str, Any]]:
        with self.connect() as connection:
            rows = connection.execute("SELECT * FROM items ORDER BY title").fetchall()
        return [self._item(row) for row in rows]

    def save_rating(self, user_id: str, item_id: str, rating: float) -> bool:
        with self.connect() as connection:
            try:
                connection.execute(
                    """INSERT INTO ratings (user_id, item_id, rating) VALUES (?, ?, ?)
                       ON CONFLICT(user_id, item_id) DO UPDATE SET rating = excluded.rating""",
                    (user_id, item_id, rating),
                )
            except sqlite3.IntegrityError:
                return False
        return True

    def get_ratings(self, user_id: str) -> list[dict[str, Any]]:
        with self.connect() as connection:
            rows = connection.execute(
                "SELECT item_id, rating FROM ratings WHERE user_id = ?", (user_id,)
            ).fetchall()
        return [dict(row) for row in rows]
