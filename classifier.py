"""Classifier for advertisers using Anthropic API."""

import anthropic
import time
from concurrent.futures import ThreadPoolExecutor

import config
from utils.logger import get_logger
from utils.helpers import safe_json_parse, chunks
from intelligence.prompts import CLASSIFICATION_PROMPT

logger = get_logger(__name__)

# Module-level client for reuse
_client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)


def classify_advertiser(advertiser_data: dict) -> dict:
    """
    Classify a single advertiser using OpenAI API.
    
    Args:
        advertiser_data: Dictionary with advertiser info and enrichment data
        
    Returns:
        Classification result with original data merged
    """
    # Format the prompt with advertiser data
    ad_copies = "\n".join(advertiser_data.get("ad_bodies", [])[:3])
    
    prompt = CLASSIFICATION_PROMPT.format(
        domain=advertiser_data.get("domain", "unknown"),
        page_name=advertiser_data.get("page_name", ""),
        domain_age_days=advertiser_data.get("domain_age_days", "desconhecido"),
        days_running=advertiser_data.get("days_running", 0),
        active_creatives=advertiser_data.get("active_creatives", 0),
        traffic_trend=advertiser_data.get("traffic_trend", "sem_dados"),
        page_title=advertiser_data.get("title", ""),
        meta_description=advertiser_data.get("meta_description", ""),
        h1=advertiser_data.get("h1", ""),
        has_price=advertiser_data.get("has_price", False),
        platform=advertiser_data.get("platform", "unknown"),
        has_affiliate=advertiser_data.get("has_affiliate_program", False),
        page_text=advertiser_data.get("raw_text", "")[:2000],
        ad_copies=ad_copies[:2000]
    )
    
    try:
        message = _client.messages.create(
            model=config.ANTHROPIC_MODEL,
            max_tokens=1000,
            messages=[{"role": "user", "content": prompt}]
        )
        
        raw = message.content[0].text
        
        # Parse JSON response
        classification = safe_json_parse(raw)
        
        if not classification:
            logger.warning(f"Failed to parse classification for {advertiser_data.get('domain')}")
            return {
                "error": "parse_failed",
                "raw": raw,
                **advertiser_data
            }
        
        # Check confidence threshold
        confidence = classification.get("confianca_analise", 0)
        if confidence < config.CONFIDENCE_MINIMUM:
            logger.debug(f"Low confidence ({confidence}) for {advertiser_data.get('domain')}")
        
        # Merge with original data
        return {
            **advertiser_data,
            **classification
        }
    
    except Exception as e:
        logger.error(f"Error classifying {advertiser_data.get('domain')}: {e}")
        return {
            "error": str(e),
            **advertiser_data
        }


def classify_batch(advertisers: list[dict], max_workers: int = 5) -> list[dict]:
    """
    Classify a batch of advertisers concurrently.
    
    Args:
        advertisers: List of advertiser dictionaries
        max_workers: Maximum concurrent workers
        
    Returns:
        List of classified advertiser dictionaries
    """
    logger.info(f"Classifying batch of {len(advertisers)} advertisers with {max_workers} workers")
    
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        results = list(executor.map(classify_advertiser, advertisers))
    
    return results


if __name__ == "__main__":
    logger.info("Classifier module loaded")
