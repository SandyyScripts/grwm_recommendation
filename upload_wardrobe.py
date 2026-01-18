#!/usr/bin/env python3
"""
Upload all clothing images to Supermemory.

This script:
1. Analyzes all images in images/ folder using OpenAI Vision API
2. Stores each garment in Supermemory for later retrieval

Usage:
    python upload_wardrobe.py --user sandy
"""
import argparse
import sys
from pathlib import Path

from logger import get_main_logger
from clothing_analyzer import batch_analyze
from memory_manager import add_garments_to_memory

log = get_main_logger()


def main():
    parser = argparse.ArgumentParser(
        description="Upload all clothing images to Supermemory"
    )
    parser.add_argument(
        "--user", "-u",
        required=True,
        help="Username for wardrobe storage"
    )
    parser.add_argument(
        "--dir", "-d",
        default="images",
        help="Directory containing clothing images (default: images)"
    )
    
    args = parser.parse_args()
    
    # Check directory exists
    image_dir = Path(args.dir)
    if not image_dir.is_dir():
        log.error(f"Directory not found: {args.dir}")
        sys.exit(1)
    
    log.info("")
    log.info("╔═══════════════════════════════════════════════════════════════╗")
    log.info("║           WARDROBE UPLOAD TO SUPERMEMORY                      ║")
    log.info("╚═══════════════════════════════════════════════════════════════╝")
    log.info("")
    log.info(f"User:      {args.user}")
    log.info(f"Directory: {image_dir.absolute()}")
    log.info("")
    
    # Step 1: Analyze all images
    log.info("═══════════════════════════════════════════════════════════════")
    log.info("STEP 1: Analyzing images with OpenAI Vision API")
    log.info("═══════════════════════════════════════════════════════════════")
    
    try:
        analyses = batch_analyze(str(image_dir))
    except Exception as e:
        log.error(f"Batch analysis failed: {e}")
        sys.exit(1)
    
    if not analyses:
        log.warning("No images were successfully analyzed")
        sys.exit(1)
    
    # Step 2: Upload to Supermemory
    log.info("")
    log.info("═══════════════════════════════════════════════════════════════")
    log.info("STEP 2: Uploading to Supermemory")
    log.info("═══════════════════════════════════════════════════════════════")
    
    try:
        total_garments = add_garments_to_memory(args.user, analyses)
    except Exception as e:
        log.error(f"Upload to Supermemory failed: {e}")
        sys.exit(1)
    
    # Summary
    log.info("")
    log.info("╔═══════════════════════════════════════════════════════════════╗")
    log.info("║                    UPLOAD COMPLETE! ✨                        ║")
    log.info("╠═══════════════════════════════════════════════════════════════╣")
    log.info(f"║  Images analyzed: {len(analyses):>5}                                     ║")
    log.info(f"║  Garments stored: {total_garments:>5}                                     ║")
    log.info(f"║  User:            {args.user:<20}                  ║")
    log.info("╚═══════════════════════════════════════════════════════════════╝")
    log.info("")
    log.info("You can now get recommendations with:")
    log.info(f"  python smart_outfit.py --user {args.user} --occasion casual")
    log.info("")


if __name__ == "__main__":
    main()
