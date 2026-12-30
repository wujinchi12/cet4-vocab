"""One-time (idempotent) import of the Anki-derived word bank into the words table.

The JSON file ``backend/data/word_bank_v2.json`` was generated from the two
Anki vocabulary decks supplied by the site owner:

* ``blank.apkg``       -> CET-4 entries (4,027 unique words)
* ``blank (1).apkg``   -> CET-6 entries (1,665 words)

For every entry whose English word already exists in the same level, the
concise meaning, part of speech, phonetic and the new rich fields
(``meaning_full``, ``examples_en``, ``examples_cn``) are updated in place, so
all existing word IDs and user progress stay valid.  Words from the deck that
are not in the database yet are inserted.  Words that only exist in the
current database (e.g. basic words not covered by the deck) are kept.

A row in ``data_migrations`` makes the sync run exactly once per database, even
when several gunicorn workers start at the same time.
"""
from __future__ import annotations

import json
import logging
from pathlib import Path

from sqlalchemy import text

from app.database import engine as default_engine

logger = logging.getLogger(__name__)

MIGRATION_NAME = "word_bank_v2_anki_2026_12"
DATA_PATH = Path(__file__).resolve().parents[2] / "data" / "word_bank_v2.json"

_UPDATE_SQL = text(
    """
    UPDATE words
       SET chinese = :chinese,
           part_of_speech = :part_of_speech,
           phonetic = COALESCE(NULLIF(:phonetic, ''), phonetic),
           meaning_full = :meaning_full,
           examples_en = :examples_en,
           examples_cn = :examples_cn
     WHERE id = :id
    """
)

_INSERT_SQL = text(
    """
    INSERT INTO words
        (english, chinese, part_of_speech, difficulty_level, level, phonetic,
         meaning_full, examples_en, examples_cn, created_at)
    VALUES
        (:english, :chinese, :part_of_speech, 1, :level, :phonetic,
         :meaning_full, :examples_en, :examples_cn, CURRENT_TIMESTAMP)
    """
)


def sync_word_bank_v2(engine_override=None, data_path=None) -> dict:
    """Apply the v2 word bank once. Safe to call on every application start."""
    db_engine = engine_override or default_engine
    path = Path(data_path) if data_path else DATA_PATH
    if not path.is_file():
        logger.warning("word_bank_v2 data file not found: %s", path)
        return {"applied": False, "reason": "missing_data"}

    data = json.loads(path.read_text(encoding="utf-8"))

    with db_engine.begin() as conn:
        conn.execute(
            text(
                "CREATE TABLE IF NOT EXISTS data_migrations "
                "(name VARCHAR(128) PRIMARY KEY, applied_at TIMESTAMP)"
            )
        )
        # Only the worker that wins this insert performs the sync.  Concurrent
        # workers block on the unique key until the winner commits, then get
        # rowcount == 0 and skip.
        claimed = conn.execute(
            text(
                "INSERT INTO data_migrations (name, applied_at) "
                "VALUES (:name, CURRENT_TIMESTAMP) "
                "ON CONFLICT (name) DO NOTHING"
            ),
            {"name": MIGRATION_NAME},
        )
        if claimed.rowcount == 0:
            return {"applied": False, "reason": "already_applied"}

        rows = conn.execute(text("SELECT id, english, level FROM words")).fetchall()
        existing: dict[tuple[str, str], list[int]] = {}
        for wid, eng, lvl in rows:
            if eng:
                key = ((lvl or "cet4").lower(), eng.strip().lower())
                existing.setdefault(key, []).append(wid)

        updates: list[dict] = []
        inserts: list[dict] = []
        for level in ("cet4", "cet6"):
            for entry in data.get(level, []):
                english = (entry.get("english") or "").strip()
                if not english:
                    continue
                params = {
                    "english": english,
                    "chinese": entry.get("chinese") or english,
                    "part_of_speech": entry.get("part_of_speech") or None,
                    "phonetic": entry.get("phonetic") or "",
                    "meaning_full": entry.get("meaning_full") or None,
                    "examples_en": entry.get("examples_en") or None,
                    "examples_cn": entry.get("examples_cn") or None,
                }
                ids = existing.get((level, english.lower()))
                if ids:
                    for wid in ids:
                        updates.append({**params, "id": wid})
                else:
                    inserts.append({**params, "level": level})

        if updates:
            conn.execute(_UPDATE_SQL, updates)
        if inserts:
            conn.execute(_INSERT_SQL, inserts)

    result = {"applied": True, "updated": len(updates), "inserted": len(inserts)}
    logger.info("word bank v2 synced: %s", result)
    return result
