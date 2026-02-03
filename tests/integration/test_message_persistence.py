"""Test chat message persistence in sessions."""

from datetime import datetime
from pathlib import Path

import pytest

from startup.models import ConversationSession, MessageRole
from startup.session import SessionManager


@pytest.fixture
def temp_sessions_dir(tmp_path):
    """Create a temporary sessions directory that's automatically cleaned up."""
    sessions_dir = tmp_path / "sessions"
    sessions_dir.mkdir()
    return sessions_dir


def test_prd_messages_persist(temp_sessions_dir):
    """Test that PRD chat messages are saved and loaded correctly."""
    manager = SessionManager(temp_sessions_dir)
    
    # Create a new session
    session = manager.create_session("Test Message Persistence")
    
    # Add some PRD messages
    session.add_prd_message(MessageRole.USER, "What is the best approach?")
    session.add_prd_message(
        MessageRole.ASSISTANT, 
        "The best approach would be...",
        reasoning="Let me think about this carefully..."
    )
    session.add_prd_message(MessageRole.USER, "Can you elaborate?")
    
    # Save the session
    manager.save_session(session)
    
    # Load the session back
    loaded_session = manager.load_session(session.session_id)
    
    # Verify messages are preserved
    assert len(loaded_session.prd_messages) == 3
    assert loaded_session.prd_messages[0].role == MessageRole.USER
    assert loaded_session.prd_messages[0].content == "What is the best approach?"
    assert loaded_session.prd_messages[1].role == MessageRole.ASSISTANT
    assert loaded_session.prd_messages[1].content == "The best approach would be..."
    assert loaded_session.prd_messages[1].reasoning == "Let me think about this carefully..."
    assert loaded_session.prd_messages[2].role == MessageRole.USER
    assert loaded_session.prd_messages[2].content == "Can you elaborate?"


def test_tdd_messages_persist(temp_sessions_dir):
    """Test that TDD chat messages are saved and loaded correctly."""
    manager = SessionManager(temp_sessions_dir)
    
    # Create a new session
    session = manager.create_session("Test TDD Messages")
    
    # Add some TDD messages
    session.add_tdd_message(MessageRole.ASSISTANT, "Let's discuss the architecture...")
    session.add_tdd_message(MessageRole.USER, "What database should we use?")
    session.add_tdd_message(MessageRole.ASSISTANT, "I recommend PostgreSQL because...")
    
    # Save the session
    manager.save_session(session)
    
    # Load the session back
    loaded_session = manager.load_session(session.session_id)
    
    # Verify messages are preserved
    assert len(loaded_session.tdd_messages) == 3
    assert loaded_session.tdd_messages[0].role == MessageRole.ASSISTANT
    assert loaded_session.tdd_messages[1].role == MessageRole.USER
    assert loaded_session.tdd_messages[2].role == MessageRole.ASSISTANT


def test_chat_history_in_markdown(temp_sessions_dir):
    """Test that messages are saved in JSON file."""
    manager = SessionManager(temp_sessions_dir)
    
    # Create a session with messages
    session = manager.create_session("Test Markdown Chat")
    session.add_prd_message(MessageRole.USER, "Hello AI")
    session.add_prd_message(MessageRole.ASSISTANT, "Hello! How can I help?")
    
    # Save the session
    filepath = manager.save_session(session)
    
    # Verify it's a JSON file
    assert filepath.suffix == ".json"
    assert filepath.name.endswith(".msg.json")
    
    # Read the JSON file
    import json
    messages_data = json.loads(filepath.read_text())
    
    # Verify messages are in JSON
    assert "prd_messages" in messages_data
    assert "tdd_messages" in messages_data
    assert len(messages_data["prd_messages"]) == 2
    assert messages_data["prd_messages"][0]["content"] == "Hello AI"
    assert messages_data["prd_messages"][1]["content"] == "Hello! How can I help?"


def test_resume_session_with_messages(temp_sessions_dir):
    """Test that a session can be resumed with all messages intact."""
    manager = SessionManager(temp_sessions_dir)
    
    # Create and populate a session
    session = manager.create_session("Resume Test")
    session.add_prd_message(MessageRole.USER, "First message")
    session.add_prd_message(MessageRole.ASSISTANT, "First response")
    manager.save_session(session)
    
    # "Resume" by loading the session
    resumed_session = manager.load_session(session.session_id)
    
    # Add more messages
    resumed_session.add_prd_message(MessageRole.USER, "Second message")
    resumed_session.add_prd_message(MessageRole.ASSISTANT, "Second response")
    manager.save_session(resumed_session)
    
    # Load again and verify all messages are there
    final_session = manager.load_session(session.session_id)
    assert len(final_session.prd_messages) == 4
    assert final_session.prd_messages[0].content == "First message"
    assert final_session.prd_messages[1].content == "First response"
    assert final_session.prd_messages[2].content == "Second message"
    assert final_session.prd_messages[3].content == "Second response"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
