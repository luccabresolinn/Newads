# 🎯 Anuncios - Ad Intelligence System

An advanced automated ad intelligence platform that monitors active advertisers on the Meta Ad Library, enriches their data, classifies them using AI, and delivers ranked opportunities for monetization.

## 📊 System Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                   ANUNCIOS ARCHITECTURE                          │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌─────────────┐  ┌──────────────┐  ┌───────────────┐           │
│  │  Meta API   │  │ Apify Scraper│  │ SimilarWeb    │           │
│  │   Collector │  │              │  │ Enrichment    │           │
│  └──────┬──────┘  └──────┬───────┘  └───────┬───────┘           │
│         │                │                  │                   │
│         └────────────────┼──────────────────┘                   │
│                          │                                       │
│                    ┌─────▼─────┐                                │
│                    │   Filters  │  (Format, Clean, Exclude)     │
│                    └─────┬─────┘                                │
│                          │                                       │
│                 ┌────────▼────────┐                             │
│                 │  Aggregator     │  (Group by domain)          │
│                 └────────┬────────┘                             │
│                          │                                       │
│            ┌─────────────▼─────────────┐                        │
│            │  Enrichment Pipeline      │                        │
│            │  • Traffic Trends         │                        │
│            │  • Domain Age             │                        │
│            │  • Affiliate Programs     │                        │
│            │  • Landing Page Scrape    │                        │
│            └────────────┬──────────────┘                        │
│                         │                                        │
│              ┌──────────▼──────────┐                            │
│              │  OpenAI Classifier  │  (Batch processing)        │
│              │  • Niche            │                            │
│              │  • Business Model   │                            │
│              │  • Monetization     │                            │
│              └──────────┬──────────┘                            │
│                         │                                        │
│                ┌────────▼────────┐                              │
│                │  Scorer         │  (6-dimension scoring)       │
│                │  • Longevity    │                              │
│                │  • Creative     │                              │
│                │  • Traffic      │                              │
│                │  • Monetization │                              │
│                │  • Margin       │                              │
│                │  • Freshness    │                              │
│                └────────┬────────┘                              │
│                         │                                        │
│        ┌────────────────┼────────────────┐                      │
│        │                │                │                      │
│   ┌────▼──────┐  ┌──────▼────┐  ┌───────▼──────┐              │
│   │  Database │  │  Telegram  │  │  Dashboard   │              │
│   │  Storage  │  │  Alerts    │  │  & Exports   │              │
│   └───────────┘  └────────────┘  └──────────────┘              │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘
```

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- API Keys: Meta, OpenAI, Telegram, SimilarWeb (optional), Apify (optional)

### Installation

```bash
# Clone the repository
git clone <repo-url>
cd anuncios

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env and add your API keys
```

### Configuration

```bash
# Create .env file with required variables:
FACEBOOK_ACCESS_TOKEN=<your-token>
FACEBOOK_APP_ID=<your-app-id>
FACEBOOK_APP_SECRET=<your-secret>
OPENAI_API_KEY=<your-key>
TELEGRAM_BOT_TOKEN=<your-token>
TELEGRAM_CHAT_ID=<your-chat-id>
APIFY_API_TOKEN=<your-token>  # Optional for deep scraping
SIMILARWEB_API_KEY=<your-key>  # Optional for traffic trends
```

### Run the System

```bash
# Start the automated scheduler (runs daily at 06:00, weekly Sunday 08:00)
python main.py

# Or run a manual daily job
python scheduler.py

# View the dashboard
streamlit run outputs/dashboard.py
```

### Run Tests

```bash
pytest tests/
pytest tests/test_scorer.py -v
pytest tests/test_collectors.py -v
```

## 📋 Project Structure

```
anuncios/
├── main.py                    # Entry point and scheduler starter
├── scheduler.py               # Daily/weekly job orchestration
├── config.py                  # Configuration management
├── requirements.txt           # Python dependencies
├── .env.example              # Environment variables template
│
├── collectors/               # Data collection layer
│   ├── meta_api.py          # Meta Ad Library API
│   └── apify_scraper.py     # Deep scraping via Apify
│
├── processors/              # Data processing layer
│   ├── filters.py           # Ad filtering and validation
│   ├── aggregator.py        # Grouping by domain
│   └── enrichment.py        # Traffic, domain, affiliate checks
│
├── intelligence/            # AI analysis layer
│   ├── prompts.py           # OpenAI classification prompt
│   ├── classifier.py        # Batch OpenAI calls
│   └── scorer.py            # 6-dimension scoring algorithm
│
├── storage/                 # Data persistence
│   ├── database.py          # SQLite operations
│   └── schema.sql           # Database schema
│
├── outputs/                 # Result delivery
│   ├── dashboard.py         # Streamlit visualization
│   ├── telegram_bot.py      # Telegram alerts
│   └── exporter.py          # JSON report export
│
├── utils/                   # Utilities
│   ├── logger.py            # Structured logging
│   └── helpers.py           # Common functions
│
└── tests/                   # Unit tests
    ├── test_collectors.py
    ├── test_processors.py
    ├── test_scorer.py
    └── fixtures/
        └── sample_ads.json
```

## 🔄 Daily Workflow

Every day at **06:00 UTC**:

1. **Fetch Ads** (Meta API)
   - Retrieves 5,000 active ads from Meta Ad Library
   - Filters by country (BR)

2. **Filter & Clean**
   - Removes low-quality ads
   - Excludes sensitive categories (housing, employment, gambling)
   - Filters excluded large brand domains

3. **Aggregate by Domain**
   - Groups ads by website
   - Calculates days running
   - Counts active creatives

4. **Select Top 200**
   - Ranks advertisers by ad longevity
   - Focuses on scaling businesses

5. **Enrich Data**
   - **Traffic Trends**: 3-month trend from SimilarWeb
   - **Domain Age**: WHOIS lookup
   - **Affiliate Programs**: Checks common paths
   - **Landing Page**: Scrapes content, detects platform

6. **Classify with AI**
   - Batches of 20 ads through GPT-4o-mini
   - Extracts: niche, business model, product type, monetization
   - Confidence scoring

7. **Calculate Score** (0-100 points)
   - Ad Longevity: 0-25 pts
   - Creative Pattern: 0-20 pts
   - Traffic Trend: 0-20 pts
   - Monetization: 0-20 pts
   - Niche Margin: 0-10 pts
   - Domain Freshness: 0-5 pts

8. **Save to Database**
   - Creates daily snapshot
   - Upserts advertiser record

9. **Send Alerts**
   - Top 5 Tier S opportunities via Telegram
   - Formatted with breakdown and reasoning

10. **Export Report**
    - JSON with all opportunities
    - Summary statistics

## 📊 Scoring Dimensions

### 1. Ad Longevity (0-25 pts)
- 60+ days: 25 pts
- 45-59 days: 20 pts
- 30-44 days: 15 pts
- 20-29 days: 10 pts
- <20 days: 0 pts

### 2. Creative Pattern (0-20 pts)
- 1-5 creatives: 20 pts (clear focus)
- 6-15 creatives: 12 pts (testing phase)
- 16-30 creatives: 5 pts (heavy testing)
- 30+ creatives: 0 pts (large company or chaos)

### 3. Traffic Trend (0-20 pts)
- Subindo (↑ >15%): 20 pts
- Estável (±15%): 10 pts
- Caindo (↓ >15%): 0 pts
- Sem dados: 5 pts

### 4. Monetization (0-20 pts)
- Afiliado + confirmed program: 20 pts
- Replicar + replicável 7 dias: 18 pts
- Oferecer serviço: 15 pts
- Monitorar: 5 pts

### 5. Niche Margin (0-10 pts)
- Digital + alto/premium ticket: 10 pts
- Digital + baixo ticket: 7 pts
- Serviço: 8 pts
- Físico: 4 pts

### 6. Domain Freshness (0-5 pts)
- <180 dias: 5 pts
- 180-365 dias: 3 pts
- 365+ dias: 1 pt

## 🎯 Tier Assignment

| Tier | Score | Definition |
|------|-------|-----------|
| **S** | 80-100 | 🚨 Urgent - Execute immediately |
| **A** | 65-79 | 🔥 High potential - Quick analysis |
| **B** | 50-64 | ⚡ Moderate - Worth monitoring |
| **C** | 35-49 | 👀 Low potential - Research possible |
| **D** | 0-34 | 📊 Not suitable - Archive |

## 💰 Cost Breakdown

| Service | Type | Monthly Cost | Usage |
|---------|------|--------------|-------|
| Meta API | Included | $0 | Unlimited |
| OpenAI | gpt-4o-mini | ~$2-5 | 200 ads × ~500 tokens |
| SimilarWeb | Standard | ~$99 | 200 requests/day |
| Telegram | Bot API | $0 | Unlimited |
| Apify | Residential Proxy | ~$20 | 10K items/month |
| **Total** | | **~$121-124** | **Full pipeline** |

*Costs vary by volume and usage tiers*

## ✨ Success Metrics

- **Actionable Opportunities**: >10 Tier S/A per week
- **Classification Accuracy**: >85% (manual validation)
- **Affiliate Detection**: >90% precision
- **False Positive Rate**: <5% (manual review)
- **Processing Time**: <3 hours for full pipeline
- **Database Records**: 1000+ opportunities after 30 days

## ⚠️ Known Limitations

| Limitation | Impact | Mitigation |
|-----------|--------|-----------|
| Meta API Rate Limits | 5000 ads/day cap | Gentle pagination, scheduled runs |
| SimilarWeb Coverage | ~70% of sites | Fallback to "sem_dados" + monitoring |
| Classification Confidence | Some low-confidence analyses | Filter by confiança_analise >= 60 |
| WHOIS Lookup Failures | ~10% missing domain age | Flag in enrichment, score adjusted |
| Landing Page Errors | Network timeouts, blocked sites | Graceful error handling, retry logic |
| Affiliate Path Detection | Only checks common patterns | Manual verification recommended |

## 🔐 Security & Best Practices

- ✅ All credentials in `.env`, never hardcoded
- ✅ API tokens rotated monthly
- ✅ Structured logging (no credential leaks)
- ✅ Rate limiting and backoff strategies
- ✅ HTTPS for all external APIs
- ✅ Database encryption ready (future)

## 📈 Scaling Considerations

- **5K ads/day**: Current setup (daily job runs in ~3 hours)
- **10K ads/day**: Increase parallelization, batch size to 50
- **50K ads/day**: Distributed processing, Kafka queues
- **Multi-region**: Separate schedulers per region with load balancing

## 🛠️ Development

### Add New Enrichment Source

```python
# In processors/enrichment.py
@lru_cache(maxsize=200)
def get_my_new_metric(domain: str) -> str:
    """Fetch new metric for domain."""
    # Your implementation
    return result

# Update enrichment pipeline in scheduler.py
enriched_data = {
    **enrichment,
    "new_metric": get_my_new_metric(domain)
}
```

### Customize Scoring

```python
# In intelligence/scorer.py
def _score_my_dimension(value: type) -> int:
    """Custom scoring logic."""
    if value > threshold:
        return max_points
    return lower_points

# Add to calculate_score()
breakdown["my_dimension"] = {
    "score": _score_my_dimension(...),
    "max": max_points
}
```

### Extend Classification Prompt

```python
# In intelligence/prompts.py
CLASSIFICATION_PROMPT = """
... existing prompt ...
  "my_new_field": "description for the field"
"""
```

## 📞 Support & Troubleshooting

### Common Issues

**"Missing required environment variables"**
- Check `.env` file exists in project root
- Verify all keys in `.env.example` are populated
- Run `python config.py` to test

**"Rate limit errors from Meta API"**
- Job respects exponential backoff
- Check `logs/anuncios.log` for details
- Reduce `MAX_ADS_PER_RUN` in config

**"Low classification confidence"**
- Landing page scraping may have failed
- Check enrichment data completeness
- Review raw ad copy for clarity

**"Dashboard not loading"**
- Run `streamlit run outputs/dashboard.py`
- Check database has records from recent run
- Verify database permission in logs

## 📄 License

This project is proprietary. All rights reserved.

## 🙏 Acknowledgments

- Meta Ad Library API for ad data
- OpenAI GPT-4o-mini for classification
- SimilarWeb for traffic data
- Apify for advanced scraping
- APScheduler for job orchestration

---

**Version**: 1.0.0  
**Last Updated**: January 2024  
**Status**: Production Ready
