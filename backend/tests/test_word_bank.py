import json

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models.word import Word
from app.services.word_bank_sync import sync_word_bank_v2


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
                "english": "abbreviation", "phonetic": "", "part_of_speech": "n.",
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
