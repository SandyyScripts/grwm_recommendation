"""Pydantic data models for Wardrobe Styling App."""
from typing import List, Optional
from pydantic import BaseModel, Field


class ColorInfo(BaseModel):
    """Color information for a garment."""
    primary: str
    secondary: List[str] = Field(default_factory=list)


class Garment(BaseModel):
    """Single garment analysis result."""
    category: str  # top, bottom, overlay, footwear, accessory, full_outfit
    subcategory: str  # specific type
    color: ColorInfo
    pattern: str
    material: Optional[str] = None
    occasion_fit: List[str] = Field(default_factory=list)
    season_fit: List[str] = Field(default_factory=list)
    style_tags: List[str] = Field(default_factory=list)
    notes: Optional[str] = None


class GarmentAnalysis(BaseModel):
    """Complete analysis result for an image."""
    image_id: str
    garments: List[Garment]


class UserPreferences(BaseModel):
    """User style preferences."""
    username: str
    favorite_colors: List[str] = Field(default_factory=list)
    preferred_styles: List[str] = Field(default_factory=list)
    body_type: Optional[str] = None
    avoid_patterns: List[str] = Field(default_factory=list)


class OutfitSuggestion(BaseModel):
    """A suggested outfit combination."""
    top: Optional[Garment] = None
    bottom: Optional[Garment] = None
    overlay: Optional[Garment] = None
    footwear: Optional[Garment] = None
    accessories: List[Garment] = Field(default_factory=list)
    occasion: str
    reasoning: str


class WeatherInfo(BaseModel):
    """Weather information for recommendations."""
    condition: str = "sunny"  # sunny, cloudy, rainy, cold
    temperature: Optional[int] = None  # in celsius
    season: str = "spring"  # spring, summer, monsoon, winter
