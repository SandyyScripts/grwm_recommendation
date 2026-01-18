#!/usr/bin/env python3
"""
Smart outfit recommendation using LLM with wardrobe as RAG context.

This script:
1. Fetches your wardrobe from Supermemory
2. Sends it to GPT as context
3. Asks GPT to pick the best outfit for the occasion
4. Copies the recommended items to output folder

Usage:
    python smart_outfit.py --user sandy --occasion office
    python smart_outfit.py --user sandy --query "going on a date, want to look good"
"""
import argparse
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from openai import OpenAI

import config
from logger import get_main_logger
from memory_manager import MemoryManager

log = get_main_logger()

OUTFITS_DIR = "outfits"
DEFAULT_CLOTHES_DIR = "images"


def get_wardrobe_context(manager: MemoryManager, username: str) -> str:
    """Fetch wardrobe and format as context for LLM."""
    log.info("Fetching wardrobe from Supermemory...")
    
    results = manager.search_wardrobe(username, "clothing garment", limit=50)
    
    if not results:
        return ""
    
    # Format wardrobe as structured text
    tops = []
    bottoms = []
    others = []
    
    for r in results:
        meta = r.get("metadata", {})
        category = meta.get("category", "")
        item_desc = {
            "id": meta.get("image_id", ""),
            "type": meta.get("subcategory", ""),
            "color": meta.get("primary_color", ""),
            "pattern": meta.get("pattern", ""),
            "material": meta.get("material", ""),
            "description": r.get("content", "")[:100]
        }
        
        if category in ["top", "overlay"]:
            tops.append(item_desc)
        elif category == "bottom":
            bottoms.append(item_desc)
        else:
            others.append(item_desc)
    
    context = "## YOUR WARDROBE:\n\n"
    
    context += "### TOPS (shirts, t-shirts, kurtas):\n"
    for i, t in enumerate(tops, 1):
        context += f"{i}. [{t['id']}] {t['color']} {t['type']} - {t['pattern']}, {t['material']}\n"
    
    context += "\n### BOTTOMS (pants, jeans, skirts):\n"
    for i, b in enumerate(bottoms, 1):
        context += f"{i}. [{b['id']}] {b['color']} {b['type']} - {b['pattern']}, {b['material']}\n"
    
    if others:
        context += "\n### OTHER (accessories, footwear):\n"
        for i, o in enumerate(others, 1):
            context += f"{i}. [{o['id']}] {o['color']} {o['type']}\n"
    
    log.info(f"  Found {len(tops)} tops, {len(bottoms)} bottoms, {len(others)} others")
    
    return context


def ask_llm_for_outfit(
    wardrobe_context: str,
    occasion: str,
    query: str,
    client: OpenAI
) -> Dict:
    """Ask LLM to pick the best outfit from wardrobe."""
    
    prompt = f"""You are a personal stylist helping someone pick an outfit.

{wardrobe_context}

## REQUEST:
Occasion: {occasion}
Additional notes: {query}

## YOUR TASK:
Pick the BEST outfit combination from the wardrobe above. Consider:
1. Color coordination (complementary or matching colors)
2. Occasion appropriateness
3. Style coherence

## RESPONSE FORMAT (JSON only, no markdown):
{{
    "top_id": "<image_id of the top you recommend>",
    "top_reason": "<why this top>",
    "bottom_id": "<image_id of the bottom you recommend>",
    "bottom_reason": "<why this bottom>",
    "overall_look": "<describe the complete outfit look>",
    "styling_tip": "<one styling tip>"
}}
"""
    
    log.info("Asking GPT to pick the best outfit...")
    
    response = client.chat.completions.create(
        model="gpt-4o-mini",  # Cheaper and fast
        messages=[
            {"role": "system", "content": "You are a fashion stylist. Respond only with valid JSON."},
            {"role": "user", "content": prompt}
        ],
        temperature=0.7,  # Some creativity
        max_tokens=500
    )
    
    content = response.choices[0].message.content.strip()
    
    # Clean markdown if present
    if content.startswith("```"):
        lines = content.split("\n")
        content = "\n".join(lines[1:-1] if lines[-1] == "```" else lines[1:])
    
    try:
        result = json.loads(content)
        return result
    except json.JSONDecodeError:
        log.error(f"Failed to parse LLM response: {content}")
        return {}


def find_and_copy_item(image_id: str, clothes_dir: str, output_dir: Path, prefix: str) -> Optional[Path]:
    """Find image and copy to output folder."""
    clothes_path = Path(clothes_dir)
    
    for file in clothes_path.iterdir():
        if file.name.lower() == image_id.lower() or file.stem.lower() == Path(image_id).stem.lower():
            dest = output_dir / f"{prefix}_{file.name}"
            shutil.copy2(file, dest)
            return dest
    
    return None


def main():
    parser = argparse.ArgumentParser(description="Smart outfit recommendation using LLM")
    parser.add_argument("--user", "-u", required=True, help="Username")
    parser.add_argument("--occasion", "-o", default="casual",
                        choices=["casual", "formal", "party", "traditional", "office", "date", "outdoor"])
    parser.add_argument("--query", "-q", default="", help="Additional context or preferences")
    parser.add_argument("--clothes-dir", "-d", default=DEFAULT_CLOTHES_DIR)
    
    args = parser.parse_args()
    
    log.info("")
    log.info("╔═══════════════════════════════════════════════════════════════╗")
    log.info("║          SMART OUTFIT RECOMMENDATION (LLM + RAG)              ║")
    log.info("╚═══════════════════════════════════════════════════════════════╝")
    log.info(f"User:     {args.user}")
    log.info(f"Occasion: {args.occasion}")
    if args.query:
        log.info(f"Notes:    {args.query}")
    log.info("")
    
    # Step 1: Get wardrobe context
    log.info("═══════════════════════════════════════════════════════════════")
    log.info("Step 1: Loading your wardrobe...")
    log.info("═══════════════════════════════════════════════════════════════")
    
    try:
        manager = MemoryManager()
        wardrobe_context = get_wardrobe_context(manager, args.user)
    except Exception as e:
        log.error(f"Failed to load wardrobe: {e}")
        sys.exit(1)
    
    if not wardrobe_context:
        log.error("No wardrobe items found!")
        sys.exit(1)
    
    # Step 2: Ask LLM
    log.info("")
    log.info("═══════════════════════════════════════════════════════════════")
    log.info("Step 2: Consulting AI stylist...")
    log.info("═══════════════════════════════════════════════════════════════")
    
    try:
        openai_client = OpenAI(api_key=config.OPENAI_API_KEY)
        recommendation = ask_llm_for_outfit(
            wardrobe_context,
            args.occasion,
            args.query,
            openai_client
        )
    except Exception as e:
        log.error(f"LLM call failed: {e}")
        sys.exit(1)
    
    if not recommendation:
        log.error("Could not get recommendation")
        sys.exit(1)
    
    # Step 3: Copy items
    log.info("")
    log.info("═══════════════════════════════════════════════════════════════")
    log.info("Step 3: Preparing your outfit...")
    log.info("═══════════════════════════════════════════════════════════════")
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = Path(OUTFITS_DIR) / f"{timestamp}_{args.occasion}"
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Copy top
    top_id = recommendation.get("top_id", "")
    if top_id:
        log.info(f"  👕 TOP: {top_id}")
        log.info(f"     Reason: {recommendation.get('top_reason', '')}")
        dest = find_and_copy_item(top_id, args.clothes_dir, output_dir, "1_top")
        if dest:
            log.info(f"     ✓ Copied: {dest.name}")
    
    # Copy bottom
    bottom_id = recommendation.get("bottom_id", "")
    if bottom_id:
        log.info(f"  👖 BOTTOM: {bottom_id}")
        log.info(f"     Reason: {recommendation.get('bottom_reason', '')}")
        dest = find_and_copy_item(bottom_id, args.clothes_dir, output_dir, "2_bottom")
        if dest:
            log.info(f"     ✓ Copied: {dest.name}")
    
    # Save recommendation details
    info_file = output_dir / "outfit_info.json"
    with open(info_file, "w") as f:
        json.dump({
            "occasion": args.occasion,
            "query": args.query,
            "recommendation": recommendation
        }, f, indent=2)
    
    log.info("")
    log.info("╔═══════════════════════════════════════════════════════════════╗")
    log.info("║              OUTFIT READY! ✨                                 ║")
    log.info("╚═══════════════════════════════════════════════════════════════╝")
    log.info("")
    log.info(f"📝 {recommendation.get('overall_look', '')}")
    log.info(f"💡 Tip: {recommendation.get('styling_tip', '')}")
    log.info("")
    log.info(f"📁 {output_dir.absolute()}")
    log.info("")


if __name__ == "__main__":
    main()
