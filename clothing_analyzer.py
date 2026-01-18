"""Clothing image analyzer using OpenAI Vision API."""
import base64
import json
import os
from io import BytesIO
from pathlib import Path
from typing import List, Optional

from openai import OpenAI
from PIL import Image

import config
from models import GarmentAnalysis, Garment, ColorInfo
from logger import get_analyzer_logger

# Get logger
log = get_analyzer_logger()

# Register HEIC support
try:
    import pillow_heif
    pillow_heif.register_heif_opener()
    HEIC_SUPPORTED = True
    log.debug("HEIC support enabled via pillow-heif")
except ImportError:
    HEIC_SUPPORTED = False
    log.warning("pillow-heif not installed - HEIC support disabled")


def convert_image_to_jpeg_base64(image_path: str, max_size: int = 1024) -> str:
    """
    Convert any supported image format to JPEG base64.
    Resizes large images to reduce API costs.
    
    Args:
        image_path: Path to the image file
        max_size: Maximum dimension (width or height) in pixels
        
    Returns:
        Base64 encoded JPEG string
    """
    with Image.open(image_path) as img:
        original_size = img.size
        log.debug(f"Original image size: {original_size[0]}x{original_size[1]}")
        
        # Convert to RGB if necessary (for HEIC, PNG with alpha, etc.)
        if img.mode in ('RGBA', 'LA', 'P'):
            img = img.convert('RGB')
            log.debug(f"Converted from {img.mode} to RGB")
        elif img.mode != 'RGB':
            img = img.convert('RGB')
        
        # Resize if too large
        if max(img.size) > max_size:
            img.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
            log.debug(f"Resized to {img.size[0]}x{img.size[1]} (max: {max_size}px)")
        
        # Convert to JPEG bytes
        buffer = BytesIO()
        img.save(buffer, format='JPEG', quality=85)
        buffer.seek(0)
        
        encoded = base64.b64encode(buffer.read()).decode('utf-8')
        log.debug(f"Encoded to base64: {len(encoded)} chars")
        
        return encoded


def analyze_clothing(image_path: str, client: Optional[OpenAI] = None) -> GarmentAnalysis:
    """
    Analyze a clothing image using OpenAI Vision API.
    
    Args:
        image_path: Path to the clothing image
        client: Optional OpenAI client (creates one if not provided)
        
    Returns:
        GarmentAnalysis object with detected garments
        
    Raises:
        ValueError: If image cannot be processed
        Exception: If API call fails
    """
    path = Path(image_path)
    log.info(f"Analyzing image: {path.name}")
    
    if client is None:
        log.debug("Creating OpenAI client")
        client = OpenAI(api_key=config.OPENAI_API_KEY)
    
    if not path.exists():
        log.error(f"Image not found: {image_path}")
        raise ValueError(f"Image not found: {image_path}")
    
    # Check for HEIC support
    if path.suffix.lower() in ('.heic', '.heif'):
        if not HEIC_SUPPORTED:
            log.error("HEIC file detected but pillow-heif not installed")
            raise ValueError(
                f"HEIC file detected but pillow-heif not installed. "
                f"Install with: pip install pillow-heif"
            )
        log.debug("Processing HEIC format image")
    
    # Convert image to base64
    log.info(f"Converting image to JPEG base64...")
    try:
        image_base64 = convert_image_to_jpeg_base64(image_path)
    except Exception as e:
        log.error(f"Failed to process image: {e}")
        raise ValueError(f"Failed to process image {image_path}: {e}")
    
    # Call Vision API
    log.info(f"Calling OpenAI Vision API (model: {config.VISION_MODEL})...")
    try:
        response = client.chat.completions.create(
            model=config.VISION_MODEL,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": config.CLOTHING_ANALYSIS_PROMPT},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{image_base64}"
                            }
                        }
                    ]
                }
            ],
            temperature=config.TEMPERATURE,
            max_tokens=1000
        )
        log.info("Vision API response received")
    except Exception as e:
        log.error(f"Vision API call failed: {e}")
        raise Exception(f"Vision API call failed: {e}")
    
    # Parse response
    content = response.choices[0].message.content
    log.debug(f"Raw response length: {len(content)} chars")
    
    # Clean up response (remove markdown if present)
    content = content.strip()
    if content.startswith('```'):
        log.debug("Stripping markdown code blocks from response")
        lines = content.split('\n')
        content = '\n'.join(lines[1:-1] if lines[-1] == '```' else lines[1:])
    
    try:
        result = json.loads(content)
        log.debug("JSON parsing successful")
    except json.JSONDecodeError as e:
        log.error(f"Failed to parse API response as JSON: {e}")
        raise ValueError(f"Failed to parse API response as JSON: {e}\nResponse: {content}")
    
    # Update image_id with actual filename
    result['image_id'] = path.name
    
    # Validate and return
    analysis = GarmentAnalysis(**result)
    log.info(f"Found {len(analysis.garments)} garment(s) in {path.name}")
    
    for i, garment in enumerate(analysis.garments, 1):
        log.info(f"  → Garment {i}: {garment.color.primary} {garment.subcategory} ({garment.category})")
    
    return analysis


def batch_analyze(
    image_dir: str,
    extensions: tuple = ('.heic', '.heif', '.jpg', '.jpeg', '.png'),
    client: Optional[OpenAI] = None
) -> List[GarmentAnalysis]:
    """
    Analyze all clothing images in a directory.
    
    Args:
        image_dir: Path to directory containing images
        extensions: Tuple of valid image extensions
        client: Optional OpenAI client (reused for all calls)
        
    Returns:
        List of GarmentAnalysis objects
    """
    if client is None:
        log.debug("Creating shared OpenAI client for batch processing")
        client = OpenAI(api_key=config.OPENAI_API_KEY)
    
    dir_path = Path(image_dir)
    if not dir_path.is_dir():
        log.error(f"Not a directory: {image_dir}")
        raise ValueError(f"Not a directory: {image_dir}")
    
    results = []
    errors = []
    
    # Find all image files
    image_files = sorted([
        f for f in dir_path.iterdir()
        if f.suffix.lower() in extensions
    ])
    
    log.info(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    log.info(f"Starting batch analysis: {len(image_files)} images")
    log.info(f"Directory: {dir_path}")
    log.info(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    
    for i, image_file in enumerate(image_files, 1):
        log.info(f"")
        log.info(f"[{i}/{len(image_files)}] Processing: {image_file.name}")
        log.info(f"────────────────────────────────────────────")
        
        try:
            analysis = analyze_clothing(str(image_file), client)
            results.append(analysis)
        except Exception as e:
            errors.append((image_file.name, str(e)))
            log.error(f"Failed: {e}")
    
    log.info(f"")
    log.info(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    log.info(f"Batch analysis complete!")
    log.info(f"  ✓ Success: {len(results)} images")
    if errors:
        log.warning(f"  ✗ Failed: {len(errors)} images")
        for filename, error in errors:
            log.warning(f"    - {filename}: {error}")
    log.info(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    
    return results


if __name__ == "__main__":
    # Quick test
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python clothing_analyzer.py <image_path>")
        sys.exit(1)
    
    result = analyze_clothing(sys.argv[1])
    print(json.dumps(result.model_dump(), indent=2))
