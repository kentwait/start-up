"""Unit tests for chat message persistence functionality."""

import json
from datetime import datetime
from pathlib import Path
from unittest.mock import Mock, patch

import pytest

from startup.models import (ConversationMessage, ConversationSession,
                            MessageRole, PRDDocument, SessionStage,
                            TDDDocument)
from startup.session import SessionManager

pytestmark = pytest.mark.unit


class TestConversationMessage:
    """Unit tests for ConversationMessage model."""

    def test_create_message_with_defaults(self):
        """Test creating a message with default values."""
        msg = ConversationMessage(role=MessageRole.USER, content="Hello")
        
        assert msg.role == MessageRole.USER
        assert msg.content == "Hello"
        assert msg.reasoning is None
        assert isinstance(msg.timestamp, datetime)

    def test_create_message_with_reasoning(self):
        """Test creating a message with reasoning."""
        msg = ConversationMessage(
            role=MessageRole.ASSISTANT,
            content="Response",
            reasoning="Let me think..."
        )
        
        assert msg.role == MessageRole.ASSISTANT
        assert msg.content == "Response"
        assert msg.reasoning == "Let me think..."

    def test_message_serialization(self):
        """Test that messages can be serialized to JSON."""
        msg = ConversationMessage(
            role=MessageRole.USER,
            content="Test message",
            reasoning=None
        )
        
        json_str = msg.model_dump_json()
        data = json.loads(json_str)
        
        assert data["role"] == "user"
        assert data["content"] == "Test message"
        assert "timestamp" in data

    def test_message_deserialization(self):
        """Test that messages can be deserialized from JSON."""
        data = {
            "role": "assistant",
            "content": "AI response",
            "reasoning": "Thinking process",
            "timestamp": "2026-02-03T10:00:00"
        }
        
        msg = ConversationMessage.model_validate(data)
        
        assert msg.role == MessageRole.ASSISTANT
        assert msg.content == "AI response"
        assert msg.reasoning == "Thinking process"


class TestConversationSessionMessages:
    """Unit tests for message operations in ConversationSession."""

    def test_add_prd_message(self):
        """Test adding a PRD message to session."""
        session = ConversationSession(session_id="test-123")
        initial_update = session.updated_at
        
        session.add_prd_message(MessageRole.USER, "Test content")
        
        assert len(session.prd_messages) == 1
        assert session.prd_messages[0].role == MessageRole.USER
        assert session.prd_messages[0].content == "Test content"
        assert session.prd_messages[0].reasoning is None
        assert session.updated_at > initial_update

    def test_add_prd_message_with_reasoning(self):
        """Test adding a PRD message with reasoning."""
        session = ConversationSession(session_id="test-123")
        
        session.add_prd_message(
            MessageRole.ASSISTANT,
            "Response",
            reasoning="Thought process"
        )
        
        assert len(session.prd_messages) == 1
        assert session.prd_messages[0].reasoning == "Thought process"

    def test_add_tdd_message(self):
        """Test adding a TDD message to session."""
        session = ConversationSession(session_id="test-123")
        
        session.add_tdd_message(MessageRole.USER, "Technical question")
        
        assert len(session.tdd_messages) == 1
        assert session.tdd_messages[0].role == MessageRole.USER
        assert session.tdd_messages[0].content == "Technical question"

    def test_multiple_messages_maintain_order(self):
        """Test that messages maintain insertion order."""
        session = ConversationSession(session_id="test-123")
        
        session.add_prd_message(MessageRole.USER, "Message 1")
        session.add_prd_message(MessageRole.ASSISTANT, "Message 2")
        session.add_prd_message(MessageRole.USER, "Message 3")
        
        assert len(session.prd_messages) == 3
        assert session.prd_messages[0].content == "Message 1"
        assert session.prd_messages[1].content == "Message 2"
        assert session.prd_messages[2].content == "Message 3"

    def test_prd_and_tdd_messages_separate(self):
        """Test that PRD and TDD messages are stored separately."""
        session = ConversationSession(session_id="test-123")
        
        session.add_prd_message(MessageRole.USER, "PRD message")
        session.add_tdd_message(MessageRole.USER, "TDD message")
        
        assert len(session.prd_messages) == 1
        assert len(session.tdd_messages) == 1
        assert session.prd_messages[0].content == "PRD message"
        assert session.tdd_messages[0].content == "TDD message"


class TestSessionManagerMessagePersistence:
    """Unit tests for SessionManager message persistence."""

    @pytest.fixture
    def temp_sessions_dir(self, tmp_path):
        """Create a temporary sessions directory."""
        sessions_dir = tmp_path / "sessions"
        sessions_dir.mkdir()
        return sessions_dir

    @pytest.fixture
    def session_manager(self, temp_sessions_dir):
        """Create a SessionManager with temp directory."""
        return SessionManager(temp_sessions_dir)

    def test_save_session_with_messages(self, session_manager):
        """Test saving a session with messages."""
        session = session_manager.create_session("Test Project")
        session.add_prd_message(MessageRole.USER, "User message")
        session.add_prd_message(MessageRole.ASSISTANT, "AI response")
        
        filepath = session_manager.save_session(session)
        
        assert filepath.exists()
        content = filepath.read_text()
        assert "User message" in content
        assert "AI response" in content

    def test_load_session_with_messages(self, session_manager):
        """Test loading a session with messages."""
        # Create and save session
        session = session_manager.create_session("Test Project")
        session.add_prd_message(MessageRole.USER, "Test message")
        session.add_tdd_message(MessageRole.ASSISTANT, "TDD response")
        session_manager.save_session(session)
        
        # Load session
        loaded = session_manager.load_session(session.session_id)
        
        assert len(loaded.prd_messages) == 1
        assert len(loaded.tdd_messages) == 1
        assert loaded.prd_messages[0].content == "Test message"
        assert loaded.tdd_messages[0].content == "TDD response"

    def test_save_empty_message_lists(self, session_manager):
        """Test saving a session with no messages."""
        session = session_manager.create_session("Empty Project")
        
        filepath = session_manager.save_session(session)
        loaded = session_manager.load_session(session.session_id)
        
        assert loaded.prd_messages == []
        assert loaded.tdd_messages == []

    def test_message_timestamps_preserved(self, session_manager):
        """Test that message timestamps are preserved during save/load."""
        session = session_manager.create_session("Timestamp Test")
        original_time = datetime(2026, 2, 3, 12, 30, 45)
        
        # Manually create message with specific timestamp
        msg = ConversationMessage(
            role=MessageRole.USER,
            content="Timestamped message",
            timestamp=original_time
        )
        session.prd_messages.append(msg)
        
        session_manager.save_session(session)
        loaded = session_manager.load_session(session.session_id)
        
        assert len(loaded.prd_messages) == 1
        # Timestamps should be close (may have minor serialization differences)
        assert loaded.prd_messages[0].timestamp.replace(microsecond=0) == \
               original_time.replace(microsecond=0)

    def test_message_reasoning_preserved(self, session_manager):
        """Test that message reasoning is preserved during save/load."""
        session = session_manager.create_session("Reasoning Test")
        session.add_prd_message(
            MessageRole.ASSISTANT,
            "Response content",
            reasoning="Detailed thinking process here"
        )
        
        session_manager.save_session(session)
        loaded = session_manager.load_session(session.session_id)
        
        assert loaded.prd_messages[0].reasoning == "Detailed thinking process here"


class TestChatHistoryMarkdown:
    """Unit tests for message JSON formatting."""

    @pytest.fixture
    def temp_sessions_dir(self, tmp_path):
        """Create a temporary sessions directory."""
        sessions_dir = tmp_path / "sessions"
        sessions_dir.mkdir()
        return sessions_dir

    @pytest.fixture
    def session_manager(self, temp_sessions_dir):
        """Create a SessionManager with temp directory."""
        return SessionManager(temp_sessions_dir)

    def test_chat_history_section_exists(self, session_manager):
        """Test that messages are saved in JSON file."""
        session = session_manager.create_session("Test")
        session.add_prd_message(MessageRole.USER, "Hello")
        
        filepath = session_manager.save_session(session)
        
        # Verify it's a JSON file
        import json
        messages_data = json.loads(filepath.read_text())
        
        assert "prd_messages" in messages_data
        assert "tdd_messages" in messages_data

    def test_message_formatting_in_markdown(self, session_manager):
        """Test that messages are structured correctly in JSON."""
        session = session_manager.create_session("Test")
        session.add_prd_message(MessageRole.USER, "User question")
        session.add_prd_message(MessageRole.ASSISTANT, "AI answer")
        
        filepath = session_manager.save_session(session)
        
        import json
        messages_data = json.loads(filepath.read_text())
        
        assert len(messages_data["prd_messages"]) == 2
        assert messages_data["prd_messages"][0]["role"] == "user"
        assert messages_data["prd_messages"][0]["content"] == "User question"
        assert messages_data["prd_messages"][1]["role"] == "assistant"
        assert messages_data["prd_messages"][1]["content"] == "AI answer"

    def test_reasoning_formatting_in_markdown(self, session_manager):
        """Test that reasoning is stored correctly in JSON."""
        session = session_manager.create_session("Test")
        session.add_prd_message(
            MessageRole.ASSISTANT,
            "Final response",
            reasoning="My thinking process"
        )
        
        filepath = session_manager.save_session(session)
        
        import json
        messages_data = json.loads(filepath.read_text())
        
        assert messages_data["prd_messages"][0]["reasoning"] == "My thinking process"
        assert messages_data["prd_messages"][0]["content"] == "Final response"

    def test_empty_conversation_shows_placeholder(self, session_manager):
        """Test that empty conversations have empty arrays."""
        session = session_manager.create_session("Empty Test")
        
        filepath = session_manager.save_session(session)
        
        import json
        messages_data = json.loads(filepath.read_text())
        
        # Should have empty message arrays
        assert messages_data["prd_messages"] == []
        assert messages_data["tdd_messages"] == []

    def test_timestamp_formatting_in_markdown(self, session_manager):
        """Test that timestamps are stored as ISO format in JSON."""
        session = session_manager.create_session("Timestamp Test")
        session.add_prd_message(MessageRole.USER, "Test")
        
        filepath = session_manager.save_session(session)
        
        import json
        messages_data = json.loads(filepath.read_text())
        
        # Should contain an ISO format timestamp
        timestamp = messages_data["prd_messages"][0]["timestamp"]
        # Verify it's in ISO format (can be parsed)
        from datetime import datetime
        datetime.fromisoformat(timestamp)  # Will raise if not valid ISO format


class TestMessageEdgeCases:
    """Unit tests for edge cases in message handling."""

    def test_very_long_message_content(self):
        """Test handling of very long message content."""
        long_content = "A" * 10000
        msg = ConversationMessage(
            role=MessageRole.USER,
            content=long_content
        )
        
        assert len(msg.content) == 10000
        
        # Test serialization
        json_str = msg.model_dump_json()
        loaded = ConversationMessage.model_validate_json(json_str)
        assert loaded.content == long_content

    def test_message_with_special_characters(self):
        """Test handling of special characters in messages."""
        special_content = "Test with émojis 🎉 and spëcial çhars"
        msg = ConversationMessage(
            role=MessageRole.USER,
            content=special_content
        )
        
        json_str = msg.model_dump_json()
        loaded = ConversationMessage.model_validate_json(json_str)
        assert loaded.content == special_content

    def test_message_with_markdown_content(self):
        """Test handling of markdown in message content."""
        markdown_content = "# Header\n\n**Bold** and *italic*\n\n```python\ncode_here()\n```"
        msg = ConversationMessage(
            role=MessageRole.ASSISTANT,
            content=markdown_content
        )
        
        assert msg.content == markdown_content

    def test_message_with_newlines_and_whitespace(self):
        """Test handling of newlines and whitespace."""
        content_with_whitespace = "Line 1\n\nLine 2\n   Indented\n\nLine 3"
        msg = ConversationMessage(
            role=MessageRole.USER,
            content=content_with_whitespace
        )
        
        json_str = msg.model_dump_json()
        loaded = ConversationMessage.model_validate_json(json_str)
        assert loaded.content == content_with_whitespace

    def test_empty_message_content(self):
        """Test handling of empty message content."""
        msg = ConversationMessage(
            role=MessageRole.USER,
            content=""
        )
        
        assert msg.content == ""
        json_str = msg.model_dump_json()
        loaded = ConversationMessage.model_validate_json(json_str)
        assert loaded.content == ""


class TestSessionStageTransitions:
    """Unit tests for session stage transitions with messages."""

    def test_messages_persist_across_stage_changes(self):
        """Test that messages persist when stage changes."""
        session = ConversationSession(session_id="test-123")
        session.add_prd_message(MessageRole.USER, "PRD question")
        
        # Change stage
        session.stage = SessionStage.TDD_BRAINSTORM
        
        # PRD messages should still be there
        assert len(session.prd_messages) == 1
        assert session.prd_messages[0].content == "PRD question"

    def test_separate_message_lists_for_each_stage(self):
        """Test that each stage has its own message list."""
        session = ConversationSession(session_id="test-123")
        
        # Add PRD messages
        session.stage = SessionStage.PRD_BRAINSTORM
        session.add_prd_message(MessageRole.USER, "PRD msg 1")
        session.add_prd_message(MessageRole.ASSISTANT, "PRD msg 2")
        
        # Move to TDD and add messages
        session.stage = SessionStage.TDD_BRAINSTORM
        session.add_tdd_message(MessageRole.USER, "TDD msg 1")
        
        # Both lists should be independent
        assert len(session.prd_messages) == 2
        assert len(session.tdd_messages) == 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
