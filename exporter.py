"""Daily report exporting functionality."""

import json
from datetime import datetime

import config
from utils.logger import get_logger
from storage.database import Database, get_opportunities, get_total_analyzed

logger = get_logger(__name__)


def export_daily_report(date_str: str) -> str:
    """
    Export daily report as JSON.
    
    Args:
        date_str: Date in YYYY-MM-DD format
        
    Returns:
        Path to exported report file
    """
    try:
        db = Database()
        db.connect()
        
        # Get opportunities for this date
        opportunities = get_opportunities(
            tiers=["S", "A", "B", "C", "D"],
            date_str=date_str,
            db=db
        )
        
        total_analyzed = get_total_analyzed(date_str, db)
        
        db.close()
        
        # Build report structure
        report = {
            "date": date_str,
            "generated_at": datetime.now().isoformat(),
            "total_analyzed": total_analyzed,
            "opportunities": {
                "S": [o for o in opportunities if o.get("tier") == "S"],
                "A": [o for o in opportunities if o.get("tier") == "A"],
                "B": [o for o in today_opps if o.get("tier") == "B"],
            },
            "summary": {
                "tier_s_count": len([o for o in today_opps if o.get("tier") == "S"]),
                "tier_a_count": len([o for o in opportunities if o.get("tier") == "A"]),
                "tier_b_count": len([o for o in opportunities if o.get("tier") == "B"]),
                "affiliate_count": len([
                    o for o in opportunities
                    if o.get("enrichment", {}).get("has_affiliate_program")
                ]),
                "replicable_count": len([
                    o for o in opportunities
                    if o.get("classification", {}).get("replicavel_7_dias")
                ]),
            }
        }
        
        # Save to file
        filename = f"report_{date_str}.json"
        filepath = config.OUTPUTS_DIR / filename
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False, default=str)
        
        logger.info(f"Daily report exported: {filepath}")
        return str(filepath)
    
    except Exception as e:
        logger.error(f"Error exporting report: {e}")
        raise


if __name__ == "__main__":
    from datetime import date
    path = export_daily_report(date.today().isoformat())
    print(f"Report saved to: {path}")
