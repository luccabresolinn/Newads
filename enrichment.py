"""Data enrichment for advertisers."""

import re
import time
from typing import Optional
from functools import lru_cache
from datetime import datetime, date

import requests
from bs4 import BeautifulSoup
import whois

import config
from utils.logger import get_logger
from utils.helpers import safe_request, extract_urls

logger = get_logger(__name__)


@lru_cache(maxsize=200)
def get_traffic_trend(domain: str) -> str:
    """
    Get traffic trend from SimilarWeb API.
    
    Compares last 3 months of traffic to determine if uptrending.
    Results are cached to avoid duplicate API calls.
    
    Args:
        domain: Domain to check
        
    Returns:
        One of: "subindo", "caindo", "estavel", "sem_dados"
    """
    if not config.SIMILARWEB_API_KEY:
        logger.debug(f"SimilarWeb key not configured, skipping trend for {domain}")
        return "sem_dados"
    
    try:
        url = f"{config.SIMILARWEB_API_URL}/{domain}/total-traffic-and-engagement/visits"
        params = {
            "api_key": config.SIMILARWEB_API_KEY,
            "granularity": "monthly",
            "main_domain_only": True
        }
        
        response = requests.get(url, params=params, timeout=10)
        
        if response.status_code != 200:
            logger.debug(f"SimilarWeb API returned {response.status_code}")
            return "sem_dados"
        
        data = response.json()
        visits = data.get("visits", {})
        
        if not visits:
            return "sem_dados"
        
        # Get last 3 months of data
        months = sorted(visits.items())[-3:]
        
        if len(months) < 2:
            return "sem_dados"
        
        last_month = float(months[-1][1])
        prev_month = float(months[-2][1])
        
        if prev_month == 0:
            return "sem_dados"
        
        ratio = last_month / prev_month
        
        if ratio > config.TRAFFIC_INCREASE_THRESHOLD:
            return "subindo"
        elif ratio < config.TRAFFIC_DECREASE_THRESHOLD:
            return "caindo"
        else:
            return "estavel"
    
    except Exception as e:
        logger.debug(f"Error fetching traffic trend for {domain}: {e}")
        return "sem_dados"


@lru_cache(maxsize=200)
def get_domain_age_days(domain: str) -> int | None:
    """
    Get domain age in days using whois lookup.
    
    Args:
        domain: Domain to check
        
    Returns:
        Days since domain creation or None on failure
    """
    try:
        w = whois.whois(domain)
        
        if hasattr(w, 'creation_date'):
            creation_date = w.creation_date
            
            # Handle list response
            if isinstance(creation_date, list):
                creation_date = creation_date[0]
            
            # Handle datetime
            if isinstance(creation_date, datetime):
                creation_date = creation_date.date()
            
            if isinstance(creation_date, date):
                return (date.today() - creation_date).days
        
        return None
    
    except Exception as e:
        logger.debug(f"Error getting domain age for {domain}: {e}")
        return None


@lru_cache(maxsize=500)
def check_affiliate_program(domain: str) -> dict:
    """
    Check if domain has an affiliate program.
    
    Looks for common affiliate paths and checks if domain
    is on known affiliate platforms.
    
    Args:
        domain: Domain to check
        
    Returns:
        Dictionary with has_program, platform, and url
    """
    # Normalize domain
    domain_clean = domain.replace("www.", "").lower()
    
    # Check if domain is an affiliate platform
    for platform in config.AFFILIATE_PLATFORMS:
        if platform in domain_clean:
            return {
                "has_program": True,
                "platform": platform,
                "url": f"https://{domain_clean}"
            }
    
    # Try limited number of common affiliate paths to balance coverage and speed
    for path in config.AFFILIATE_PATH_PATTERNS[:config.MAX_AFFILIATE_PATHS_TO_CHECK]:
        url = f"https://{domain_clean}{path}"
        
        try:
            response = requests.get(url, timeout=3, allow_redirects=True)
            
            if response.status_code == 200:
                # Check if page contains affiliate-related keywords
                content = response.text.lower()
                if any(word in content for word in ['afiliado', 'affiliate', 'comissão', 'commission']):
                    return {
                        "has_program": True,
                        "platform": None,
                        "url": url
                    }
        except Exception:
            pass
        
        # Small delay between requests
        time.sleep(0.1)
    
    return {
        "has_program": False,
        "platform": None,
        "url": None
    }


def scrape_landing_page(domain: str) -> dict:
    """
    Scrape landing page content and metadata.
    
    Extracts title, description, H1, platform detection,
    and raw text for further analysis.
    
    Args:
        domain: Domain to scrape
        
    Returns:
        Dictionary with extracted page data
    """
    url = f"https://{domain}"
    
    try:
        response = safe_request(url)
        
        if not response:
            return {"error": "request_failed"}
        
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Extract metadata
        title = ""
        title_tag = soup.find('title')
        if title_tag:
            title = title_tag.get_text().strip()
        
        meta_description = ""
        meta_tag = soup.find('meta', attrs={'name': 'description'})
        if meta_tag:
            meta_description = meta_tag.get('content', '').strip()
        
        # Extract H1
        h1 = ""
        h1_tag = soup.find('h1')
        if h1_tag:
            h1 = h1_tag.get_text().strip()
        
        # Check for price mentions
        has_price = bool(re.search(r'R\$\s*\d+', response.text))
        
        # Check for CTA buttons
        has_cta_button = bool(
            soup.find(
                'button',
                string=re.compile(
                    r'comprar|buy|conferir|clique|click|confira|saiba mais',
                    re.IGNORECASE
                )
            )
        )
        
        # Detect platform
        platform = _detect_platform(response.text, domain)
        
        # Extract text content
        raw_text = " ".join([p.get_text() for p in soup.find_all(['p', 'span'])])
        raw_text = raw_text[:3000]
        
        return {
            "title": title,
            "meta_description": meta_description,
            "h1": h1,
            "has_price": has_price,
            "has_cta_button": has_cta_button,
            "platform": platform,
            "raw_text": raw_text,
        }
    
    except Exception as e:
        logger.debug(f"Error scraping {domain}: {e}")
        return {"error": str(e)}


def _detect_platform(html: str, domain: str) -> str:
    """Detect platform/builder from HTML and domain."""
    domain_lower = domain.lower()
    html_lower = html.lower()
    
    if "shopify" in html_lower or "cdn.shopify" in html_lower:
        return "shopify"
    elif "hotmart" in domain_lower or "hotmart" in html_lower:
        return "hotmart"
    elif "wordpress" in html_lower:
        return "wordpress"
    elif "wix" in html_lower or "wix.com" in domain_lower:
        return "wix"
    else:
        return "unknown"


if __name__ == "__main__":
    logger.info("Enrichment module loaded")
