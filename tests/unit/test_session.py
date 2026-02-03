"""Tests for session management."""

import tempfile
from pathlib import Path

import pytest

from startup.models import ConversationSession, MessageRole, SessionStage
from startup.session import SessionManager

pytestmark = pytest.mark.unit


class TestSessionManager:
    """Tests for SessionManager class."""

    @pytest.fixture
    def temp_sessions_dir(self):
        """Create a temporary directory for sessions."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield Path(tmpdir)

    @pytest.fixture
    def session_manager(self, temp_sessions_dir):
        """Create a SessionManager with temporary directory."""
        return SessionManager(sessions_dir=temp_sessions_dir)

    def test_generate_session_id(self, session_manager):
        """Test session ID generation."""
        session_id = session_manager.generate_session_id()
        assert isinstance(session_id, str)
        assert len(session_id) > 0
        # Should contain timestamp and uuid
        assert "_" in session_id

    def test_generate_unique_session_ids(self, session_manager):
        """Test that generated session IDs are unique."""
        ids = [session_manager.generate_session_id() for _ in range(10)]
        assert len(set(ids)) == 10

    def test_create_session(self, session_manager):
        """Test creating a new session."""
        session = session_manager.create_session("My Project")
        assert session.project_name == "My Project"
        assert session.prd.title == "My Project - PRD"
        assert session.tdd.title == "My Project - TDD"
        assert session.stage == SessionStage.PRD_BRAINSTORM

    def test_create_session_default_name(self, session_manager):
        """Test creating a session with default name."""
        session = session_manager.create_session()
        assert session.project_name == "Untitled Project"

    def test_get_session_filepath(self, session_manager, temp_sessions_dir):
        """Test getting session file path (returns messages file path)."""
        filepath = session_manager.get_session_filepath("test_123")
        assert filepath == temp_sessions_dir / "test_123.msg.json"

    def test_save_session(self, session_manager, temp_sessions_dir):
        """Test saving a session to 3 separate files."""
        session = session_manager.create_session("Test Project")
        session.add_prd_message(MessageRole.USER, "Hello")

        filepath = session_manager.save_session(session)

        # Check messages file exists
        assert filepath.exists()
        assert filepath.suffix == ".json"
        assert filepath.name.endswith(".msg.json")
        
        # Check PRD and TDD files exist
        prd_filepath = session_manager.get_prd_filepath(session.session_id)
        tdd_filepath = session_manager.get_tdd_filepath(session.session_id)
        assert prd_filepath.exists()
        assert tdd_filepath.exists()

        # Verify messages JSON content
        import json
        messages_content = json.loads(filepath.read_text())
        assert messages_content["project_name"] == "Test Project"
        assert messages_content["session_id"] == session.session_id

    def test_save_session_with_json_data(self, session_manager):
        """Test that messages are saved as proper JSON."""
        session = session_manager.create_session("Test Project")
        session.add_prd_message(MessageRole.USER, "Test message")
        filepath = session_manager.save_session(session)

        import json
        messages_data = json.loads(filepath.read_text())
        assert "prd_messages" in messages_data
        assert "tdd_messages" in messages_data
        assert len(messages_data["prd_messages"]) == 1
        assert messages_data["prd_messages"][0]["content"] == "Test message"

    def test_load_session(self, session_manager):
        """Test loading a session from file."""
        # Create and save a session
        original = session_manager.create_session("Test Project")
        original.add_prd_message(MessageRole.USER, "Hello")
        original.add_prd_message(MessageRole.ASSISTANT, "Hi there!")
        session_manager.save_session(original)

        # Load the session
        loaded = session_manager.load_session(original.session_id)

        assert loaded.session_id == original.session_id
        assert loaded.project_name == original.project_name
        assert len(loaded.prd_messages) == 2
        assert loaded.prd_messages[0].content == "Hello"
        assert loaded.prd_messages[1].content == "Hi there!"

    def test_load_nonexistent_session(self, session_manager):
        """Test loading a session that doesn't exist."""
        with pytest.raises(FileNotFoundError):
            session_manager.load_session("nonexistent")

    def test_list_sessions_empty(self, session_manager):
        """Test listing sessions when none exist."""
        sessions = session_manager.list_sessions()
        assert sessions == []

    def test_list_sessions(self, session_manager):
        """Test listing available sessions."""
        # Create multiple sessions
        session1 = session_manager.create_session("Project 1")
        session_manager.save_session(session1)

        session2 = session_manager.create_session("Project 2")
        session_manager.save_session(session2)

        sessions = session_manager.list_sessions()

        assert len(sessions) == 2
        project_names = [s["project_name"] for s in sessions]
        assert "Project 1" in project_names
        assert "Project 2" in project_names

    def test_list_sessions_sorted_by_updated_at(self, session_manager):
        """Test that sessions are sorted by updated_at descending."""
        import time

        session1 = session_manager.create_session("First")
        session_manager.save_session(session1)

        time.sleep(0.1)  # Small delay to ensure different timestamps

        session2 = session_manager.create_session("Second")
        session_manager.save_session(session2)

        sessions = session_manager.list_sessions()

        # Most recently updated should be first
        assert sessions[0]["project_name"] == "Second"
        assert sessions[1]["project_name"] == "First"

    def test_delete_session(self, session_manager):
        """Test deleting all session files."""
        session = session_manager.create_session("To Delete")
        session_manager.save_session(session)

        messages_filepath = session_manager.get_messages_filepath(session.session_id)
        prd_filepath = session_manager.get_prd_filepath(session.session_id)
        tdd_filepath = session_manager.get_tdd_filepath(session.session_id)
        
        assert messages_filepath.exists()
        assert prd_filepath.exists()
        assert tdd_filepath.exists()

        result = session_manager.delete_session(session.session_id)

        assert result is True
        assert not messages_filepath.exists()
        assert not prd_filepath.exists()
        assert not tdd_filepath.exists()

    def test_delete_nonexistent_session(self, session_manager):
        """Test deleting a session that doesn't exist."""
        result = session_manager.delete_session("nonexistent")
        assert result is False


class TestSessionFileFormat:
    """Tests for session file format with split files."""

    @pytest.fixture
    def temp_sessions_dir(self):
        """Create a temporary directory for sessions."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield Path(tmpdir)

    @pytest.fixture
    def session_manager(self, temp_sessions_dir):
        """Create a SessionManager with temporary directory."""
        return SessionManager(sessions_dir=temp_sessions_dir)

    def test_messages_file_is_json(self, session_manager):
        """Test that messages file is valid JSON."""
        session = session_manager.create_session("Test")
        filepath = session_manager.save_session(session)

        import json
        messages_data = json.loads(filepath.read_text())
        assert "session_id" in messages_data
        assert "prd_messages" in messages_data
        assert "tdd_messages" in messages_data

    def test_prd_file_is_markdown(self, session_manager):
        """Test that PRD file is markdown."""
        session = session_manager.create_session("Test")
        session_manager.save_session(session)
        
        prd_filepath = session_manager.get_prd_filepath(session.session_id)
        content = prd_filepath.read_text()
        assert "# Test - PRD" in content
        assert "## Executive Summary" in content

    def test_tdd_file_is_markdown(self, session_manager):
        """Test that TDD file is markdown."""
        session = session_manager.create_session("Test")
        session_manager.save_session(session)
        
        tdd_filepath = session_manager.get_tdd_filepath(session.session_id)
        content = tdd_filepath.read_text()
        assert "# Test - TDD" in content
        assert "## Overview" in content

    def test_prd_content_in_file(self, session_manager):
        """Test that PRD content appears in PRD markdown file."""
        session = session_manager.create_session("Test")
        session.prd.executive_summary = "This is the executive summary"
        session_manager.save_session(session)

        prd_filepath = session_manager.get_prd_filepath(session.session_id)
        content = prd_filepath.read_text()
        assert "This is the executive summary" in content

    def test_tdd_content_in_file(self, session_manager):
        """Test that TDD content appears in TDD markdown file."""
        session = session_manager.create_session("Test")
        session.tdd.overview = "Technical overview content"
        session_manager.save_session(session)

        tdd_filepath = session_manager.get_tdd_filepath(session.session_id)
        content = tdd_filepath.read_text()
        assert "Technical overview content" in content
