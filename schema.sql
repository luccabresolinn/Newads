-- Schema for anuncios database

-- Advertisers table: core advertiser information
CREATE TABLE IF NOT EXISTS advertisers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    domain TEXT UNIQUE NOT NULL,
    page_name TEXT,
    page_id TEXT,
    first_seen TIMESTAMP,
    last_seen TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_advertisers_domain ON advertisers(domain);
CREATE INDEX IF NOT EXISTS idx_advertisers_created_at ON advertisers(created_at);

-- Daily snapshots: time-series data for each advertiser
CREATE TABLE IF NOT EXISTS daily_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    advertiser_id INTEGER NOT NULL,
    snapshot_date DATE NOT NULL,
    active_creatives INTEGER,
    days_running INTEGER,
    traffic_trend TEXT,
    score_total INTEGER,
    score_tier TEXT,
    classification JSON,
    enrichment JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (advertiser_id) REFERENCES advertisers(id),
    UNIQUE(advertiser_id, snapshot_date)
);

CREATE INDEX IF NOT EXISTS idx_snapshots_date ON daily_snapshots(snapshot_date);
CREATE INDEX IF NOT EXISTS idx_snapshots_tier ON daily_snapshots(score_tier);
CREATE INDEX IF NOT EXISTS idx_snapshots_score ON daily_snapshots(score_total);
CREATE INDEX IF NOT EXISTS idx_snapshots_advertiser ON daily_snapshots(advertiser_id);

-- Opportunities: high-value opportunities for action
CREATE TABLE IF NOT EXISTS opportunities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    advertiser_id INTEGER NOT NULL,
    generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    score INTEGER NOT NULL,
    tier TEXT NOT NULL,
    acao_recomendada TEXT,
    raciocinio TEXT,
    status TEXT DEFAULT 'pending',
    notes TEXT,
    FOREIGN KEY (advertiser_id) REFERENCES advertisers(id)
);

CREATE INDEX IF NOT EXISTS idx_opportunities_score ON opportunities(score);
CREATE INDEX IF NOT EXISTS idx_opportunities_tier ON opportunities(tier);
CREATE INDEX IF NOT EXISTS idx_opportunities_status ON opportunities(status);
CREATE INDEX IF NOT EXISTS idx_opportunities_date ON opportunities(generated_at);

-- Actions: tracking of actions taken on opportunities
CREATE TABLE IF NOT EXISTS actions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    opportunity_id INTEGER NOT NULL,
    action_type TEXT,
    started_at TIMESTAMP,
    result TEXT,
    revenue REAL,
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (opportunity_id) REFERENCES opportunities(id)
);

CREATE INDEX IF NOT EXISTS idx_actions_opportunity ON actions(opportunity_id);
CREATE INDEX IF NOT EXISTS idx_actions_created_at ON actions(created_at);
