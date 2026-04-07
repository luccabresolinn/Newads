"""
Helper utilities for the anuncios project.

Provides common utility functions for requests, chunking,
parsing, and string manipulation.
"""

import re
import json
import time
from typing import Generator, Any
from datetime import datetime, date, timezone
from functools import wraps

import requests

import config
from utils.logger import get_logger

logger = get_logger(__name__)


def chunks(lst: list, n: int) -> Generator:
    """
    Yield successive n-sized chunks from a list.
    
    Args:
        lst: Input list
        n: Chunk size
        
    Yields:
        Lists of up to n items
    """
    for i in range(0, len(lst), n):
        yield lst[i:i + n]


def safe_request(
    url: str,
    method: str = "GET",
    max_retries: int = 3,
    **kwargs
) -> requests.Response | None:
    """
    Make an HTTP request with retry logic and error handling.
    
    Args:
        url: Request URL
        method: HTTP method (GET, POST, etc.)
        max_retries: Maximum retry attempts
        **kwargs: Additional arguments for requests
        
    Returns:
        Response object or None on failure
    """
    if "timeout" not in kwargs:
        kwargs["timeout"] = config.REQUEST_TIMEOUT
    
    if "headers" not in kwargs:
        kwargs["headers"] = {"User-Agent": config.USER_AGENT}
    
    for attempt in range(max_retries):
        try:
            if method.upper() == "GET":
                response = requests.get(url, **kwargs)
            elif method.upper() == "POST":
                response = requests.post(url, **kwargs)
            else:
                response = requests.request(method, url, **kwargs)
            
            response.raise_for_status()
            return response
            
        except requests.exceptions.Timeout:
            logger.warning(f"Timeout on {method} {url} (attempt {attempt + 1}/{max_retries})")
            
        except requests.exceptions.ConnectionError:
            logger.warning(f"Connection error on {method} {url} (attempt {attempt + 1}/{max_retries})")
            
        except requests.exceptions.HTTPError as e:
            if response.status_code == 429:  # Rate limit
                wait_time = 2 ** attempt  # Exponential backoff
                logger.warning(f"Rate limited on {url}, waiting {wait_time}s")
                time.sleep(wait_time)
            elif response.status_code >= 500:
                logger.warning(f"Server error {response.status_code} on {method} {url}")
            else:
                logger.error(f"HTTP error {response.status_code}: {e}")
                return None
                
        except Exception as e:
            logger.error(f"Unexpected error on {method} {url}: {e}")
            return None
        
        if attempt < max_retries - 1:
            time.sleep(2 ** attempt)  # Exponential backoff
    
    logger.error(f"Failed to fetch {url} after {max_retries} retries")
    return None


def parse_date(date_str: str) -> date | None:
    """
    Parse an ISO date string safely.
    
    Args:
        date_str: Date string in ISO format (YYYY-MM-DD)
        
    Returns:
        date object or None on failure
    """
    try:
        return datetime.fromisoformat(date_str).date()
    except (ValueError, TypeError):
        logger.debug(f"Could not parse date: {date_str}")
        return None


def parse_datetime(dt_str: str) -> datetime | None:
    """
    Parse an ISO datetime string safely.
    
    Args:
        dt_str: Datetime string in ISO format
        
    Returns:
        timezone-aware datetime object or None on failure
    """
    try:
        if len(dt_str) == 10:  # Just a date
            dt = datetime.fromisoformat(dt_str)
            return dt.replace(tzinfo=timezone.utc)
        dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except (ValueError, TypeError):
        logger.debug(f"Could not parse datetime: {dt_str}")
        return None


def clean_json_string(raw: str) -> str:
    """
    Clean JSON string by removing markdown code fences.
    
    Args:
        raw: Raw string potentially wrapped in markdown
        
    Returns:
        Cleaned string
    """
    # Remove markdown code fences
    cleaned = re.sub(r"^```(?:json)?\s*\n?", "", raw, flags=re.MULTILINE)
    cleaned = re.sub(r"\n?```\s*$", "", cleaned, flags=re.MULTILINE)
    return cleaned.strip()


def safe_json_parse(json_str: str) -> dict | None:
    """
    Safely parse a JSON string with fallback to regex extraction.
    
    Args:
        json_str: JSON string, possibly with markdown wrapping
        
    Returns:
        Parsed dict or None on failure
    """
    cleaned = ""
    try:
        cleaned = clean_json_string(json_str)
        return json.loads(cleaned)
    except json.JSONDecodeError:
        # Try to extract JSON object using regex
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except json.JSONDecodeError:
                pass
    
    logger.debug("Could not parse JSON string")
    return None


def extract_urls(text: str) -> list[str]:
    """
    Extract URLs from text.
    
    Args:
        text: Input text
        
    Returns:
        List of URLs found
    """
    url_pattern = r"https?://[^\s\"\']+"
    return re.findall(url_pattern, text)


def extract_domain_from_url(url: str) -> str | None:
    """
    Extract domain from a full URL.
    
    Args:
        url: Full URL
        
    Returns:
        Domain string or None
    """
    try:
        # Remove protocol
        domain = url.replace("https://", "").replace("http://", "")
        # Remove path
        domain = domain.split("/")[0]
        # Remove www
        domain = domain.replace("www.", "")
        return domain if domain else None
    except Exception:
        return None


def days_since(date_obj: date | datetime) -> int:
    """
    Calculate days since a given date.
    
    Args:
        date_obj: Date or datetime object
        
    Returns:
        Number of days since (0 if today)
    """
    if isinstance(date_obj, datetime):
        date_obj = date_obj.date()
    
    return (date.today() - date_obj).days


def retry(max_attempts: int = 3, delay: float = 1.0):
    """
    Decorator for retrying functions with exponential backoff.
    
    Args:
        max_attempts: Maximum number of attempts
        delay: Initial delay in seconds
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(max_attempts):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    if attempt == max_attempts - 1:
                        raise
                    wait_time = delay * (2 ** attempt)
                    logger.debug(f"Attempt {attempt + 1} failed, retrying in {wait_time}s")
                    time.sleep(wait_time)
        return wrapper
    return decorator


if __name__ == "__main__":
    logger.info("Helper utilities loaded")
