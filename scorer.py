"""Scoring algorithm for opportunity classification."""

import sys
from pathlib import Path

# Add project root to path for standalone execution
sys.path.insert(0, str(Path(__file__).parent.parent))

import config
from utils.logger import get_logger

logger = get_logger(__name__)


def calculate_score(
    advertiser: dict,
    enrichment: dict,
    classification: dict
) -> dict:
    """
    Calculate opportunity score across 6 dimensions (100 points total).
    
    Dimensions:
    1. Ad Longevity (0-25 pts)
    2. Creative Pattern (0-20 pts)
    3. Traffic Trend (0-20 pts)
    4. Monetization Opportunity (0-20 pts)
    5. Niche Margin (0-10 pts)
    6. Domain Freshness (0-5 pts)
    
    Args:
        advertiser: Advertiser data
        enrichment: Enrichment data
        classification: Classification from OpenAI
        
    Returns:
        Score breakdown dictionary
    """
    breakdown = {}
    
    # 1. Ad Longevity (0-25)
    days_running = advertiser.get("days_running", 0)
    longevity_score = _score_longevity(days_running)
    breakdown["longevity"] = {
        "score": longevity_score,
        "max": 25,
        "days_running": days_running,
        "description": f"{days_running} dias"
    }
    
    # 2. Creative Pattern (0-20)
    active_creatives = advertiser.get("active_creatives", 0)
    creative_score = _score_creative_pattern(active_creatives)
    breakdown["creative_pattern"] = {
        "score": creative_score,
        "max": 20,
        "creative_count": active_creatives,
        "description": f"{active_creatives} criativas"
    }
    
    # 3. Traffic Trend (0-20)
    traffic_trend = enrichment.get("traffic_trend", "sem_dados")
    trend_score = _score_traffic_trend(traffic_trend)
    breakdown["traffic_trend"] = {
        "score": trend_score,
        "max": 20,
        "trend": traffic_trend,
        "description": f"Tráfego {traffic_trend}"
    }
    
    # 4. Monetization Opportunity (0-20)
    best_monetization = classification.get("melhor_monetizacao", "monitorar")
    has_affiliate = enrichment.get("has_affiliate_program", False)
    replicavel = classification.get("replicavel_7_dias", False)
    monetization_score = _score_monetization(
        best_monetization, has_affiliate, replicavel
    )
    breakdown["monetization"] = {
        "score": monetization_score,
        "max": 20,
        "action": best_monetization,
        "has_affiliate": has_affiliate,
        "description": f"{best_monetization.replace('_', ' ').title()}"
    }
    
    # 5. Niche Margin (0-10)
    tipo_produto = classification.get("tipo_produto", "hibrido")
    ticket = classification.get("ticket_estimado", "baixo")
    niche_score = _score_niche_margin(tipo_produto, ticket)
    breakdown["niche_margin"] = {
        "score": niche_score,
        "max": 10,
        "product_type": tipo_produto,
        "ticket": ticket,
        "description": f"{tipo_produto} - {ticket.upper()}"
    }
    
    # 6. Domain Freshness (0-5)
    domain_age_days = enrichment.get("domain_age_days")
    freshness_score = _score_domain_freshness(domain_age_days)
    breakdown["domain_freshness"] = {
        "score": freshness_score,
        "max": 5,
        "age_days": domain_age_days,
        "description": f"{domain_age_days or 'N/A'} dias"
    }
    
    # Calculate total
    total_score = sum(d["score"] for d in breakdown.values())
    
    # Get tier
    tier = get_tier(total_score)
    
    logger.debug(f"Scored {advertiser.get('domain')}: {total_score} ({tier})")
    
    return {
        "score_total": total_score,
        "score_tier": tier,
        "breakdown": breakdown
    }


def _score_longevity(days_running: int) -> int:
    """Score ads by how long they've been running."""
    if days_running >= 60:
        return 25
    elif days_running >= 45:
        return 20
    elif days_running >= 30:
        return 15
    elif days_running >= 20:
        return 10
    else:
        return 0


def _score_creative_pattern(creative_count: int) -> int:
    """Score based on number of active creatives."""
    if 1 <= creative_count <= 5:
        return 20  # Clear scaling
    elif 6 <= creative_count <= 15:
        return 12  # Testing with some scale
    elif 16 <= creative_count <= 30:
        return 5   # Heavy testing
    else:
        return 0   # Large company or chaos


def _score_traffic_trend(trend: str) -> int:
    """Score based on traffic trend."""
    if trend == "subindo":
        return 20
    elif trend == "estavel":
        return 10
    elif trend == "caindo":
        return 0
    else:  # sem_dados
        return 5


def _score_monetization(
    action: str,
    has_affiliate: bool,
    replicavel: bool
) -> int:
    """Score based on monetization opportunity."""
    if action == "afiliado" and has_affiliate:
        return 20
    elif action == "replicar" and replicavel:
        return 18
    elif action == "oferecer_servico":
        return 15
    else:
        return 5


def _score_niche_margin(tipo_produto: str, ticket: str) -> int:
    """Score based on niche margin potential."""
    if tipo_produto == "digital":
        if ticket in ["medio", "alto", "premium"]:
            return 10
        elif ticket == "baixo":
            return 7
    elif tipo_produto == "servico":
        return 8
    elif tipo_produto == "fisico":
        return 4
    else:
        return 5


def _score_domain_freshness(domain_age_days: int | None) -> int:
    """Score based on domain age."""
    if domain_age_days is None:
        return 2
    elif domain_age_days < 180:
        return 5
    elif domain_age_days < 365:
        return 3
    else:
        return 1


def get_tier(score: int) -> str:
    """
    Assign tier based on total score.
    
    Args:
        score: Total score (0-100)
        
    Returns:
        Tier letter (S, A, B, C, or D)
    """
    if 80 <= score <= 100:
        return "S"
    elif 65 <= score <= 79:
        return "A"
    elif 50 <= score <= 64:
        return "B"
    elif 35 <= score <= 49:
        return "C"
    else:
        return "D"


if __name__ == "__main__":
    logger.info("Scorer module loaded")
