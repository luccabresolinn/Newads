"""Unit tests for processor modules."""

import pytest
from datetime import datetime, timedelta

from processors.filters import filter_ads
from processors.aggregator import extract_domain, aggregate_by_domain
from processors.enrichment import _detect_platform


class TestFilters:
    """Tests for ad filtering."""
    
    def test_filter_ads_minimum_days(self):
        """Test filtering by minimum days running."""
        now = datetime.now()
        recent = (now - timedelta(days=10)).isoformat()
        old = (now - timedelta(days=50)).isoformat()
        
        ads = [
            {"ad_delivery_start_time": recent},
            {"ad_delivery_start_time": old}
        ]
        
        filtered = filter_ads(ads)
        
        # Should keep the old ad (50 days > 20 minimum)
        assert len(filtered) > 0
    
    def test_filter_ads_excluded_domains(self):
        """Test filtering excluded large domains."""
        # Create ads with old enough delivery times to pass days filter
        now = datetime.now()
        old_time = (now - timedelta(days=50)).isoformat()
        
        ads = [
            {"ad_creative_link_captions": ["amazon.com"], "ad_delivery_start_time": old_time},
            {"ad_creative_link_captions": ["mystore.com"], "ad_delivery_start_time": old_time},
        ]
        
        filtered = filter_ads(ads)
        
        # amazon.com should be filtered out, mystore.com should remain
        assert len(filtered) == 1
        assert filtered[0]["ad_creative_link_captions"][0] == "mystore.com"


class TestAggregator:
    """Tests for ad aggregation."""
    
    def test_extract_domain_from_caption(self):
        """Test domain extraction from caption."""
        ad = {"ad_creative_link_captions": ["example.com"]}
        domain = extract_domain(ad)
        assert domain == "example.com"
    
    def test_extract_domain_from_url(self):
        """Test domain extraction from URL in body."""
        ad = {
            "ad_creative_link_captions": [],
            "ad_creative_bodies": ["Check out https://example.com/page"]
        }
        domain = extract_domain(ad)
        assert domain is not None
    
    def test_extract_domain_fallback_to_page_name(self):
        """Test fallback to page name when it contains a dot."""
        # Should work when page_name contains a dot
        ad_with_dot = {
            "ad_creative_link_captions": [],
            "ad_creative_bodies": [],
            "page_name": "my.store.com"
        }
        domain = extract_domain(ad_with_dot)
        assert domain == "my.store.com"
        
        # Should return None when page_name doesn't contain a dot
        ad_without_dot = {
            "ad_creative_link_captions": [],
            "ad_creative_bodies": [],
            "page_name": "My Store"
        }
        domain = extract_domain(ad_without_dot)
        assert domain is None
    
    def test_aggregate_by_domain(self):
        """Test aggregating ads by domain."""
        start_time = (datetime.now() - timedelta(days=30)).isoformat()
        
        ads = [
            {
                "ad_creative_link_captions": ["example.com"],
                "page_name": "Store A",
                "page_id": "123",
                "ad_delivery_start_time": start_time,
                "ad_creative_bodies": ["body1"]
            },
            {
                "ad_creative_link_captions": ["example.com"],
                "page_name": "Store A",
                "page_id": "123",
                "ad_delivery_start_time": start_time,
                "ad_creative_bodies": ["body2"]
            }
        ]
        
        result = aggregate_by_domain(ads)
        
        assert "example.com" in result
        assert result["example.com"]["active_creatives"] == 2


class TestEnrichment:
    """Tests for enrichment functions."""
    
    def test_detect_platform_shopify(self):
        """Test Shopify detection."""
        html = "<script src='cdn.shopify.com/...'></script>"
        platform = _detect_platform(html, "store.com")
        assert platform == "shopify"
    
    def test_detect_platform_hotmart(self):
        """Test Hotmart detection."""
        html = ""
        platform = _detect_platform(html, "store.hotmart.com")
        assert platform == "hotmart"
    
    def test_detect_platform_unknown(self):
        """Test unknown platform."""
        html = "<html><body>Test</body></html>"
        platform = _detect_platform(html, "unknown.com")
        assert platform == "unknown"
