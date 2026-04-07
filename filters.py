"""Ad filtering and validation logic."""

from datetime import datetime, timedelta

import config
from utils.logger import get_logger
from utils.helpers import parse_datetime, extract_domain_from_url, extract_urls, timezone

logger = get_logger(__name__)


def filter_ads(ads: list[dict]) -> list[dict]:
    """
    Apply all exclusion filters to ad list.
    
    Filters by:
    - Minimum days running (20 days)
    - Excluded categories
    - Excluded domains
    
    Args:
        ads: List of raw ad dictionaries
        
    Returns:
        Filtered list of ads
    """
    logger.info(f"Starting filter process with {len(ads)} ads")
    
    filtered = ads
    
    # Filter by days running
    filtered = _filter_by_days_running(filtered)
    
    # Filter by category
    filtered = _filter_by_category(filtered)
    
    # Filter by excluded domains
    filtered = _filter_by_excluded_domains(filtered)
    
    logger.info(f"Filter complete: {len(filtered)} ads remain")
    return filtered


def _filter_by_days_running(ads: list[dict]) -> list[dict]:
    """Filter ads by minimum days running."""
    filtered = []
    
    for ad in ads:
        start_time_str = ad.get("ad_delivery_start_time")
        if not start_time_str:
            continue
        
        start_time = parse_datetime(start_time_str)
        if not start_time:
            continue
        
        days_running = (datetime.now(timezone.utc) - start_time).days
        
        if days_running >= config.MIN_DAYS_RUNNING:
            filtered.append(ad)
    
    excluded = len(ads) - len(filtered)
    logger.debug(f"Days running filter: excluded {excluded} ads")
    return filtered


def _filter_by_category(ads: list[dict]) -> list[dict]:
    """Filter ads by excluded categories."""
    filtered = []
    
    for ad in ads:
        # Get ad category
        category = ad.get("ad_category_restrictions", {}).get("restriction_type")
        
        if category and category in config.EXCLUDED_AD_CATEGORIES:
            continue
        
        filtered.append(ad)
    
    excluded = len(ads) - len(filtered)
    logger.debug(f"Category filter: excluded {excluded} ads")
    return filtered


def _filter_by_excluded_domains(ads: list[dict]) -> list[dict]:
    """Filter ads from known large domains."""
    filtered = []
    
    for ad in ads:
        # Extract domain from captions and bodies
        domain = None
        
        # Check captions for URLs
        captions = ad.get("ad_creative_link_captions", [])
        if captions:
            for caption in captions:
                urls = extract_urls(caption)
                for url in urls:
                    domain = extract_domain_from_url(url)
                    if domain:
                        break
                if domain:
                    break
        
        # Check bodies for URLs if no domain found
        if not domain:
            bodies = ad.get("ad_creative_bodies", [])
            for body in bodies:
                urls = extract_urls(body)
                for url in urls:
                    domain = extract_domain_from_url(url)
                    if domain:
                        break
                if domain:
                    break
        
        # Normalize and check against excluded domains
        if domain:
            domain = domain.replace("www.", "").lower()
            if domain in config.EXCLUDED_DOMAINS:
                continue
        
        filtered.append(ad)
    
    excluded = len(ads) - len(filtered)
    logger.debug(f"Excluded domains filter: excluded {excluded} ads")
    return filtered


if __name__ == "__main__":
    logger.info("Filters module loaded")
