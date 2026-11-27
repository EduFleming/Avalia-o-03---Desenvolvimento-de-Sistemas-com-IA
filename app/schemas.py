"""Modelos de entrada e saída da API."""

from pydantic import BaseModel, ConfigDict, Field


class UserCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    id: str = Field(min_length=1, max_length=80)
    name: str = Field(min_length=1, max_length=120)


class User(BaseModel):
    id: str
    name: str
    preferences: list[str] = Field(default_factory=list)


class PreferencesUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    preferences: list[str] = Field(max_length=30)


class ItemCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    id: str = Field(min_length=1, max_length=80)
    title: str = Field(min_length=1, max_length=200)
    genres: list[str] = Field(min_length=1, max_length=20)
    description: str = Field(min_length=1, max_length=2000)
    year: int = Field(ge=1888, le=2100)
    average_rating: float = Field(ge=0, le=5)
    popularity: float = Field(ge=0, le=1)


class Item(ItemCreate):
    pass


class RatingCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    item_id: str = Field(min_length=1, max_length=80)
    rating: float = Field(ge=0.5, le=5)


class Rating(BaseModel):
    user_id: str
    item_id: str
    rating: float


class Recommendation(BaseModel):
    item: Item
    score: float = Field(ge=0, le=1)
    reason: str


class RecommendationResponse(BaseModel):
    user_id: str
    recommendations: list[Recommendation]
