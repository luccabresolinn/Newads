"""Telegram bot for sending alerts."""

import asyncio
from datetime import datetime

from telegram import Bot
from telegram.error import TelegramError

import config
from utils.logger import get_logger

logger = get_logger(__name__)


async def send_telegram_alert(opportunity: dict) -> bool:
    """
    Send a formatted Telegram alert for an opportunity.
    
    Args:
        opportunity: Opportunity dictionary
        
    Returns:
        True if sent successfully, False otherwise
    """
    if not config.TELEGRAM_BOT_TOKEN or not config.TELEGRAM_CHAT_ID:
        logger.warning("Telegram not configured, skipping alert")
        return False
    
    try:
        bot = Bot(token=config.TELEGRAM_BOT_TOKEN)
        
        # Build message
        domain = opportunity.get("domain", "unknown")
        tier = opportunity.get("tier", "?")
        score = opportunity.get("score", 0)
        action = opportunity.get("acao_recomendada", "monitorar")
        days_running = opportunity.get("days_running", 0)
        creatives = opportunity.get("active_creatives", 0)
        niche = opportunity.get("nicho", "desconhecido")
        reasoning = opportunity.get("razao_monetizacao", "")
        
        # Build breakdown
        breakdown = opportunity.get("breakdown", {})
        breakdown_text = ""
        for key, value in breakdown.items():
            score_val = value.get("score", 0)
            max_val = value.get("max", 0)
            desc = value.get("description", "")
            breakdown_text += f"  • {key}: {score_val}/{max_val} ({desc})\n"
        
        # Format message
        tier_emoji = {"S": "🚨", "A": "🔥", "B": "⚡", "C": "👀", "D": "📊"}
        emoji = tier_emoji.get(tier, "📦")
        
        message = f"""{emoji} **TIER {tier}** - Score {score}/100

**{domain}**
Nicho: {niche}
Ação: {action.replace('_', ' ').upper()}

📊 **Dados:**
• Dias rodando: {days_running}
• Criativas ativas: {creatives}

🔍 **Breakdown:**
{breakdown_text}

💡 **Raciocínio:**
{reasoning}

🌐 **Link:** https://{domain}
"""
        
        # Send message
        await bot.send_message(
            chat_id=config.TELEGRAM_CHAT_ID,
            text=message,
            parse_mode="Markdown",
            disable_web_page_preview=False
        )
        
        logger.info(f"Telegram alert sent for {domain} (Tier {tier})")
        return True
    
    except TelegramError as e:
        logger.error(f"Telegram error: {e}")
        return False
    except Exception as e:
        logger.error(f"Error sending alert: {e}")
        return False


def send_telegram_alert_sync(opportunity: dict) -> bool:
    """
    Synchronous wrapper for sending Telegram alerts.
    
    Args:
        opportunity: Opportunity dictionary
        
    Returns:
        True if sent successfully
    """
    return asyncio.run(send_telegram_alert(opportunity))


if __name__ == "__main__":
    logger.info("Telegram bot module loaded")
