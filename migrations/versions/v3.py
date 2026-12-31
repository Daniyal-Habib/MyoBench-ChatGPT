"""Freeze local review snapshots and allow one pending-to-reviewed transition."""

from alembic import op

revision = "0003"
down_revision = "0002"


def upgrade() -> None:
    # Mark existing decisions explicitly. Never manufacture a receipt on upgrade.
    op.execute("ALTER TABLE delivery_handoffs ADD COLUMN review_sha256 TEXT")
    op.execute(
        """UPDATE delivery_handoffs SET review_sha256='legacy'
           WHERE status != 'pending_scientist_review' AND review IS NOT NULL"""
    )
    op.execute(
        """CREATE TRIGGER handoff_pending BEFORE INSERT ON delivery_handoffs
        WHEN NEW.status != 'pending_scientist_review' OR NEW.review IS NOT NULL
          OR NEW.review_sha256 IS NOT NULL
          OR EXISTS (SELECT 1 FROM delivery_handoffs WHERE id=NEW.id)
        BEGIN SELECT RAISE(ABORT, 'New handoffs must be pending'); END"""
    )
    op.execute(
        """CREATE TRIGGER handoff_review_once BEFORE UPDATE ON delivery_handoffs
        WHEN NEW.id IS NOT OLD.id OR NEW.campaign_id IS NOT OLD.campaign_id
          OR NEW.created IS NOT OLD.created OR NEW.payload IS NOT OLD.payload
          OR OLD.status != 'pending_scientist_review' OR OLD.review IS NOT NULL
          OR OLD.review_sha256 IS NOT NULL
          OR NEW.status NOT IN ('approved_for_wet_lab','changes_requested','rejected')
          OR NEW.review_sha256 IS NULL OR length(NEW.review_sha256) != 64
          OR NOT json_valid(NEW.review) OR NEW.review IS NULL
          OR json_extract(NEW.review,'$.decision') IS NOT NEW.status
          OR json_type(NEW.review,'$.scientist') IS NOT 'text'
          OR length(trim(json_extract(NEW.review,'$.scientist'))) = 0
        BEGIN SELECT RAISE(ABORT, 'Only one named review of an immutable handoff is allowed'); END"""
    )
    op.execute(
        """CREATE TRIGGER handoff_keep BEFORE DELETE ON delivery_handoffs
        BEGIN SELECT RAISE(ABORT, 'Handoffs are immutable'); END"""
    )


def downgrade() -> None:
    for name in ("handoff_keep", "handoff_review_once", "handoff_pending"):
        op.execute(f"DROP TRIGGER {name}")
    op.drop_column("delivery_handoffs", "review_sha256")
