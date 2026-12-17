"""
Dated snapshots of index constituent lists.

Each refresh writes the live list (config/sp500.yaml, config/nasdaq100.yaml) and a
copy under config/universe_history/<name>_<YYYY-MM-DD>.yaml. Snapshots are never
overwritten, so the lists the scanner used on past dates stay on record for
point-in-time backtests.
"""

from __future__ import annotations

import logging
from pathlib import Path

import yaml

logger = logging.getLogger(__name__)

HISTORY_DIR = Path(__file__).parent.parent / "config" / "universe_history"


def write_snapshot(name: str, payload: dict, history_dir: Path | None = None) -> Path | None:
    """Save payload as <name>_<payload['updated_at']>.yaml unless that file exists."""
    folder = history_dir or HISTORY_DIR
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{name}_{payload['updated_at']}.yaml"
    if path.exists():
        logger.info("Snapshot %s already exists — kept as is", path.name)
        return None
    path.write_text(yaml.dump(payload, default_flow_style=False, sort_keys=False))
    logger.info("Saved snapshot %s", path)
    return path
