"""Apify scraper for deep ad intelligence collection."""

import sys
from pathlib import Path

# Add project root to path for standalone execution
sys.path.insert(0, str(Path(__file__).parent.parent))

from apify_client import ApifyClient

import config
from utils.logger import get_logger

logger = get_logger(__name__)


def run_apify_scraper(max_items: int = 10000) -> list[dict]:
    """
    Run Apify Facebook ads scraper and return dataset items.
    
    Uses the apify/facebook-ads-scraper actor to collect ads from
    the Meta Ad Library with residential proxy support.
    
    Args:
        max_items: Maximum number of ads to scrape (default 10000)
        
    Returns:
        List of ad dictionaries
    """
    if not config.APIFY_API_TOKEN:
        logger.warning("Apify token not configured, skipping deep scrape")
        return []
    
    try:
        client = ApifyClient(config.APIFY_API_TOKEN)
        
        logger.info(f"Starting Apify scraper for {max_items} items")
        
        # Run the actor
        run_input = {
            "startUrls": [
                "https://www.facebook.com/ads/library/?active_status=active&ad_type=all&country=BR"
            ],
            "maxItems": max_items,
            "proxyConfiguration": {
                "useApifyProxy": True,
                "apifyProxyGroups": ["RESIDENTIAL"]
            }
        }
        
        run = client.actor("apify/facebook-ads-scraper").call(run_input)
        
        # Fetch results from the dataset
        dataset_items = client.dataset(run["defaultDatasetId"]).list_items().items
        
        logger.info(f"Apify scraper returned {len(dataset_items)} items")
        return dataset_items
        
    except Exception as e:
        logger.error(f"Apify scraper failed: {e}")
        return []


if __name__ == "__main__":
    items = run_apify_scraper(max_items=100)
    print(f"Scraped {len(items)} items")
