"""Database operations for the anuncios project."""

import json
import sqlite3
from datetime import datetime, date
from typing import Optional
from pathlib import Path

import config
from utils.logger import get_logger

logger = get_logger(__name__)


class Database:
    """Database connection and operations manager."""
    
    def __init__(self, db_path: Path = None):
        """Initialize database connection."""
        self.db_path = db_path or config.DB_PATH
        self.connection = None
    
    def connect(self) -> None:
        """Create database connection."""
        try:
            self.connection = sqlite3.connect(str(self.db_path))
            self.connection.row_factory = sqlite3.Row
            logger.info(f"Connected to database: {self.db_path}")
        except Exception as e:
            logger.error(f"Failed to connect to database: {e}")
            raise
    
    def close(self) -> None:
        """Close database connection."""
        if self.connection:
            self.connection.close()
            logger.debug("Database connection closed")
    
    def execute(self, sql: str, params: tuple = ()) -> sqlite3.Cursor:
        """Execute a SQL query."""
        if not self.connection:
            self.connect()
        
        try:
            return self.connection.execute(sql, params)
        except Exception as e:
            logger.error(f"SQL error: {e}\nSQL: {sql}")
            raise
    
    def commit(self) -> None:
        """Commit pending changes."""
        if self.connection:
            self.connection.commit()
    
    def __enter__(self):
        """Context manager entry."""
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        if exc_type is None:
            self.commit()
        self.close()
        return False


def init_db(db_path: Path = None) -> None:
    """
    Initialize database and create tables.
    
    Args:
        db_path: Path to database file
    """
    db = Database(db_path)
    db.connect()
    
    try:
        # Read and execute schema
        schema_path = Path(__file__).parent / "schema.sql"
        with open(schema_path, 'r', encoding='utf-8') as f:
            schema = f.read()
        
        db.connection.executescript(schema)
        db.commit()
        
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Error initializing database: {e}")
        raise
    finally:
        db.close()


def update_advertiser_history(
    domain: str,
    today_data: dict,
    db: Database = None
) -> None:
    """
    Upsert advertiser and create daily snapshot.
    
    Args:
        domain: Advertiser domain
        today_data: Data for today's snapshot
        db: Database connection (will create if None)
    """
    should_close = False
    if not db:
        db = Database()
        db.connect()
        should_close = True
    
    try:
        # Upsert advertiser
        cursor = db.execute(
            """
            INSERT INTO advertisers (domain, page_name, page_id, first_seen, last_seen)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(domain) DO UPDATE SET
                page_name = ?,
                page_id = ?,
                last_seen = ?,
                updated_at = CURRENT_TIMESTAMP
            """,
            (
                domain,
                today_data.get("page_name"),
                today_data.get("page_id"),
                today_data.get("first_seen"),
                today_data.get("last_seen"),
                today_data.get("page_name"),
                today_data.get("page_id"),
                today_data.get("last_seen")
            )
        )
        # Always get the advertiser ID after upsert
        cursor = db.execute(
            "SELECT id FROM advertisers WHERE domain = ?",
            (domain,)
        )
        advertiser_id = cursor.fetchone()[0]
        
        # Insert daily snapshot
        db.execute(
            """
            INSERT OR REPLACE INTO daily_snapshots
            (advertiser_id, snapshot_date, active_creatives, days_running, 
             traffic_trend, score_total, score_tier, classification, enrichment)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                advertiser_id,
                date.today().isoformat(),
                today_data.get("active_creatives"),
                today_data.get("days_running"),
                today_data.get("traffic_trend"),
                today_data.get("score_total"),
                today_data.get("score_tier"),
                json.dumps(today_data.get("classification", {})),
                json.dumps(today_data.get("enrichment", {}))
            )
        )
        
        logger.debug(f"Updated advertiser history: {domain}")
    
    except Exception as e:
        logger.error(f"Error updating advertiser history for {domain}: {e}")
        raise
    finally:
        if should_close:
            db.commit()
            db.close()


def save_opportunities(
    opportunities: list[dict],
    db: Database = None
) -> None:
    """
    Save opportunities to database.
    
    Args:
        opportunities: List of opportunity dictionaries
        db: Database connection (will create if None)
    """
    should_close = False
    if not db:
        db = Database()
        db.connect()
        should_close = True
    
    try:
        for opp in opportunities:
            # Get advertiser ID
            cursor = db.execute(
                "SELECT id FROM advertisers WHERE domain = ?",
                (opp.get("domain"),)
            )
            row = cursor.fetchone()
            
            if not row:
                logger.warning(f"Advertiser not found for {opp.get('domain')}")
                continue
            
            advertiser_id = row[0]
            
            # Check if opportunity already exists for this advertiser today
            cursor = db.execute(
                "SELECT id FROM opportunities WHERE advertiser_id = ? AND DATE(generated_at) = DATE('now')",
                (advertiser_id,)
            )
            if cursor.fetchone():
                logger.debug(f"Opportunity already exists for {opp.get('domain')} today, skipping")
                continue
            
            # Insert opportunity
            db.execute(
                """
                INSERT INTO opportunities
                (advertiser_id, score, tier, acao_recomendada, raciocinio)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    advertiser_id,
                    opp.get("score_total"),
                    opp.get("score_tier"),
                    opp.get("melhor_monetizacao"),
                    opp.get("razao_monetizacao")
                )
            )
        
        db.commit()
        logger.info(f"Saved {len(opportunities)} opportunities")
    
    except Exception as e:
        logger.error(f"Error saving opportunities: {e}")
        raise
    finally:
        if should_close:
            db.close()


def get_opportunities(
    tiers: list = None,
    acoes: list = None,
    min_days: int = 0,
    date_str: str = None,
    db: Database = None
) -> list[dict]:
    """
    Query opportunities with filters.
    
    Args:
        tiers: List of tier letters to filter (e.g., ["S", "A"])
        acoes: List of actions to filter
        min_days: Minimum days running
        date_str: Date in YYYY-MM-DD format to filter opportunities
        db: Database connection (will create if None)
        
    Returns:
        List of opportunity dictionaries
    """
    should_close = False
    if not db:
        db = Database()
        db.connect()
        should_close = True
    
    try:
        tiers = tiers or ["S", "A"]
        acoes = acoes or []
        
        tier_placeholders = ",".join("?" * len(tiers))
        
        date_filter = ""
        date_params = []
        if date_str:
            date_filter = "AND DATE(o.generated_at) = ?"
            date_params = [date_str]
        
        sql = f"""
            SELECT 
                a.domain,
                a.page_name,
                a.page_id,
                o.id as opportunity_id,
                o.score,
                o.tier,
                o.acao_recomendada,
                o.raciocinio,
                o.generated_at,
                ds.active_creatives,
                ds.days_running,
                ds.traffic_trend,
                ds.classification,
                ds.enrichment
            FROM opportunities o
            JOIN advertisers a ON o.advertiser_id = a.id
            LEFT JOIN daily_snapshots ds ON a.id = ds.advertiser_id
                AND ds.snapshot_date = (
                    SELECT MAX(snapshot_date) FROM daily_snapshots 
                    WHERE advertiser_id = a.id
                )
            WHERE o.tier IN ({tier_placeholders})
            AND ds.days_running >= ?
            {date_filter}
            ORDER BY o.score DESC
        """
        
        cursor = db.execute(sql, tiers + [min_days] + date_params)
        
        opportunities = []
        for row in cursor.fetchall():
            opp = dict(row)
            # Parse JSON fields
            if opp.get("classification"):
                opp["classification"] = json.loads(opp["classification"])
            if opp.get("enrichment"):
                opp["enrichment"] = json.loads(opp["enrichment"])
            opportunities.append(opp)
        
        return opportunities
    
    finally:
        if should_close:
            db.close()


def get_total_analyzed(date_str: str, db: Database = None) -> int:
    """
    Get count of analyzers for a specific date.
    
    Args:
        date_str: Date in YYYY-MM-DD format
        db: Database connection (will create if None)
        
    Returns:
        Count of analyzed advertisers
    """
    should_close = False
    if not db:
        db = Database()
        db.connect()
        should_close = True
    
    try:
        cursor = db.execute(
            "SELECT COUNT(*) FROM daily_snapshots WHERE snapshot_date = ?",
            (date_str,)
        )
        return cursor.fetchone()[0]
    finally:
        if should_close:
            db.close()


if __name__ == "__main__":
    init_db()
    print("✓ Database initialized")
