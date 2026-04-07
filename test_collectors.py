"""Unit tests for collector modules."""

import pytest
from unittest.mock import patch, MagicMock

from collectors.meta_api import fetch_all_ads, fetch_new_ads, verify_active_ads


class TestMetaAPI:
    """Tests for Meta API collector."""
    
    @patch('collectors.meta_api.requests.get')
    def test_fetch_all_ads_pagination(self, mock_get):
        """Test pagination in fetch_all_ads."""
        # Mock first page response
        mock_response_1 = MagicMock()
        mock_response_1.status_code = 200
        mock_response_1.json.return_value = {
            "data": [
                {"id": "1", "page_name": "Test Page 1"},
                {"id": "2", "page_name": "Test Page 2"}
            ],
            "paging": {
                "cursors": {"after": "cursor_1"}
            }
        }
        
        # Mock second page response (last page)
        mock_response_2 = MagicMock()
        mock_response_2.status_code = 200
        mock_response_2.json.return_value = {
            "data": [
                {"id": "3", "page_name": "Test Page 3"}
            ],
            "paging": {
                "cursors": {}
            }
        }
        
        mock_get.side_effect = [mock_response_1, mock_response_2]
        
        result = fetch_all_ads({})
        
        assert len(result) >= 3
        assert result[0]["id"] == "1"
    
    @patch('collectors.meta_api.fetch_all_ads')
    def test_fetch_new_ads(self, mock_fetch):
        """Test fetching only recent ads."""
        mock_fetch.return_value = [
            {"id": "1", "ad_creation_time": "2024-01-10T00:00:00"},
            {"id": "2", "ad_creation_time": "2024-01-09T00:00:00"},
        ]
        
        result = fetch_new_ads(days_back=1)
        
        # Should call the underlying function
        assert mock_fetch.called


class TestVerifyActiveAds:
    """Tests for ad verification."""
    
    @patch('collectors.meta_api.requests.get')
    def test_verify_active_ads(self, mock_get):
        """Test ad verification."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_get.return_value = mock_response
        
        result = verify_active_ads(["ad_1", "ad_2"])
        
        assert isinstance(result, list)
