import json
from datetime import datetime

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models.word import Word
from app.services.word_bank_sync import repair_word_bank_v2, sync_word_bank_v2


def _make_engine():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(bind=engine)
    return engine


def test_word_bank_sync_updates_inserts_and_is_idempotent(tmp_path):
    engine = _make_engine()
    Session = sessionmaker(bind=engine)
    with Session() as db:
        old4 = Word(english="abandon", chinese="放弃", part_of_speech="n.", difficulty_level=1, level="cet4", phonetic="old4")
        old6 = Word(english="abbreviation", chinese="缩写", part_of_speech="n.", difficulty_level=1, level="cet6", phonetic="keep-me")
        db.add_all([old4, old6])
        db.commit()
        old4_id = old4.id
        old6_id = old6.id

    data = {
        "cet4": [
            {
                "english": "abandon", "phonetic": "英 [x] 美 [y]", "part_of_speech": "v. n.",
                "chinese": "放弃；抛弃；放纵", "meaning_full": "v.放弃；抛弃；放纵\nn.放纵",
                "examples_en": "(1) Those who abandon themselves to despair can not succeed.",
                "examples_cn": "(1) 那些自暴自弃的人无法成功。",
            },
            {
                "english": "brandnew", "phonetic": "英 [z] 美 [z]", "part_of_speech": "adj.",
                "chinese": "全新的", "meaning_full": "adj.全新的",
                "examples_en": "(1) A brandnew word.", "examples_cn": "(1) 一个全新的词。",
            },
        ],
        "cet6": [
            {
                "english": "abbreviation", "phonetic": "", "part_of_speech": "",
                "chinese": "缩写；缩略词", "meaning_full": "n.缩写；缩略词",
                "examples_en": "", "examples_cn": "",
            }
        ],
    }
    path = tmp_path / "bank.json"
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    first = sync_word_bank_v2(engine_override=engine, data_path=path)
    assert first == {"applied": True, "updated": 2, "inserted": 1}

    with Session() as db:
        w4 = db.query(Word).filter(Word.english == "abandon").one()
        assert w4.id == old4_id  # existing id / progress kept
        assert w4.chinese == "放弃；抛弃；放纵"
        assert w4.part_of_speech == "v. n."
        assert w4.phonetic == "英 [x] 美 [y]"
        assert w4.meaning_full.startswith("v.放弃")
        assert "Those who abandon" in w4.examples_en
        assert "自暴自弃" in w4.examples_cn

        w6 = db.query(Word).filter(Word.english == "abbreviation").one()
        assert w6.id == old6_id
        assert w6.chinese == "缩写；缩略词"
        assert w6.phonetic == "keep-me"  # empty incoming phonetic never wipes existing value
        assert w6.part_of_speech == "n."  # empty incoming POS never wipes existing value

        new = db.query(Word).filter(Word.english == "brandnew").one()
        assert new.level == "cet4"
        assert new.chinese == "全新的"
        assert new.meaning_full == "adj.全新的"
        assert new.phonetic == "英 [z] 美 [z]"
        assert db.query(Word).count() == 3

    second = sync_word_bank_v2(engine_override=engine, data_path=path)
    assert second == {"applied": False, "reason": "already_applied"}
    with Session() as db:
        assert db.query(Word).count() == 3


def test_real_word_bank_data_file_is_valid():
    from app.services.word_bank_sync import DATA_PATH

    assert DATA_PATH.is_file(), f"missing {DATA_PATH}"
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    assert len(data["cet4"]) == 4027
    assert len(data["cet6"]) == 1665
    assert all(e["english"] and e["chinese"] for e in data["cet4"] + data["cet6"])
    electronic = next(e for e in data["cet4"] if e["english"] == "electronic")
    assert electronic["part_of_speech"] == "adj." and "电子" in electronic["chinese"]
    for level in ("cet4", "cet6"):
        assert all((e["part_of_speech"] or "").strip() for e in data[level]), f"{level} has an entry without POS"
        assert all(e["meaning_full"] for e in data[level]), f"{level} has an entry without meaning_full"


def test_repair_removes_enrich_duplicates_and_keeps_legit_rows():
    engine = _make_engine()
    Session = sessionmaker(bind=engine)
    synced = sync_word_bank_v2(engine_override=engine)
    assert synced["applied"] is True

    with Session() as db:
        base_count = db.query(Word).count()
        abandon = db.query(Word).filter(Word.english == "abandon", Word.level == "cet4").one()
        abandon_id = abandon.id
        nineteen = db.query(Word).filter(Word.english == "nineteen", Word.level == "cet4").one()
        assert nineteen.part_of_speech == "num."

        recent = datetime(2026, 12, 30, 12, 48, 55)
        # Rows as the legacy enrich hook inserted them: DOCX meaning, heuristic
        # POS, no rich dictionary columns, created during the first v2 deploy.
        db.add_all([
            Word(english=f"enrichdup{i}", chinese="重复释义", part_of_speech="n.", level="cet4", created_at=recent)
            for i in range(20)
        ])
        db.add(Word(english="abandon", chinese="放弃", part_of_speech="v.", level="cet4", created_at=recent))
        # A legitimate old word that is not in the deck and has no POS yet.
        db.add(Word(english="legacyonly", chinese="旧词", part_of_speech=None, level="cet4", created_at=datetime(2025, 1, 1)))
        # A legitimate row created recently but carrying rich v2 data must survive.
        db.add(Word(english="recentlegit", chinese="新词", part_of_speech="n.", level="cet4",
                    meaning_full="n.新词", examples_en="(1) A recent word.", created_at=recent))
        db.commit()
        assert db.query(Word).count() == base_count + 23

    first = repair_word_bank_v2(engine_override=engine)
    assert first == {"applied": True, "deleted_enrich_duplicates": 21, "repaired_pos": 1}

    with Session() as db:
        assert db.query(Word).count() == base_count + 2  # legacyonly + recentlegit kept
        assert db.query(Word).filter(Word.english == "abandon", Word.level == "cet4").one().id == abandon_id
        assert db.query(Word).filter(Word.english == "abandon", Word.level == "cet4").count() == 1
        assert db.query(Word).filter(Word.english == "enrichdup0").count() == 0
        assert db.query(Word).filter(Word.english == "recentlegit").count() == 1
        legacy = db.query(Word).filter(Word.english == "legacyonly").one()
        assert legacy.part_of_speech == "other"
        assert db.query(Word).filter(Word.part_of_speech == None).count() == 0
        assert db.query(Word).filter(Word.english == "nineteen", Word.level == "cet4").one().part_of_speech == "num."
        assert db.query(Word).filter(Word.english == "analytic(al)", Word.level == "cet6").one().part_of_speech == "adj."

    second = repair_word_bank_v2(engine_override=engine)
    assert second == {"applied": False, "reason": "already_applied"}
    with Session() as db:
        assert db.query(Word).count() == base_count + 2
