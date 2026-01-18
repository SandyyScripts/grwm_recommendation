"""Supermemory integration for storing and retrieving wardrobe items."""
import json
from typing import List, Optional, Dict, Any

from models import GarmentAnalysis, Garment, UserPreferences
from logger import get_memory_logger

# Get logger
log = get_memory_logger()

# Try to import supermemory, provide helpful error if not installed
try:
    from supermemory import Supermemory
    SUPERMEMORY_AVAILABLE = True
    log.debug("Supermemory SDK loaded successfully")
except ImportError:
    SUPERMEMORY_AVAILABLE = False
    log.warning("supermemory not installed. Install with: pip install supermemory")

import config


def _garment_to_text(garment: Garment, image_id: str) -> str:
    """Convert a garment to searchable text description."""
    parts = [
        f"{garment.color.primary} {garment.subcategory}",
        f"({garment.category})",
    ]
    
    if garment.color.secondary:
        parts.append(f"with {', '.join(garment.color.secondary)} accents")
    
    if garment.pattern and garment.pattern != "solid":
        parts.append(f"{garment.pattern} pattern")
    
    if garment.material:
        parts.append(f"made of {garment.material}")
    
    if garment.occasion_fit:
        parts.append(f"suitable for {', '.join(garment.occasion_fit)}")
    
    if garment.season_fit:
        parts.append(f"good for {', '.join(garment.season_fit)}")
    
    if garment.style_tags:
        parts.append(f"style: {', '.join(garment.style_tags)}")
    
    return " ".join(parts)


def _garment_to_metadata(garment: Garment, image_id: str) -> Dict[str, Any]:
    """Convert a garment to Supermemory metadata."""
    return {
        "type": "garment",
        "image_id": image_id,
        "category": garment.category,
        "subcategory": garment.subcategory,
        "primary_color": garment.color.primary,
        "pattern": garment.pattern,
        "material": garment.material or "unknown",
    }


class MemoryManager:
    """Manages wardrobe memories in Supermemory."""
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize the memory manager.
        
        Args:
            api_key: Supermemory API key (uses config if not provided)
        """
        if not SUPERMEMORY_AVAILABLE:
            log.error("Supermemory SDK not installed")
            raise ImportError(
                "supermemory package not installed. "
                "Install with: pip install supermemory"
            )
        
        log.info("Initializing Supermemory connection...")
        self.client = Supermemory(api_key=api_key or config.SUPERMEMORY_API_KEY)
        log.info("Supermemory connection established")
    
    def add_garment(
        self,
        username: str,
        garment: Garment,
        image_id: str
    ) -> str:
        """
        Add a garment to the user's wardrobe memory.
        
        Args:
            username: User identifier (used as container_tag)
            garment: Garment object to store
            image_id: Source image identifier
            
        Returns:
            Document ID from Supermemory
        """
        content = _garment_to_text(garment, image_id)
        metadata = _garment_to_metadata(garment, image_id)
        container_tag = f"wardrobe-{username}"
        
        log.debug(f"Adding garment to memory:")
        log.debug(f"  Container: {container_tag}")
        log.debug(f"  Content: {content[:80]}...")
        
        log.info(f"Storing: {garment.color.primary} {garment.subcategory} → Supermemory")
        
        # Use correct SDK parameters: container_tag (snake_case)
        response = self.client.add(
            content=content,
            container_tag=container_tag,
            metadata=metadata
        )
        
        doc_id = getattr(response, 'id', None) or str(response)
        log.info(f"  ✓ Stored with ID: {str(doc_id)[:20]}...")
        
        return str(doc_id)
    
    def add_analysis(
        self,
        username: str,
        analysis: GarmentAnalysis
    ) -> List[str]:
        """
        Add all garments from an analysis to memory.
        
        Args:
            username: User identifier
            analysis: Complete garment analysis
            
        Returns:
            List of document IDs
        """
        log.info(f"Adding {len(analysis.garments)} garment(s) from {analysis.image_id}")
        
        doc_ids = []
        for i, garment in enumerate(analysis.garments, 1):
            log.debug(f"  Processing garment {i}/{len(analysis.garments)}")
            doc_id = self.add_garment(username, garment, analysis.image_id)
            doc_ids.append(doc_id)
        
        return doc_ids
    
    def search_wardrobe(
        self,
        username: str,
        query: str,
        filters: Optional[Dict[str, Any]] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Search the user's wardrobe for matching items.
        
        Args:
            username: User identifier
            query: Natural language search query
            filters: Optional metadata filters (e.g., {"category": "top"})
            limit: Maximum number of results
            
        Returns:
            List of matching garment memories
        """
        container_tag = f"wardrobe-{username}"
        
        log.info(f"🔍 Searching wardrobe: \"{query}\"")
        log.debug(f"  Container: {container_tag}")
        log.debug(f"  Limit: {limit}")
        
        # Use correct SDK method: client.search.execute() with container_tags (plural, list)
        response = self.client.search.execute(
            q=query,
            container_tags=[container_tag],
            limit=limit
        )
        
        # Extract results from response
        results = []
        if hasattr(response, 'results'):
            for r in response.results:
                # Content is in chunks, not directly on the result
                content = ""
                if hasattr(r, 'chunks') and r.chunks:
                    content = r.chunks[0].content if r.chunks[0].content else ""
                
                # Also try title as fallback
                if not content and hasattr(r, 'title') and r.title:
                    content = r.title
                
                result_dict = {
                    "content": content,
                    "title": getattr(r, 'title', '') or '',
                    "score": getattr(r, 'score', 0) or 0,
                    "metadata": getattr(r, 'metadata', {}) or {},
                    "document_id": getattr(r, 'document_id', '') or ''
                }
                results.append(result_dict)
        
        log.info(f"  Found {len(results)} matching item(s)")
        
        for i, item in enumerate(results[:5], 1):  # Log first 5
            content = item.get("content", "")[:50] if item.get("content") else item.get("title", "")[:50]
            score = item.get("score", 0)
            log.debug(f"    {i}. (score: {score:.2f}) {content}...")
        
        return results
    
    def get_user_profile(self, username: str) -> Dict[str, Any]:
        """
        Get or create user profile from Supermemory.
        
        Args:
            username: User identifier
            
        Returns:
            User profile dict
        """
        log.info(f"Fetching profile for user: {username}")
        
        try:
            # Search for user preferences
            results = self.search_wardrobe(username, "user preferences", limit=1)
            if results:
                log.info("  ✓ Profile found")
                return results[0]
            else:
                log.warning(f"  No profile found, returning empty profile")
                return {"username": username, "preferences": {}}
        except Exception as e:
            log.warning(f"  Profile fetch failed: {e}")
            return {"username": username, "preferences": {}}
    
    def update_user_preferences(
        self,
        username: str,
        preferences: UserPreferences
    ) -> str:
        """
        Store user preferences in memory.
        
        Args:
            username: User identifier
            preferences: User style preferences
            
        Returns:
            Document ID
        """
        log.info(f"Updating preferences for user: {username}")
        
        content = f"User preferences for {username}: "
        content += f"Favorite colors: {', '.join(preferences.favorite_colors)}. "
        content += f"Preferred styles: {', '.join(preferences.preferred_styles)}. "
        if preferences.avoid_patterns:
            content += f"Avoid: {', '.join(preferences.avoid_patterns)}. "
        
        log.debug(f"  Content: {content}")
        
        response = self.client.add(
            content=content,
            container_tag=f"user-{username}",
            metadata={
                "type": "user_preferences",
                "username": username,
            }
        )
        
        doc_id = getattr(response, 'id', None) or str(response)
        log.info(f"  ✓ Preferences saved with ID: {str(doc_id)[:20]}...")
        
        return str(doc_id)
    
    def get_wardrobe_stats(self, username: str) -> Dict[str, int]:
        """
        Get statistics about the user's wardrobe.
        
        Args:
            username: User identifier
            
        Returns:
            Dict with counts by category
        """
        log.info(f"Getting wardrobe stats for: {username}")
        
        # Just do a general search to count items
        results = self.search_wardrobe(username, "clothing garment", limit=100)
        
        stats = {
            "total": len(results),
            "tops": 0,
            "bottoms": 0,
            "overlays": 0,
            "footwear": 0,
            "accessories": 0,
            "full_outfits": 0
        }
        
        # Count by category from metadata
        for item in results:
            metadata = item.get("metadata", {})
            category = metadata.get("category", "")
            if category == "top":
                stats["tops"] += 1
            elif category == "bottom":
                stats["bottoms"] += 1
            elif category == "overlay":
                stats["overlays"] += 1
            elif category == "footwear":
                stats["footwear"] += 1
            elif category == "accessory":
                stats["accessories"] += 1
            elif category == "full_outfit":
                stats["full_outfits"] += 1
        
        log.info(f"  Total items in wardrobe: {stats['total']}")
        
        return stats


# Convenience functions for CLI usage
def add_garments_to_memory(username: str, analyses: List[GarmentAnalysis]) -> int:
    """Add multiple garment analyses to memory. Returns count of items added."""
    log.info(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    log.info(f"Adding {len(analyses)} analysis result(s) to Supermemory")
    log.info(f"User: {username}")
    log.info(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    
    manager = MemoryManager()
    total = 0
    
    for i, analysis in enumerate(analyses, 1):
        log.info(f"")
        log.info(f"[{i}/{len(analyses)}] Image: {analysis.image_id}")
        doc_ids = manager.add_analysis(username, analysis)
        total += len(doc_ids)
    
    log.info(f"")
    log.info(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    log.info(f"✓ Successfully added {total} garments to memory!")
    log.info(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    
    return total


def search_user_wardrobe(username: str, query: str) -> List[Dict]:
    """Search a user's wardrobe."""
    manager = MemoryManager()
    return manager.search_wardrobe(username, query)
