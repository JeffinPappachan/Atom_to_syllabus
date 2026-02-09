import unittest
import uuid
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Adjust these imports based on your actual folder structure
from src.dal.models import Base, Atom, Topic, CourseContentMapping
from src.dal.atom_repository import AtomRepository


class TestAtomMapping(unittest.TestCase):

    def setUp(self):
        """
        Runs before EACH test. Sets up a fresh in-memory database.
        """
        # Use SQLite in-memory database for speed and isolation
        self.engine = create_engine("sqlite:///:memory:")

        # Create all tables defined in models.py
        Base.metadata.create_all(self.engine)

        # Create a session to interact with the DB
        Session = sessionmaker(bind=self.engine)
        self.session = Session()

        # Initialize the Repository with this session
        self.repo = AtomRepository(self.session)

    def tearDown(self):
        """
        Runs after EACH test. Closes the session.
        """
        self.session.close()

    # [cite_start]--- Test Case 1: Successful Association [cite: 25] ---
    def test_successful_association(self):
        """
        Test that atoms are correctly linked to a topic.
        Input: 5 generated atoms and a valid topic_id for "Python Loops".
        Expectation: Querying database for topic_id returns exactly those 5 atoms.
        """
        # 1. Setup Data
        topic_id = str(uuid.uuid4())
        topic = Topic(id=topic_id, title="Python Loops")

        atoms = []
        atom_ids = []
        for i in range(5):
            a_id = str(uuid.uuid4())
            atoms.append(Atom(id=a_id, content=f"Loop content {i}"))
            atom_ids.append(a_id)

        self.session.add(topic)
        self.session.add_all(atoms)
        self.session.commit()

        # 2. Action: Call the mapping function
        self.repo.link_atoms_to_topic(atom_ids, topic_id)

        # 3. Expectation: Verify 5 mappings exist
        mappings = (
            self.session.query(CourseContentMapping)
            .filter(CourseContentMapping.topic_id == topic_id)
            .all()
        )

        self.assertEqual(len(mappings), 5, "Should have exactly 5 atoms linked")

        # Verify the IDs match
        linked_atom_ids = [m.atom_id for m in mappings]
        self.assertEqual(set(linked_atom_ids), set(atom_ids))

    # [cite_start]--- Test Case 2: The Orphan Check [cite: 29] ---
    def test_orphan_check(self):
        """
        Test that deleting a topic without force=True marks atoms as Orphaned.
        Input: Request to delete topic while atoms are attached.
        Expectation: Atoms are NOT deleted but flagged as "Orphaned/Needs Re-assignment".
        """
        # 1. Setup Data
        topic_id = str(uuid.uuid4())
        atom_id = str(uuid.uuid4())

        topic = Topic(id=topic_id, title="Old Topic")
        atom = Atom(id=atom_id, content="Important Content", status="Active")

        self.session.add(topic)
        self.session.add(atom)
        self.session.commit()

        # Link them first
        self.repo.link_atoms_to_topic([atom_id], topic_id)

        # 2. Action: Delete WITHOUT force flag
        self.repo.delete_topic(topic_id, force_delete=False)

        # 3. Expectation: Atom still exists, but status is updated
        orphaned_atom = self.session.query(Atom).filter(Atom.id == atom_id).first()

        self.assertIsNotNone(orphaned_atom, "Atom should not be deleted")
        self.assertEqual(
            orphaned_atom.status,
            "Orphaned/Needs Re-assignment",
            "Atom status should be updated to Orphaned",
        )

        # Verify the mapping (glue) is gone
        mapping = (
            self.session.query(CourseContentMapping)
            .filter(CourseContentMapping.topic_id == topic_id)
            .first()
        )
        self.assertIsNone(mapping, "The link (glue) should be removed")

    # [cite_start]--- Test Case 3: Semantic Mismatch Flag [cite: 33] ---
    def test_semantic_mismatch(self):
        """
        Test the 'Sanity Check' layer.
        Input: Attempting to map 'Culinary Arts' atom to 'Machine Learning' Topic.
        Expectation: Record saved, but requires_sme_review is True.
        """
        # 1. Setup Data (Keywords trigger the mock in repo)
        topic_id = str(uuid.uuid4())
        atom_id = str(uuid.uuid4())

        topic = Topic(id=topic_id, title="Machine Learning Basics")
        atom = Atom(id=atom_id, content="Culinary Arts: How to chop onions")

        self.session.add(topic)
        self.session.add(atom)
        self.session.commit()

        # 2. Action: Attempt to link
        self.repo.link_atoms_to_topic([atom_id], topic_id)

        # 3. Expectation: Check the flag
        mapping = (
            self.session.query(CourseContentMapping)
            .filter(CourseContentMapping.atom_id == atom_id)
            .first()
        )

        self.assertTrue(
            mapping.requires_sme_review,
            "Should require SME review due to semantic mismatch",
        )
        self.assertEqual(mapping.review_status, "Pending SME Review")


if __name__ == "__main__":
    unittest.main()
