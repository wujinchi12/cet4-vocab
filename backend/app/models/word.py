from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime
from app.database import Base


class Word(Base):
    __tablename__ = "words"

    id = Column(Integer, primary_key=True, index=True)
    english = Column(String, nullable=False, index=True)
    chinese = Column(String, nullable=False)
    part_of_speech = Column(String, nullable=True)
    difficulty_level = Column(Integer, default=1)
    level = Column(String, default="cet4", index=True)
    phonetic = Column(String, nullable=True)
    # Richer dictionary data imported from the Anki vocabulary decks (2026-12).
    meaning_full = Column(Text, nullable=True)
    examples_en = Column(Text, nullable=True)
    examples_cn = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
