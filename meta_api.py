"""Meta API collector for fetching ads from Meta Ad Library."""

import time
from datetime import datetime, timedelta

import requests

import config
from utils.logger import get_logger
from utils.helpers import parse_datetime, days_since

logger = get_logger(__name__)


def fetch_all_ads(params: dict) -> list[dict]:
    """
    Fetch all ads from Meta Ad Library with pagination.
    
    Calls the Meta Graph API with cursor-based pagination, handling
    rate limits with exponential backoff.
    
    Args:
        params: Query parameters for the API call
        
    Returns:
        List of ad dictionaries
    """
    all_ads = []
    cursor = None
    page_count = 0
    
    required_fields = [
        "id",
        "ad_creation_time",
        "ad_delivery_start_time",
        "ad_delivery_stop_time",
        "ad_creative_bodies",
        "ad_creative_link_captions",
        "ad_creative_link_descriptions",
        "ad_creative_link_titles",
        "page_id",
        "page_name",
        "bylines",
        "publisher_platforms",
        "spend",
        "impressions",
        "currency"
    ]
    
    params = {**params, "fields": ",".join(required_fields), "limit": 100}
    
    while len(all_ads) < config.MAX_ADS_PER_RUN:
        if cursor:
            params["after"] = cursor
        
        page_retries = 0
        max_page_retries = 3
        
        while page_retries < max_page_retries:
            try:
                response = requests.get(
                    config.BASE_URL,
                    params={**params, "access_token": config.FACEBOOK_ACCESS_TOKEN},
                    headers={"User-Agent": config.USER_AGENT},
                    timeout=config.REQUEST_TIMEOUT
                )
                
                if response.status_code == 429:  # Rate limit
                    wait_time = int(response.headers.get("Retry-After", 60))
                    logger.warning(f"Rate limited, waiting {wait_time}s")
                    time.sleep(wait_time)
                    continue
                
                response.raise_for_status()
                data = response.json()
                
                ads = data.get("data", [])
                if not ads:
                    logger.info(f"No more ads available after {page_count} pages")
                    break
                
                all_ads.extend(ads)
                page_count += 1
                logger.debug(f"Fetched page {page_count} with {len(ads)} ads")
                
                # Check for next page
                paging = data.get("paging", {})
                cursor = paging.get("cursors", {}).get("after")
                
                if not cursor:
                    logger.info(f"No more pages, total ads: {len(all_ads)}")
                    break
                
                time.sleep(0.5)  # Rate limiting
                break  # Success, exit retry loop
                
            except requests.exceptions.Timeout as e:
                page_retries += 1
                if page_retries < max_page_retries:
                    wait_time = 2 ** page_retries
                    logger.warning(f"Timeout on page {page_count}, retrying in {wait_time}s (attempt {page_retries}/{max_page_retries})")
                    time.sleep(wait_time)
                else:
                    logger.error(f"Failed to fetch page {page_count} after {max_page_retries} retries: {e}")
                    break
                    
            except requests.exceptions.ConnectionError as e:
                page_retries += 1
                if page_retries < max_page_retries:
                    wait_time = 2 ** page_retries
                    logger.warning(f"Connection error on page {page_count}, retrying in {wait_time}s (attempt {page_retries}/{max_page_retries})")
                    time.sleep(wait_time)
                else:
                    logger.error(f"Failed to fetch page {page_count} after {max_page_retries} retries: {e}")
                    break
                    
            except requests.exceptions.HTTPError as e:
                if response.status_code >= 500:  # Server error, retry
                    page_retries += 1
                    if page_retries < max_page_retries:
                        wait_time = 2 ** page_retries
                        logger.warning(f"Server error {response.status_code} on page {page_count}, retrying in {wait_time}s (attempt {page_retries}/{max_page_retries})")
                        time.sleep(wait_time)
                    else:
                        logger.error(f"Failed to fetch page {page_count} after {max_page_retries} retries: {e}")
                        break
                else:  # Client error, don't retry
                    logger.error(f"Client error {response.status_code} on page {page_count}: {e}")
                    break
                    
            except Exception as e:
                logger.error(f"Unexpected error fetching page {page_count}: {e}")
                break
        
        if page_retries >= max_page_retries:
            logger.error(f"Giving up on page {page_count} after {max_page_retries} retries")
            break
        
        if not cursor:
            break
    
    logger.info(f"Total ads fetched: {len(all_ads)}")
    return all_ads[:config.MAX_ADS_PER_RUN]


def fetch_new_ads(days_back: int = 1) -> list[dict]:
    """
    Fetch recently active ads from Meta Ad Library.
    
    Args:
        days_back: How many days back to look (default 1 for last 24h)
        
    Returns:
        List of ad dictionaries
    """
    ninety_days_ago = (datetime.now() - timedelta(days=90)).strftime("%Y-%m-%d")
    
    params = {
        "ad_active_status": "ACTIVE",
        "ad_reached_countries": ",".join(config.TARGET_COUNTRIES),
        "search_type": "LINEAR_SEARCH",
        "ad_type": "ALL",
        "media_type": "ALL",
        "ad_delivery_date_min": ninety_days_ago
    }
    
    logger.info(f"Fetching active ads from last 90 days")
    ads = fetch_all_ads(params)
    
    return ads


def verify_active_ads(ad_ids: list[str]) -> list[str]:
    """
    Verify which ads from the database are still active.
    
    Args:
        ad_ids: List of ad IDs to check
        
    Returns:
        List of still-active ad IDs
    """
    if not ad_ids:
        return []
    
    active_ids = []
    params = {
        "fields": "id",
        "access_token": config.FACEBOOK_ACCESS_TOKEN
    }
    
    for ad_id in ad_ids:
        try:
            response = requests.get(
                f"{config.BASE_URL}/{ad_id}",
                params=params,
                timeout=config.REQUEST_TIMEOUT
            )
            
            if response.status_code == 200:
                active_ids.append(ad_id)
            elif response.status_code == 429:
                wait_time = int(response.headers.get("Retry-After", 60))
                time.sleep(wait_time)
            
        except Exception as e:
            logger.debug(f"Error checking ad {ad_id}: {e}")
    
    logger.info(f"Verified {len(active_ids)} active ads out of {len(ad_ids)}")
    return active_ids


if __name__ == "__main__":
    ads = fetch_new_ads(days_back=1)
    print(f"Fetched {len(ads)} ads")
