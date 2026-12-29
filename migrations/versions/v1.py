"""Versioned scientific experiment records and compact reference indexes."""

from alembic import op

revision = "0001"
down_revision = None


def upgrade() -> None:
    for stmt in [
        "CREATE TABLE genes(symbol TEXT PRIMARY KEY,sha256 TEXT NOT NULL,source TEXT NOT NULL)",
        "CREATE TABLE studies(id TEXT PRIMARY KEY,gene TEXT REFERENCES genes(symbol),version TEXT NOT NULL,sha256 TEXT NOT NULL,source TEXT NOT NULL)",
        "CREATE TABLE settings(key TEXT PRIMARY KEY,value TEXT NOT NULL)",
        "CREATE TABLE experiments(id TEXT PRIMARY KEY,parent TEXT,name TEXT NOT NULL,kind TEXT NOT NULL,description TEXT,project TEXT,params TEXT,inputs TEXT,environment TEXT,created TEXT,updated TEXT,status TEXT NOT NULL,archived INTEGER DEFAULT 0,result TEXT,error TEXT,elapsed REAL DEFAULT 0,owner INTEGER,output_hash TEXT)",
        "CREATE TABLE events(seq INTEGER PRIMARY KEY AUTOINCREMENT,experiment_id TEXT REFERENCES experiments(id) ON DELETE CASCADE,time TEXT,phase TEXT,data TEXT)",
        "CREATE INDEX sequence ON events(experiment_id,seq)",
        "CREATE TABLE profiles(id TEXT PRIMARY KEY,data TEXT NOT NULL)",
    ]:
        op.execute(stmt)


def downgrade() -> None:
    for table in ["events", "experiments", "settings", "studies", "genes", "profiles"]:
        op.drop_table(table)
