"""
Main entry point for the anuncios ad intelligence system.

This script initializes the database and starts the APScheduler
with daily and weekly jobs for automated ad monitoring.
"""

import sys
import signal

import config
from utils.logger import get_logger
from scheduler import start_scheduler

logger = get_logger(__name__)

# Application version
VERSION = "1.0.0"

scheduler = None


def signal_handler(sig, frame):
    """Handle graceful shutdown."""
    global scheduler
    logger.info("\nReceived shutdown signal, cleaning up...")
    
    if scheduler:
        scheduler.shutdown()
        logger.info("✓ Scheduler shut down successfully")
    
    logger.info("Goodbye!")
    sys.exit(0)


def main():
    """Main entry point."""
    global scheduler
    
    print("\n" + "=" * 80)
    print(f"🎯  ANUNCIOS - Ad Intelligence System v{VERSION}")
    print("=" * 80 + "\n")
    
    # Validate configuration
    try:
        config.validate_config()
        logger.info("✓ Configuration validated")
    except EnvironmentError as e:
        logger.error(f"Configuration error: {e}")
        sys.exit(1)
    
    # Log startup information
    logger.info(f"Starting anuncios v{VERSION}")
    logger.info(f"Database: {config.DB_PATH}")
    logger.info(f"Max ads per run: {config.MAX_ADS_PER_RUN}")
    logger.info(f"Target countries: {', '.join(config.TARGET_COUNTRIES)}")
    logger.info(f"Minimum days running: {config.MIN_DAYS_RUNNING}")
    logger.info(f"Top advertisers to enrich: {config.TOP_ADVERTISERS_TO_ENRICH}")
    
    # Start scheduler
    try:
        scheduler = start_scheduler()
        logger.info("✓ System started successfully")
        
        # Get next run time
        jobs = scheduler.get_jobs()
        logger.info(f"Scheduled jobs: {len(jobs)}")
        for job in jobs:
            logger.info(f"  • {job.name}: {job.next_run_time}")
        
        logger.info("\n" + "=" * 80)
        logger.info("System is running. Press Ctrl+C to stop.")
        logger.info("=" * 80 + "\n")
        
        # Keep the application running
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
        # Block indefinitely
        try:
            while True:
                signal.pause()
        except AttributeError:
            # signal.pause() is not available on Windows
            import time
            while True:
                time.sleep(1)
    
    except KeyboardInterrupt:
        signal_handler(None, None)
    except Exception as e:
        logger.error(f"Failed to start system: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
