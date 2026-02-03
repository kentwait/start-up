"""Integration tests for chat message persistence feature."""

import json
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

import pytest
from textual.app import App

from startup.models import ConversationSession, MessageRole, SessionStage
from startup.screens.prd_screen import PRDScreen
from startup.screens.tdd_screen import TDDScreen
from startup.session import SessionManager
from startup.widgets.chat import ChatWidget

pytestmark = pytest.mark.integration


class TestApp(App):
    """Test application for integration tests."""
    pass


class TestPRDScreenMessageFlow:
    """Integration tests for PRD screen message flow with persistence."""

    @pytest.fixture
    def temp_sessions_dir(self, tmp_path):
        """Create a temporary sessions directory."""
        sessions_dir = tmp_path / "sessions"
        sessions_dir.mkdir()
        return sessions_dir

    @pytest.mark.asyncio
    async def test_prd_initial_greeting_saves_session(self, temp_sessions_dir):
        """Test that initial greeting is saved to session."""
        manager = SessionManager(temp_sessions_dir)
        session = manager.create_session("Test Project")
        
        # Mock the agent to avoid API calls
        with patch("startup.screens.prd_screen.PRDBrainstormAgent") as MockAgent:
            with patch("startup.session.SessionManager") as MockManager:
                mock_manager_instance = Mock()
                MockManager.return_value = mock_manager_instance
                
                app = TestApp()
                async with app.run_test() as pilot:
                    screen = PRDScreen(session)
                    await app.push_screen(screen)
                    await pilot.pause()
                    
                    # Wait for initial greeting
                    await pilot.pause(0.5)
                    
                    # Verify save_session was called
                    assert mock_manager_instance.save_session.called
                    
                    # Verify message was added to session
                    assert len(session.prd_messages) == 1
                    assert session.prd_messages[0].role == MessageRole.ASSISTANT

    @pytest.mark.asyncio
    async def test_prd_message_exchange_saves_session(self, temp_sessions_dir):
        """Test that message exchanges trigger session saves."""
        manager = SessionManager(temp_sessions_dir)
        session = manager.create_session("Test Project")
        
        # Mock the agent
        with patch("startup.screens.prd_screen.PRDBrainstormAgent") as MockAgent:
            mock_agent = Mock()
            mock_agent.chat = AsyncMock(return_value=("AI response", None))
            MockAgent.return_value = mock_agent
            
            with patch("startup.session.SessionManager") as MockManager:
                mock_manager_instance = Mock()
                MockManager.return_value = mock_manager_instance
                
                app = TestApp()
                async with app.run_test() as pilot:
                    screen = PRDScreen(session)
                    await app.push_screen(screen)
                    await pilot.pause()
                    
                    # Skip initial greeting and reset mock
                    session.prd_messages.clear()
                    mock_manager_instance.save_session.reset_mock()
                    
                    # Directly call the message handler (simpler than triggering event)
                    event = ChatWidget.MessageSubmitted("User question")
                    await screen.on_chat_widget_message_submitted(event)
                    
                    await pilot.pause(0.5)
                    
                    # Verify save was called after message exchange
                    assert mock_manager_instance.save_session.called

    @pytest.mark.asyncio
    async def test_prd_load_existing_messages(self, temp_sessions_dir):
        """Test loading a session with existing PRD messages."""
        manager = SessionManager(temp_sessions_dir)
        session = manager.create_session("Test Project")
        session.add_prd_message(MessageRole.USER, "Previous question")
        session.add_prd_message(MessageRole.ASSISTANT, "Previous answer")
        manager.save_session(session)
        
        # Load session and create screen
        loaded_session = manager.load_session(session.session_id)
        
        with patch("startup.screens.prd_screen.PRDBrainstormAgent"):
            app = TestApp()
            async with app.run_test() as pilot:
                screen = PRDScreen(loaded_session)
                await app.push_screen(screen)
                await pilot.pause()
                
                # Verify messages are loaded in chat widget
                chat = screen.query_one("#prd-chat", ChatWidget)
                assert len(chat._messages) >= 2
                
                # Verify session has messages
                assert len(loaded_session.prd_messages) == 2


class TestTDDScreenMessageFlow:
    """Integration tests for TDD screen message flow with persistence."""

    @pytest.fixture
    def temp_sessions_dir(self, tmp_path):
        """Create a temporary sessions directory."""
        sessions_dir = tmp_path / "sessions"
        sessions_dir.mkdir()
        return sessions_dir

    @pytest.mark.asyncio
    async def test_tdd_initial_greeting_saves_session(self, temp_sessions_dir):
        """Test that TDD initial greeting is saved to session."""
        manager = SessionManager(temp_sessions_dir)
        session = manager.create_session("Test Project")
        session.stage = SessionStage.TDD_BRAINSTORM
        
        with patch("startup.screens.tdd_screen.TDDBrainstormAgent") as MockAgent:
            with patch("startup.session.SessionManager") as MockManager:
                mock_manager_instance = Mock()
                MockManager.return_value = mock_manager_instance
                
                app = TestApp()
                async with app.run_test() as pilot:
                    screen = TDDScreen(session)
                    await app.push_screen(screen)
                    await pilot.pause()
                    
                    # Wait for initial greeting
                    await pilot.pause(0.5)
                    
                    # Verify save_session was called
                    assert mock_manager_instance.save_session.called
                    
                    # Verify message was added to session
                    assert len(session.tdd_messages) == 1

    @pytest.mark.asyncio
    async def test_tdd_load_existing_messages(self, temp_sessions_dir):
        """Test loading a session with existing TDD messages."""
        manager = SessionManager(temp_sessions_dir)
        session = manager.create_session("Test Project")
        session.stage = SessionStage.TDD_BRAINSTORM
        session.add_tdd_message(MessageRole.ASSISTANT, "Let's discuss architecture")
        session.add_tdd_message(MessageRole.USER, "What about the database?")
        manager.save_session(session)
        
        # Load session and create screen
        loaded_session = manager.load_session(session.session_id)
        
        with patch("startup.screens.tdd_screen.TDDBrainstormAgent"):
            app = TestApp()
            async with app.run_test() as pilot:
                screen = TDDScreen(loaded_session)
                await app.push_screen(screen)
                await pilot.pause()
                
                # Verify messages are loaded in chat widget
                chat = screen.query_one("#tdd-chat", ChatWidget)
                assert len(chat._messages) >= 2
                
                # Verify session has messages
                assert len(loaded_session.tdd_messages) == 2


class TestFullSessionLifecycle:
    """Integration tests for full session lifecycle with messages."""

    @pytest.fixture
    def temp_sessions_dir(self, tmp_path):
        """Create a temporary sessions directory."""
        sessions_dir = tmp_path / "sessions"
        sessions_dir.mkdir()
        return sessions_dir

    def test_complete_prd_to_tdd_workflow(self, temp_sessions_dir):
        """Test complete workflow from PRD to TDD with message persistence."""
        manager = SessionManager(temp_sessions_dir)
        
        # Create new session
        session = manager.create_session("Full Workflow Test")
        
        # PRD Phase: Add messages
        session.add_prd_message(MessageRole.ASSISTANT, "Welcome to PRD")
        session.add_prd_message(MessageRole.USER, "I want to build X")
        session.add_prd_message(MessageRole.ASSISTANT, "Great idea! Tell me more")
        session.add_prd_message(MessageRole.USER, "More details here")
        
        # Save after PRD
        session.stage = SessionStage.PRD_FINALIZED
        manager.save_session(session)
        
        # Load and move to TDD
        loaded = manager.load_session(session.session_id)
        assert len(loaded.prd_messages) == 4
        
        # TDD Phase: Add messages
        loaded.stage = SessionStage.TDD_BRAINSTORM
        loaded.add_tdd_message(MessageRole.ASSISTANT, "Let's design the system")
        loaded.add_tdd_message(MessageRole.USER, "I prefer Python")
        loaded.add_tdd_message(MessageRole.ASSISTANT, "Good choice")
        
        # Save after TDD
        loaded.stage = SessionStage.TDD_FINALIZED
        manager.save_session(loaded)
        
        # Final load and verify
        final = manager.load_session(session.session_id)
        assert len(final.prd_messages) == 4
        assert len(final.tdd_messages) == 3
        assert final.stage == SessionStage.TDD_FINALIZED

    def test_resume_interrupted_session(self, temp_sessions_dir):
        """Test resuming a session that was interrupted mid-conversation."""
        manager = SessionManager(temp_sessions_dir)
        
        # Start session and add some messages
        session = manager.create_session("Interrupted Session")
        session.add_prd_message(MessageRole.ASSISTANT, "Hello")
        session.add_prd_message(MessageRole.USER, "Hi there")
        manager.save_session(session)
        
        # Simulate interruption and resume
        resumed = manager.load_session(session.session_id)
        
        # Continue conversation
        resumed.add_prd_message(MessageRole.ASSISTANT, "Continuing...")
        resumed.add_prd_message(MessageRole.USER, "Yes, let's continue")
        manager.save_session(resumed)
        
        # Verify all messages are preserved
        final = manager.load_session(session.session_id)
        assert len(final.prd_messages) == 4
        assert final.prd_messages[0].content == "Hello"
        assert final.prd_messages[-1].content == "Yes, let's continue"

    def test_multiple_save_load_cycles(self, temp_sessions_dir):
        """Test multiple save/load cycles maintain data integrity."""
        manager = SessionManager(temp_sessions_dir)
        session = manager.create_session("Multi-Cycle Test")
        
        # Cycle 1
        session.add_prd_message(MessageRole.USER, "Message 1")
        manager.save_session(session)
        loaded1 = manager.load_session(session.session_id)
        
        # Cycle 2
        loaded1.add_prd_message(MessageRole.ASSISTANT, "Message 2")
        manager.save_session(loaded1)
        loaded2 = manager.load_session(session.session_id)
        
        # Cycle 3
        loaded2.add_tdd_message(MessageRole.USER, "TDD Message 1")
        manager.save_session(loaded2)
        loaded3 = manager.load_session(session.session_id)
        
        # Verify all messages intact
        assert len(loaded3.prd_messages) == 2
        assert len(loaded3.tdd_messages) == 1
        assert loaded3.prd_messages[0].content == "Message 1"
        assert loaded3.prd_messages[1].content == "Message 2"
        assert loaded3.tdd_messages[0].content == "TDD Message 1"


class TestMessagePersistenceErrorHandling:
    """Integration tests for error handling in message persistence."""

    @pytest.fixture
    def temp_sessions_dir(self, tmp_path):
        """Create a temporary sessions directory."""
        sessions_dir = tmp_path / "sessions"
        sessions_dir.mkdir()
        return sessions_dir

    def test_corrupted_session_file_handling(self, temp_sessions_dir):
        """Test handling of corrupted session files."""
        manager = SessionManager(temp_sessions_dir)
        
        # Create a corrupted session file (invalid JSON)
        corrupted_file = temp_sessions_dir / "corrupted_session.msg.json"
        corrupted_file.write_text("This is not valid JSON data")
        
        # Should raise an error when trying to load
        with pytest.raises((ValueError, json.JSONDecodeError)):
            manager.load_session("corrupted_session")

    def test_missing_session_file_handling(self, temp_sessions_dir):
        """Test handling of missing session files."""
        manager = SessionManager(temp_sessions_dir)
        
        # Should raise FileNotFoundError
        with pytest.raises(FileNotFoundError):
            manager.load_session("non_existent_session")

    def test_save_with_invalid_directory(self):
        """Test saving when directory doesn't exist (should create it)."""
        import shutil
        import tempfile
        
        temp_dir = Path(tempfile.mkdtemp())
        try:
            sessions_dir = temp_dir / "deep" / "nested" / "sessions"
            manager = SessionManager(sessions_dir)
            
            session = manager.create_session("Test")
            filepath = manager.save_session(session)
            
            assert filepath.exists()
            assert filepath.parent == sessions_dir
        finally:
            shutil.rmtree(temp_dir)


class TestConcurrentSessionAccess:
    """Integration tests for concurrent session access scenarios."""

    @pytest.fixture
    def temp_sessions_dir(self, tmp_path):
        """Create a temporary sessions directory."""
        sessions_dir = tmp_path / "sessions"
        sessions_dir.mkdir()
        return sessions_dir

    def test_multiple_sessions_same_manager(self, temp_sessions_dir):
        """Test managing multiple sessions with same manager."""
        manager = SessionManager(temp_sessions_dir)
        
        # Create multiple sessions
        session1 = manager.create_session("Project 1")
        session2 = manager.create_session("Project 2")
        session3 = manager.create_session("Project 3")
        
        # Add different messages to each
        session1.add_prd_message(MessageRole.USER, "Session 1 message")
        session2.add_prd_message(MessageRole.USER, "Session 2 message")
        session3.add_prd_message(MessageRole.USER, "Session 3 message")
        
        # Save all
        manager.save_session(session1)
        manager.save_session(session2)
        manager.save_session(session3)
        
        # Load and verify each is independent
        loaded1 = manager.load_session(session1.session_id)
        loaded2 = manager.load_session(session2.session_id)
        loaded3 = manager.load_session(session3.session_id)
        
        assert loaded1.prd_messages[0].content == "Session 1 message"
        assert loaded2.prd_messages[0].content == "Session 2 message"
        assert loaded3.prd_messages[0].content == "Session 3 message"


class TestMessagePersistencePerformance:
    """Integration tests for performance characteristics."""

    @pytest.fixture
    def temp_sessions_dir(self, tmp_path):
        """Create a temporary sessions directory."""
        sessions_dir = tmp_path / "sessions"
        sessions_dir.mkdir()
        return sessions_dir

    def test_large_conversation_handling(self, temp_sessions_dir):
        """Test handling sessions with many messages."""
        manager = SessionManager(temp_sessions_dir)
        session = manager.create_session("Large Conversation")
        
        # Add 100 messages (simulating a long conversation)
        for i in range(50):
            session.add_prd_message(MessageRole.USER, f"User message {i}")
            session.add_prd_message(MessageRole.ASSISTANT, f"AI response {i}")
        
        # Save and load
        manager.save_session(session)
        loaded = manager.load_session(session.session_id)
        
        # Verify all messages preserved
        assert len(loaded.prd_messages) == 100
        assert loaded.prd_messages[0].content == "User message 0"
        assert loaded.prd_messages[-1].content == "AI response 49"

    def test_messages_with_large_content(self, temp_sessions_dir):
        """Test handling messages with large content."""
        manager = SessionManager(temp_sessions_dir)
        session = manager.create_session("Large Content")
        
        # Create a large message (10KB)
        large_content = "A" * 10000
        session.add_prd_message(MessageRole.USER, large_content)
        
        # Save and load
        manager.save_session(session)
        loaded = manager.load_session(session.session_id)
        
        # Verify content preserved
        assert len(loaded.prd_messages[0].content) == 10000
        assert loaded.prd_messages[0].content == large_content


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
