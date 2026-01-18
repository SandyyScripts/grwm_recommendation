"""Configuration management for Wardrobe Styling App."""
import os
from dotenv import load_dotenv

load_dotenv()

# API Keys
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
SUPERMEMORY_API_KEY = os.getenv("SUPERMEMORY_API_KEY")

# Model Settings
VISION_MODEL = "gpt-4o"  # Best vision model available
TEMPERATURE = 0  # Deterministic output for consistent analysis

# Default Settings
DEFAULT_WEATHER = "sunny"
DEFAULT_SEASON = "spring"

# Vision API Prompt for clothing analysis
CLOTHING_ANALYSIS_PROMPT = """
You are a fashion expert analyzing a clothing photo from someone's wardrobe.

IMPORTANT: Analyze ONLY the MAIN garment that is the primary focus of the image.
- This is likely a single clothing item being photographed for a wardrobe catalog
- Ignore any background items, accessories worn by models, or items appearing accidentally
- Return details for exactly ONE garment per image

Return ONLY valid JSON (no markdown, no explanations).

Identify:
- category: top, bottom, overlay, footwear, accessory, or full_outfit (dress/jumpsuit/suit)
- subcategory: specific type (e.g., t-shirt, kurta, jeans, saree, dupatta, dress, shirt)
- color: primary color and any secondary accent colors
- pattern: solid, striped, checkered, floral, printed, embroidered, abstract
- material: fabric type if visible (cotton, silk, denim, linen, polyester, wool)
- occasion_fit: suitable occasions (casual, formal, party, traditional, office, loungewear)
- season_fit: suitable seasons (summer, winter, monsoon, all_season)
- style_tags: ML-friendly descriptive tags for matching
- notes: optional brief observation

JSON Schema:
{
  "image_id": "<filename>",
  "garments": [
    {
      "category": "<string>",
      "subcategory": "<string>",
      "color": {
        "primary": "<string>",
        "secondary": ["<string>"]
      },
      "pattern": "<string>",
      "material": "<string>",
      "occasion_fit": ["<string>"],
      "season_fit": ["<string>"],
      "style_tags": ["<string>"],
      "notes": "<string>"
    }
  ]
}
"""
