"""Scheduler for daily and weekly jobs."""

from datetime import datetime
import logging
from concurrent.futures import ThreadPoolExecutor

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

import config
from utils.logger import get_logger
from collectors import fetch_new_ads, run_apify_scraper
from processors import filter_ads, aggregate_by_domain, get_top_advertisers
from processors.enrichment import (
    get_traffic_trend,
    get_domain_age_days,
    check_affiliate_program,
    scrape_landing_page
)
from intelligence import classify_batch, calculate_score
from storage import init_db, Database, update_advertiser_history, save_opportunities
from outputs import export_daily_report, send_telegram_alert_sync
from utils.helpers import chunks

logger = get_logger(__name__)


def run_pipeline(ads: list[dict], label: str) -> None:
    """
    Run the complete ad intelligence pipeline (steps 2-11).
    
    Args:
        ads: Raw ad list from collector
        label: Label for logging (e.g., "daily", "weekly")
    """
    logger.info(f"[{label}] Starting pipeline with {len(ads)} ads")
    
    # 2. Filter and clean
    logger.info(f"[2/{label}] Filtering ads...")
    filtered_ads = filter_ads(ads)
    logger.info(f"  ✓ Filtered to {len(filtered_ads)} ads")
    
    if not filtered_ads:
        logger.warning(f"No ads passed filtering for {label} job")
        return
    
    # 3. Aggregate by domain
    logger.info(f"[3/{label}] Aggregating by domain...")
    aggregates = aggregate_by_domain(filtered_ads)
    logger.info(f"  ✓ Aggregated to {len(aggregates)} domains")
    
    # 4. Get top advertisers
    logger.info(f"[4/{label}] Selecting top advertisers...")
    top_advertisers = get_top_advertisers(aggregates, config.TOP_ADVERTISERS_TO_ENRICH)
    logger.info(f"  ✓ Selected {len(top_advertisers)} top advertisers")
    
    # 5-8. Enrich each advertiser concurrently
    logger.info(f"[5/{label}] Enriching advertisers with traffic trends...")
    
    def enrich_advertiser(advertiser: dict) -> dict:
        domain = advertiser.get("domain")
        
        # Enrich with external APIs
        traffic_trend = get_traffic_trend(domain)
        domain_age = get_domain_age_days(domain)
        affiliate_info = check_affiliate_program(domain)
        landing_page = scrape_landing_page(domain)
        
        enrichment = {
            "traffic_trend": traffic_trend,
            "domain_age_days": domain_age,
            "has_affiliate_program": affiliate_info.get("has_program", False),
            "affiliate_platform": affiliate_info.get("platform"),
            **landing_page
        }
        
        # Get ad bodies for classification
        ad_bodies = [ad.get("ad_creative_bodies", [])[0] for ad in advertiser.get("ads", [])[:3]]
        
        return {
            "domain": domain,
            "page_name": advertiser.get("page_name"),
            "page_id": advertiser.get("page_id"),
            "days_running": advertiser.get("days_running"),
            "active_creatives": advertiser.get("active_creatives"),
            "first_seen": advertiser.get("first_seen"),
            "last_seen": advertiser.get("last_seen"),
            "ad_bodies": ad_bodies,
            **enrichment
        }
    
    with ThreadPoolExecutor(max_workers=10) as executor:
        enriched = list(executor.map(enrich_advertiser, top_advertisers))
    
    logger.info(f"  ✓ Enriched {len(enriched)} advertisers")
    
    # 6-7. Classify in batches
    logger.info(f"[6/{label}] Classifying advertiser with OpenAI...")
    classified = []
    
    for batch_num, batch in enumerate(chunks(enriched, config.BATCH_SIZE), 1):
        batch_results = classify_batch(batch)
        classified.extend(batch_results)
        logger.debug(f"  Classified batch {batch_num}")
    
    logger.info(f"  ✓ Classified {len(classified)} advertisers")
    
    # 7. Calculate scores
    logger.info(f"[7/{label}] Calculating opportunity scores...")
    scored = []
    
    for classified_ad in classified:
        # Skip if error in classification
        if "error" in classified_ad and not classified_ad.get("nicho"):
            continue
        
        # Skip if low confidence
        if classified_ad.get("confianca_analise", 0) < config.CONFIDENCE_MINIMUM:
            continue
        
        advertiser_data = {
            "domain": classified_ad.get("domain"),
            "days_running": classified_ad.get("days_running"),
            "active_creatives": classified_ad.get("active_creatives"),
        }
        enrichment_data = {
            "traffic_trend": classified_ad.get("traffic_trend"),
            "domain_age_days": classified_ad.get("domain_age_days"),
            "has_affiliate_program": classified_ad.get("has_affiliate_program"),
        }
        classification_data = {
            "melhor_monetizacao": classified_ad.get("melhor_monetizacao"),
            "replicavel_7_dias": classified_ad.get("replicavel_7_dias"),
            "tipo_produto": classified_ad.get("tipo_produto"),
            "ticket_estimado": classified_ad.get("ticket_estimado"),
        }
        
        score_result = calculate_score(advertiser_data, enrichment_data, classification_data)
        
        scored.append({
            **classified_ad,
            **score_result
        })
    
    logger.info(f"  ✓ Scored {len(scored)} advertisers")
    
    # 8. Update database
    logger.info(f"[8/{label}] Updating database...")
    db = Database()
    db.connect()
    
    for advertiser in scored:
        try:
            update_advertiser_history(advertiser.get("domain"), advertiser, db)
        except Exception as e:
            logger.error(f"Error updating {advertiser.get('domain')}: {e}")
    
    db.close()
    logger.info(f"  ✓ Updated {len(scored)} records")
    
    # 9. Save Tier S and A opportunities
    logger.info(f"[9/{label}] Saving Tier S & A opportunities...")
    top_tier = [s for s in scored if s.get("score_tier") in ["S", "A"]]
    
    if top_tier:
        try:
            save_opportunities(top_tier)
            logger.info(f"  ✓ Saved {len(top_tier)} opportunities")
        except Exception as e:
            logger.error(f"Error saving opportunities: {e}")
    else:
        logger.info("  No Tier S/A opportunities found")
    
    # 10. Send Telegram alerts
    logger.info(f"[10/{label}] Sending Telegram alerts...")
    alerts_sent = 0
    
    for opportunity in top_tier[:config.MAX_TELEGRAM_ALERTS]:
        try:
            success = send_telegram_alert_sync(opportunity)
            if success:
                alerts_sent += 1
        except Exception as e:
            logger.error(f"Error sending alert: {e}")
    
    logger.info(f"  ✓ Sent {alerts_sent} alerts")
    
    # 11. Export daily report
    logger.info(f"[11/{label}] Exporting {label} report...")
    try:
        report_path = export_daily_report(datetime.now().date().isoformat())
        logger.info(f"  ✓ Exported to {report_path}")
    except Exception as e:
        logger.error(f"Error exporting report: {e}")


def run_daily_job():
    """Execute daily ad intelligence job (06:00)."""
    logger.info("=" * 80)
    logger.info("STARTING DAILY JOB")
    logger.info(f"Time: {datetime.now().isoformat()}")
    logger.info("=" * 80)
    
    try:
        # 1. Fetch new ads
        logger.info("[1/11] Fetching new ads from Meta API...")
        ads = fetch_new_ads(days_back=1)
        logger.info(f"  ✓ Found {len(ads)} ads")
        
        if not ads:
            logger.warning("No ads found, aborting job")
            return
        
        # Run shared pipeline (steps 2-11)
        run_pipeline(ads, "daily")
        
        logger.info("=" * 80)
        logger.info("DAILY JOB COMPLETED SUCCESSFULLY")
        logger.info("=" * 80)
    
    except Exception as e:
        logger.error(f"DAILY JOB FAILED: {e}", exc_info=True)


def run_weekly_job():
    """Execute weekly deep scrape job (Sunday 08:00)."""
    logger.info("=" * 80)
    logger.info("STARTING WEEKLY DEEP SCRAPE JOB")
    logger.info(f"Time: {datetime.now().isoformat()}")
    logger.info("=" * 80)
    
    try:
        # 1. Run Apify scraper
        logger.info("[1/11] Running Apify deep scraper...")
        apify_ads = run_apify_scraper(max_items=10000)
        logger.info(f"  ✓ Scraped {len(apify_ads)} ads")
        
        if not apify_ads:
            logger.warning("No ads from Apify, aborting weekly job")
            return
        
        # Run shared pipeline (steps 2-11)
        run_pipeline(apify_ads, "weekly")
        
        logger.info("=" * 80)
        logger.info("WEEKLY JOB COMPLETED SUCCESSFULLY")
        logger.info("=" * 80)
    
    except Exception as e:
        logger.error(f"WEEKLY JOB FAILED: {e}", exc_info=True)


def start_scheduler():
    """Start the APScheduler with configured jobs."""
    logger.info("Initializing scheduler...")
    
    # Initialize database
    try:
        init_db()
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        raise
    
    scheduler = BackgroundScheduler()
    
    # Daily job at 06:00
    scheduler.add_job(
        run_daily_job,
        CronTrigger(hour=6, minute=0),
        id="daily_job",
        name="Daily Ad Intelligence Job",
        replace_existing=True
    )
    logger.info("✓ Scheduled daily job at 06:00")
    
    # Weekly job on Sunday at 08:00
    scheduler.add_job(
        run_weekly_job,
        CronTrigger(day_of_week=6, hour=8, minute=0),
        id="weekly_job",
        name="Weekly Deep Scrape Job",
        replace_existing=True
    )
    logger.info("✓ Scheduled weekly job on Sunday at 08:00")
    
    scheduler.start()
    logger.info("✓ Scheduler started successfully")
    
    return scheduler


if __name__ == "__main__":
    # Manual test run
    logger.info("Running daily job manually...")
    run_daily_job()
