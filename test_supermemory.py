#!/usr/bin/env python3
"""
Test Supermemory search with various outfit scenarios.

Usage:
    python test_supermemory.py --user sandy
    python test_supermemory.py --user sandy --query "blue formal shirt"
"""
import argparse
import sys
from typing import List, Dict

from logger import get_main_logger
from memory_manager import MemoryManager

log = get_main_logger()

TEST_QUERIES = [
    {"name": "Office", "query": "formal professional office"},
    {"name": "Date", "query": "stylish romantic date"},
    {"name": "Casual", "query": "casual comfortable everyday"},
    {"name": "Party", "query": "party festive celebration"},
    {"name": "Outdoor", "query": "outdoor sporty comfortable"},
]


def run_test(manager: MemoryManager, username: str, name: str, query: str) -> bool:
    """Run a single test query."""
    log.info(f"")
    log.info(f"🧪 TEST: {name}")
    log.info(f"   Query: \"{query}\"")
    
    try:
        results = manager.search_wardrobe(username, query, limit=3)
        
        if not results:
            log.warning("   ⚠️ No results")
            return False
        
        for i, r in enumerate(results, 1):
            meta = r.get("metadata", {})
            log.info(f"   {i}. {meta.get('primary_color', '?')} {meta.get('subcategory', '?')} (score: {r.get('score', 0):.2f})")
        
        return True
    except Exception as e:
        log.error(f"   ✗ Failed: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(description="Test Supermemory search")
    parser.add_argument("--user", "-u", required=True, help="Username")
    parser.add_argument("--query", "-q", help="Custom query")
    
    args = parser.parse_args()
    
    log.info("")
    log.info("╔═══════════════════════════════════════════════════════════════╗")
    log.info("║              SUPERMEMORY TEST                                 ║")
    log.info("╚═══════════════════════════════════════════════════════════════╝")
    log.info(f"User: {args.user}")
    log.info("")
    
    try:
        manager = MemoryManager()
    except Exception as e:
        log.error(f"Failed to connect: {e}")
        sys.exit(1)
    
    # Get stats first
    log.info("═══════════════════════════════════════════════════════════════")
    log.info("Wardrobe Contents:")
    log.info("═══════════════════════════════════════════════════════════════")
    
    stats = manager.get_wardrobe_stats(args.user)
    log.info(f"  Total: {stats['total']} items")
    log.info(f"  Tops: {stats.get('tops', 0)}")
    log.info(f"  Bottoms: {stats.get('bottoms', 0)}")
    
    if stats['total'] == 0:
        log.warning("No items found! Run upload_wardrobe.py first.")
        sys.exit(1)
    
    # Run tests
    log.info("")
    log.info("═══════════════════════════════════════════════════════════════")
    log.info("Running Tests:")
    log.info("═══════════════════════════════════════════════════════════════")
    
    if args.query:
        run_test(manager, args.user, "Custom", args.query)
    else:
        passed = 0
        for test in TEST_QUERIES:
            if run_test(manager, args.user, test["name"], test["query"]):
                passed += 1
        
        log.info("")
        log.info(f"✓ Passed: {passed}/{len(TEST_QUERIES)}")
    
    log.info("")


if __name__ == "__main__":
    main()
