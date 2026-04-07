"""Ad aggregation by domain."""

import re
from datetime import datetime, timezone
from collections import defaultdict

from utils.logger import get_logger
from utils.helpers import parse_datetime, extract_domain_from_url, extract_urls

logger = get_logger(__name__)


def extract_domain(ad: dict) -> str | None:
    """
    Extract domain from ad creative.
    
    Tries multiple strategies:
    1. Domain from link captions
    2. URLs from creative bodies
    3. Page name as fallback
    
    Args:
        ad: Ad dictionary
        
    Returns:
        Clean domain string or None
    """
    def validate_domain(domain: str) -> str | None:
        """Validate and clean domain."""
        if not domain:
            return None
        
        domain = domain.replace("www.", "").lower().strip()
        
        # Skip Facebook and other invalid domains
        if domain in ["facebook.com", "instagram.com", ""]:
            return None
        
        # Basic domain validation - must contain dot and be reasonable length
        if "." not in domain or len(domain) < 4 or len(domain) > 253:
            return None
        
        # Must not start or end with dot
        if domain.startswith(".") or domain.endswith("."):
            return None
        
        return domain
    
    # Try captions first
    captions = ad.get("ad_creative_link_captions", [])
    if captions:
        domain = validate_domain(captions[0])
        if domain:
            return domain
    
    # Try to find URLs in bodies
    bodies = ad.get("ad_creative_bodies", [])
    if bodies:
        for body in bodies:
            urls = extract_urls(body)
            for url in urls:
                domain = extract_domain_from_url(url)
                domain = validate_domain(domain)
                if domain:
                    return domain
    
    # Try link titles
    titles = ad.get("ad_creative_link_titles", [])
    if titles:
        domain = validate_domain(titles[0])
        if domain:
            return domain
    
    # Fallback to page name as slug
    page_name = ad.get("page_name", "")
    if page_name:
        slug = page_name.lower().replace(" ", "-")
        # Only use if it looks like a domain (contains dot)
        if "." in slug and len(slug) > 3:
            return validate_domain(slug)
    
    return None


def aggregate_by_domain(ads: list[dict]) -> dict:
    """
    Aggregate ads by extracted domain.
    
    Groups ads by domain and calculates aggregate metrics.
    
    Args:
        ads: List of filtered ad dictionaries
        
    Returns:
        Dictionary keyed by domain with aggregate data
    """
    aggregates = defaultdict(lambda: {
        "ads": [],
        "page_names": set(),
        "page_ids": set(),
        "first_seen": None,
        "last_seen": None,
    })
    
    for ad in ads:
        domain = extract_domain(ad)
        if not domain:
            continue
        
        agg = aggregates[domain]
        agg["ads"].append(ad)
        
        # Collect page info
        page_name = ad.get("page_name")
        page_id = ad.get("page_id")
        
        if page_name:
            agg["page_names"].add(page_name)
        if page_id:
            agg["page_ids"].add(page_id)
        
        # Track time range
        start_time_str = ad.get("ad_delivery_start_time")
        if start_time_str:
            start_time = parse_datetime(start_time_str)
            if start_time:
                if not agg["first_seen"] or start_time < agg["first_seen"]:
                    agg["first_seen"] = start_time
                if not agg["last_seen"] or start_time > agg["last_seen"]:
                    agg["last_seen"] = start_time
    
    # Convert to final format
    result = {}
    for domain, agg in aggregates.items():
        # Calculate days running
        days_running = 0
        if agg["first_seen"]:
            days_running = (datetime.now() - agg["first_seen"]).days
        
        result[domain] = {
            "domain": domain,
            "page_name": list(agg["page_names"])[0] if agg["page_names"] else "Unknown",
            "page_id": list(agg["page_ids"])[0] if agg["page_ids"] else None,
            "ads": agg["ads"],
            "first_seen": agg["first_seen"],
            "last_seen": agg["last_seen"],
            "active_creatives": len(agg["ads"]),
            "days_running": days_running,
        }
    
    logger.info(f"Aggregated {len(ads)} ads into {len(result)} domains")
    return result


def get_top_advertisers(aggregates: dict, limit: int = 200) -> list[dict]:
    """
    Get top advertisers sorted by days running.
    
    Args:
        aggregates: Aggregated ads dictionary
        limit: Maximum advertisers to return
        
    Returns:
        Sorted list of top advertisers
    """
    sorted_aggs = sorted(
        aggregates.values(),
        key=lambda x: x["days_running"],
        reverse=True
    )
    
    logger.info(f"Selected top {min(len(sorted_aggs), limit)} out of {len(sorted_aggs)} advertisers")
    return sorted_aggs[:limit]


if __name__ == "__main__":
    logger.info("Aggregator module loaded")
