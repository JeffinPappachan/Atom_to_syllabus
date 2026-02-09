# File: src/dal/models.py
import uuid
from sqlalchemy import Column, String, Boolean, ForeignKey
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class Atom(Base):
    __tablename__ = "atoms"
    # Added default UUID generator
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    content = Column(String)
    status = Column(String, default="Active")


class Topic(Base):
    __tablename__ = "topics"
    # Added default UUID generator
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    title = Column(String)


class CourseContentMapping(Base):
    __tablename__ = "course_content_mapping"

    # CRITICAL FIX: Added default generator here.
    # This ensures a unique ID is created automatically when you save a mapping.
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))

    atom_id = Column(String, ForeignKey("atoms.id"))
    topic_id = Column(String, ForeignKey("topics.id"))

    review_status = Column(String, default="Active")
    requires_sme_review = Column(Boolean, default=False)
