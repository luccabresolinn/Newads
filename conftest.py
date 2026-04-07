"""Pytest configuration and fixtures."""

import json
from datetime import datetime, timedelta
from pathlib import Path

import pytest


@pytest.fixture
def sample_ads():
    """Load sample ads with dynamically adjusted dates."""
    fixture_path = Path(__file__).parent / "fixtures" / "sample_ads.json"
    
    with open(fixture_path, 'r', encoding='utf-8') as f:
        ads = json.load(f)
    
    # Adjust dates to be 30-75 days ago to prevent test failures over time
    base_date = datetime.now()
    
    for i, ad in enumerate(ads):
        # Create dates spanning 30-75 days ago
        days_ago = 30 + (i * 15) % 45  # 30, 45, 60, 75, 30, 45...
        ad_date = base_date - timedelta(days=days_ago)
        
        ad["ad_delivery_start_time"] = ad_date.isoformat()
        ad["ad_creation_time"] = ad_date.isoformat()
    
    return ads