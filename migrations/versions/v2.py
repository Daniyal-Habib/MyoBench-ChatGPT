"""Version 2: local Design-Build-Test-Learn records for gene delivery research.

All rows are user-entered research records and in-silico hypotheses. No table
holds a validated therapeutic, synthesis order or clinical decision.
"""

from alembic import op

revision = "0002"
down_revision = "0001"


def upgrade() -> None:
    for stmt in [
        """CREATE TABLE delivery_campaigns(
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            gene TEXT NOT NULL REFERENCES genes(symbol),
            modality TEXT NOT NULL CHECK(modality IN ('AAV','LNP')),
            payload TEXT NOT NULL,
            cargo_kb REAL,
            weights TEXT NOT NULL,
            created TEXT NOT NULL)""",
        """CREATE TABLE delivery_candidates(
            id TEXT PRIMARY KEY,
            campaign_id TEXT NOT NULL REFERENCES delivery_campaigns(id) ON DELETE CASCADE,
            round INTEGER NOT NULL,
            name TEXT NOT NULL,
            modality TEXT NOT NULL,
            features TEXT NOT NULL,
            design TEXT NOT NULL,
            rationale TEXT NOT NULL,
            source TEXT NOT NULL,
            created TEXT NOT NULL,
            UNIQUE(campaign_id,name))""",
        """CREATE TABLE delivery_assays(
            id TEXT PRIMARY KEY,
            campaign_id TEXT NOT NULL REFERENCES delivery_campaigns(id) ON DELETE CASCADE,
            candidate_id TEXT NOT NULL REFERENCES delivery_candidates(id) ON DELETE CASCADE,
            model_system TEXT NOT NULL,
            tissue TEXT NOT NULL,
            metric TEXT NOT NULL,
            value REAL NOT NULL,
            unit TEXT NOT NULL,
            n INTEGER NOT NULL,
            batch TEXT NOT NULL,
            notes TEXT NOT NULL,
            observed TEXT NOT NULL)""",
        """CREATE TABLE delivery_handoffs(
            id TEXT PRIMARY KEY,
            campaign_id TEXT NOT NULL REFERENCES delivery_campaigns(id) ON DELETE CASCADE,
            created TEXT NOT NULL,
            status TEXT NOT NULL,
            payload TEXT NOT NULL,
            review TEXT)""",
        "CREATE INDEX delivery_candidates_campaign ON delivery_candidates(campaign_id,round)",
        "CREATE INDEX delivery_assays_campaign ON delivery_assays(campaign_id,candidate_id)",
        "CREATE INDEX delivery_handoffs_campaign ON delivery_handoffs(campaign_id,created)",
    ]:
        op.execute(stmt)


def downgrade() -> None:
    for table in ["delivery_handoffs", "delivery_assays", "delivery_candidates", "delivery_campaigns"]:
        op.drop_table(table)
