"""Unit tests for scoring module."""

import pytest

from intelligence.scorer import (
    calculate_score,
    get_tier,
    _score_longevity,
    _score_creative_pattern,
    _score_traffic_trend,
    _score_monetization,
    _score_niche_margin,
    _score_domain_freshness,
)


class TestLongevityScoring:
    """Tests for ad longevity scoring."""
    
    def test_max_longevity(self):
        """Test maximum longevity score."""
        assert _score_longevity(60) == 25
        assert _score_longevity(100) == 25
    
    def test_medium_longevity(self):
        """Test medium longevity scores."""
        assert _score_longevity(45) == 20
        assert _score_longevity(30) == 15
        assert _score_longevity(25) == 10
    
    def test_min_longevity(self):
        """Test minimum longevity."""
        assert _score_longevity(10) == 0
        assert _score_longevity(19) == 0


class TestCreativePatternScoring:
    """Tests for creative pattern scoring."""
    
    def test_ideal_pattern(self):
        """Test ideal creative pattern (1-5 creatives)."""
        assert _score_creative_pattern(1) == 20
        assert _score_creative_pattern(5) == 20
    
    def test_testing_pattern(self):
        """Test testing pattern (6-15 creatives)."""
        assert _score_creative_pattern(6) == 12
        assert _score_creative_pattern(15) == 12
    
    def test_heavy_testing(self):
        """Test heavy testing (16-30 creatives)."""
        assert _score_creative_pattern(16) == 5
        assert _score_creative_pattern(30) == 5
    
    def test_large_company(self):
        """Test large company pattern (31+ creatives)."""
        assert _score_creative_pattern(31) == 0


class TestTrafficTrendScoring:
    """Tests for traffic trend scoring."""
    
    def test_uptrend(self):
        """Test uptrending traffic."""
        assert _score_traffic_trend("subindo") == 20
    
    def test_stable(self):
        """Test stable traffic."""
        assert _score_traffic_trend("estavel") == 10
    
    def test_downtrend(self):
        """Test downtrending traffic."""
        assert _score_traffic_trend("caindo") == 0
    
    def test_no_data(self):
        """Test no data available."""
        assert _score_traffic_trend("sem_dados") == 5


class TestMonetizationScoring:
    """Tests for monetization opportunity scoring."""
    
    def test_affiliate_with_confirmed_program(self):
        """Test affiliate with confirmed program."""
        score = _score_monetization("afiliado", True, False)
        assert score == 20
    
    def test_replicable(self):
        """Test replicable opportunity."""
        score = _score_monetization("replicar", False, True)
        assert score == 18
    
    def test_service_offering(self):
        """Test service offering."""
        score = _score_monetization("oferecer_servico", False, False)
        assert score == 15
    
    def test_monitor_only(self):
        """Test monitoring only."""
        score = _score_monetization("monitorar", False, False)
        assert score == 5


class TestNicheMarginScoring:
    """Tests for niche margin scoring."""
    
    def test_digital_high_ticket(self):
        """Test digital product with high ticket."""
        assert _score_niche_margin("digital", "premium") == 10
        assert _score_niche_margin("digital", "alto") == 10
    
    def test_digital_low_ticket(self):
        """Test digital product with low ticket."""
        assert _score_niche_margin("digital", "baixo") == 7
    
    def test_service(self):
        """Test service model."""
        assert _score_niche_margin("servico", "medio") == 8
    
    def test_physical(self):
        """Test physical products."""
        assert _score_niche_margin("fisico", "alto") == 4


class TestDomainFreshnessScoring:
    """Tests for domain freshness scoring."""
    
    def test_new_domain(self):
        """Test new domain (< 180 days)."""
        assert _score_domain_freshness(30) == 5
    
    def test_medium_domain(self):
        """Test medium domain age (180-365 days)."""
        assert _score_domain_freshness(200) == 3
    
    def test_old_domain(self):
        """Test old domain (365+ days)."""
        assert _score_domain_freshness(400) == 1
    
    def test_no_data(self):
        """Test no domain age data."""
        assert _score_domain_freshness(None) == 2


class TestTierAssignment:
    """Tests for tier assignment."""
    
    def test_tier_s(self):
        """Test Tier S assignment."""
        assert get_tier(100) == "S"
        assert get_tier(80) == "S"
        assert get_tier(85) == "S"
    
    def test_tier_a(self):
        """Test Tier A assignment."""
        assert get_tier(79) == "A"
        assert get_tier(65) == "A"
        assert get_tier(72) == "A"
    
    def test_tier_b(self):
        """Test Tier B assignment."""
        assert get_tier(64) == "B"
        assert get_tier(50) == "B"
        assert get_tier(57) == "B"
    
    def test_tier_c(self):
        """Test Tier C assignment."""
        assert get_tier(49) == "C"
        assert get_tier(35) == "C"
        assert get_tier(42) == "C"
    
    def test_tier_d(self):
        """Test Tier D assignment."""
        assert get_tier(34) == "D"
        assert get_tier(0) == "D"
        assert get_tier(20) == "D"


class TestCompleteScoring:
    """Tests for full scoring calculation."""
    
    def test_high_opportunity(self):
        """Test scoring of a high-opportunity advertiser."""
        advertiser = {
            "domain": "example.com",
            "days_running": 60,
            "active_creatives": 3,
        }
        
        enrichment = {
            "traffic_trend": "subindo",
            "domain_age_days": 90,
            "has_affiliate_program": True,
        }
        
        classification = {
            "melhor_monetizacao": "afiliado",
            "replicavel_7_dias": True,
            "tipo_produto": "digital",
            "ticket_estimado": "alto",
        }
        
        result = calculate_score(advertiser, enrichment, classification)
        
        assert result["score_total"] > 70
        assert result["score_tier"] in ["S", "A"]
    
    def test_low_opportunity(self):
        """Test scoring of a low-opportunity advertiser."""
        advertiser = {
            "domain": "unknown.com",
            "days_running": 5,
            "active_creatives": 1,
        }
        
        enrichment = {
            "traffic_trend": "caindo",
            "domain_age_days": 2,
            "has_affiliate_program": False,
        }
        
        classification = {
            "melhor_monetizacao": "monitorar",
            "replicavel_7_dias": False,
            "tipo_produto": "fisico",
            "ticket_estimado": "baixo",
        }
        
        result = calculate_score(advertiser, enrichment, classification)
        
        assert result["score_total"] < 50
        assert result["score_tier"] in ["C", "D"]
