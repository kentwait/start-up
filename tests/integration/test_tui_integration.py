"""Integration tests for complete TUI workflows."""

import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from startup.app import StartUpApp, WelcomeScreen
from startup.models import (ConversationSession, MessageRole, PRDDocument,
                            SessionStage, TDDDocument)
from startup.screens.prd_screen import PRDScreen
from startup.screens.tdd_screen import TDDScreen
from startup.session import SessionManager

pytestmark = pytest.mark.integration


@pytest.fixture
def temp_sessions_dir():
    """Create a temporary directory for sessions."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def mock_session_manager(temp_sessions_dir):
    """Create a SessionManager with temporary directory."""
    return SessionManager(sessions_dir=temp_sessions_dir)


class TestWelcomeScreenIntegration:
    """Integration tests for welcome screen."""
    
    @pytest.mark.asyncio
    async def test_welcome_screen_shows_on_startup(self):
        """Test that welcome screen is shown on app startup."""
        app = StartUpApp()
        async with app.run_test() as pilot:
            await pilot.pause()
            
            # Welcome screen should be active
            assert isinstance(app.screen, WelcomeScreen)
    
    @pytest.mark.asyncio
    async def test_start_new_session_from_welcome(self, temp_sessions_dir):
        """Test starting a new session from welcome screen."""
        # This test verifies welcome screen button works with real SessionManager
        # Use real manager instead of mocking for integration test
        session_manager = SessionManager(sessions_dir=temp_sessions_dir)
        
        with patch("startup.app.SessionManager", return_value=session_manager):
            with patch("startup.session.SessionManager", return_value=session_manager):
                with patch("startup.screens.prd_screen.PRDBrainstormAgent"):
                    app = StartUpApp()
                    async with app.run_test() as pilot:
                        await pilot.pause()
                        
                        # Enter project name
                        from textual.widgets import Input
                        project_input = app.screen.query_one("#project-name", Input)
                        project_input.value = "Test Project"
                        await pilot.pause()
                        
                        # Click new session button (use action instead of click for reliability)
                        await app.screen.action_new_session()
                        await pilot.pause(0.5)
                        
                        # Should transition to PRD screen
                        assert isinstance(app.screen, PRDScreen)


class TestFullPRDWorkflow:
    """Integration tests for complete PRD workflow."""
    
    @pytest.mark.asyncio
    async def test_complete_prd_conversation_flow(self, mock_session_manager):
        """Test complete PRD conversation from start to finalize."""
        with patch("startup.session.SessionManager", return_value=mock_session_manager):
            # Setup mocks
            mock_agent = MagicMock()
            mock_agent.chat = AsyncMock(return_value=("AI response", "AI reasoning"))
            mock_agent.chat = AsyncMock(return_value=("AI response", "AI reasoning"))

            
            with patch("startup.screens.prd_screen.PRDBrainstormAgent", return_value=mock_agent):
                app = StartUpApp()
                async with app.run_test() as pilot:
                    session = mock_session_manager.create_session("Test Project")
                    
                    # Navigate to PRD screen
                    await app.push_screen(PRDScreen(session))
                    await pilot.pause(0.5)
                    
                    # Verify initial state
                    assert isinstance(app.screen, PRDScreen)
                    chat = app.screen.query_one("#prd-chat")
                    
                    # Simulate user conversation
                    from startup.widgets.chat import ChatWidget
                    for msg in ["What is the problem?", "Who are the users?", "What are the goals?"]:
                        event = ChatWidget.MessageSubmitted(msg)
                        await app.screen.on_chat_widget_message_submitted(event)
                        await pilot.pause()
                    
                    # Should have messages
                    assert len(chat._messages) > 3
                    
                    # Finalize PRD
                    await app.screen.action_finalize_prd()
                    await pilot.pause()
                    
                    # Should have updated session
                    assert session.stage == SessionStage.PRD_FINALIZED
                    assert session.prd.is_finalized is True


class TestFullTDDWorkflow:
    """Integration tests for complete TDD workflow."""
    
    @pytest.mark.asyncio
    async def test_complete_tdd_conversation_flow(self, mock_session_manager):
        """Test complete TDD conversation from start to finalize."""
        with patch("startup.session.SessionManager", return_value=mock_session_manager):
            # Setup mocks
            mock_agent = MagicMock()
            mock_agent.chat = AsyncMock(return_value=("Technical response", "Technical reasoning"))
            mock_agent.chat = AsyncMock(return_value=("Technical response", "Technical reasoning"))

            
            with patch("startup.screens.tdd_screen.TDDBrainstormAgent", return_value=mock_agent):
                app = StartUpApp()
                async with app.run_test() as pilot:
                    session = mock_session_manager.create_session("Test Project")
                    session.stage = SessionStage.PRD_FINALIZED
                    session.prd.problem_statement = "Test problem"
                    
                    # Navigate to TDD screen
                    await app.push_screen(TDDScreen(session))
                    await pilot.pause(0.5)
                    
                    # Verify initial state
                    assert isinstance(app.screen, TDDScreen)
                    chat = app.screen.query_one("#tdd-chat")
                    
                    # Simulate user conversation
                    from startup.widgets.chat import ChatWidget
                    for msg in ["What tech stack?", "How to scale?", "Security concerns?"]:
                        event = ChatWidget.MessageSubmitted(msg)
                        await app.screen.on_chat_widget_message_submitted(event)
                        await pilot.pause()
                    
                    # Should have messages
                    assert len(chat._messages) > 3
                    
                    # Finalize TDD
                    await app.screen.action_finalize_tdd()
                    await pilot.pause()
                    
                    # Should have updated session
                    assert session.stage == SessionStage.TDD_FINALIZED
                    assert session.tdd.is_finalized is True


class TestEndToEndSessionWorkflow:
    """End-to-end tests for complete session workflow."""
    
    @pytest.mark.asyncio
    async def test_complete_session_lifecycle(self, temp_sessions_dir):
        """Test complete session lifecycle from creation to completion."""
        session_manager = SessionManager(sessions_dir=temp_sessions_dir)
        
        with patch("startup.session.SessionManager", return_value=session_manager):
            # Setup mocks
            prd_agent = MagicMock()
            prd_agent.chat = AsyncMock(return_value=("PRD response", None))
            
            tdd_agent = MagicMock()
            tdd_agent.chat = AsyncMock(return_value=("TDD response", None))

            
            with patch("startup.screens.prd_screen.PRDBrainstormAgent", return_value=prd_agent):
                with patch("startup.screens.tdd_screen.TDDBrainstormAgent", return_value=tdd_agent):
                    app = StartUpApp()
                    async with app.run_test() as pilot:
                        # Create session
                        session = session_manager.create_session("E2E Test Project")
                        
                        # PRD Phase
                        await app.push_screen(PRDScreen(session))
                        await pilot.pause(0.5)
                        
                        # Add PRD messages
                        from startup.widgets.chat import ChatWidget
                        prd_event = ChatWidget.MessageSubmitted("Describe problem")
                        await app.screen.on_chat_widget_message_submitted(prd_event)
                        await pilot.pause()
                        
                        # Finalize PRD
                        await app.screen.action_finalize_prd()
                        await pilot.pause()
                        
                        # Should transition to TDD
                        assert isinstance(app.screen, TDDScreen)
                        
                        # Add TDD messages
                        tdd_event = ChatWidget.MessageSubmitted("Tech stack?")
                        await app.screen.on_chat_widget_message_submitted(tdd_event)
                        await pilot.pause()
                        
                        # Finalize TDD
                        await app.screen.action_finalize_tdd()
                        await pilot.pause()
                        
                        # Session should be complete
                        assert session.stage == SessionStage.TDD_FINALIZED
                        assert len(session.prd_messages) > 0
                        assert len(session.tdd_messages) > 0
                        
                        # Session should be saved
                        saved_sessions = session_manager.list_sessions()
                        assert len(saved_sessions) > 0


class TestSessionPersistenceIntegration:
    """Integration tests for session persistence."""
    
    @pytest.mark.asyncio
    async def test_save_and_load_session_with_reasoning(self, temp_sessions_dir):
        """Test saving and loading session with reasoning content."""
        session_manager = SessionManager(sessions_dir=temp_sessions_dir)
        
        # Create session with reasoning
        session = session_manager.create_session("Reasoning Test")
        session.add_prd_message(MessageRole.USER, "Question")
        session.add_prd_message(
            MessageRole.ASSISTANT,
            "Answer",
            reasoning="This is my thinking process"
        )
        
        # Save session
        session_manager.save_session(session)
        
        # Load session
        loaded = session_manager.load_session(session.session_id)
        
        # Verify reasoning was preserved
        assert len(loaded.prd_messages) == 2
        assert loaded.prd_messages[1].reasoning == "This is my thinking process"
    
    @pytest.mark.asyncio
    async def test_load_session_and_continue(self, temp_sessions_dir):
        """Test loading an existing session and continuing work."""
        session_manager = SessionManager(sessions_dir=temp_sessions_dir)
        
        # Create and save initial session
        original = session_manager.create_session("Continue Test")
        original.add_prd_message(MessageRole.USER, "Initial message")
        session_manager.save_session(original)
        
        with patch("startup.screens.prd_screen.PRDBrainstormAgent") as mock_agent_class:
            with patch("startup.session.SessionManager", return_value=session_manager):
                mock_agent = MagicMock()
                mock_agent.chat = AsyncMock(return_value=("New response", None))
                mock_agent_class.return_value = mock_agent
                
                app = StartUpApp()
                async with app.run_test() as pilot:
                    # Load session
                    loaded = session_manager.load_session(original.session_id)
                    
                    # Continue in PRD screen
                    await app.push_screen(PRDScreen(loaded))
                    await pilot.pause(0.5)
                    
                    # Verify existing messages loaded
                    chat = app.screen.query_one("#prd-chat")
                    initial_count = len(chat._messages)
                    assert initial_count >= 1
                    
                    # Add new message directly through handler
                    from startup.widgets.chat import ChatWidget
                    event = ChatWidget.MessageSubmitted("New question")
                    await app.screen.on_chat_widget_message_submitted(event)
                    await pilot.pause(1.0)  # Give time for async processing
                    
                    # Chat widget should have more messages (user + assistant)
                    assert len(chat._messages) > initial_count


class TestErrorRecoveryIntegration:
    """Integration tests for error recovery."""
    
    @pytest.mark.asyncio
    async def test_recover_from_agent_error(self, temp_sessions_dir):
        """Test that app recovers from agent errors."""
        session_manager = SessionManager(sessions_dir=temp_sessions_dir)
        
        mock_agent = MagicMock()
        # First call fails, second succeeds
        mock_agent.chat = AsyncMock(side_effect=[
            Exception("API Error"),
            ("Success response", None)
        ])
        
        with patch("startup.screens.prd_screen.PRDBrainstormAgent", return_value=mock_agent):
            with patch("startup.session.SessionManager", return_value=session_manager):
                app = StartUpApp()
                async with app.run_test() as pilot:
                    session = ConversationSession(session_id="error-test")
                    
                    await app.push_screen(PRDScreen(session))
                    await pilot.pause(0.5)
                    
                    chat = app.screen.query_one("#prd-chat")
                    
                    # First message fails
                    from startup.widgets.chat import ChatWidget
                    event1 = ChatWidget.MessageSubmitted("First try")
                    await app.screen.on_chat_widget_message_submitted(event1)
                    await pilot.pause()
                    
                    # Should have error message
                    assert any("Error" in msg[1] or "⚠️" in msg[1] for msg in chat._messages)
                    
                    # Second message succeeds
                    event2 = ChatWidget.MessageSubmitted("Second try")
                    await app.screen.on_chat_widget_message_submitted(event2)
                    await pilot.pause()
                    
                    # Should have success message
                    last_msg = chat._messages[-1]
                    assert last_msg[1] == "Success response"
    
    @pytest.mark.asyncio
    async def test_input_remains_functional_after_error(self, temp_sessions_dir):
        """Test that input remains functional after errors."""
        session_manager = SessionManager(sessions_dir=temp_sessions_dir)
        
        mock_agent = MagicMock()
        mock_agent.chat = AsyncMock(side_effect=Exception("Error"))
        
        with patch("startup.screens.prd_screen.PRDBrainstormAgent", return_value=mock_agent):
            with patch("startup.session.SessionManager", return_value=session_manager):
                app = StartUpApp()
                async with app.run_test() as pilot:
                    session = ConversationSession(session_id="input-test")
                    
                    await app.push_screen(PRDScreen(session))
                    await pilot.pause(0.5)
                    
                    chat = app.screen.query_one("#prd-chat")
                    
                    # Message fails
                    from startup.widgets.chat import ChatWidget
                    event = ChatWidget.MessageSubmitted("Test")
                    await app.screen.on_chat_widget_message_submitted(event)
                    await pilot.pause()
                    
                    # Input should still be enabled
                    from textual.widgets import TextArea
                    text_area = chat.query_one("#chat-input", TextArea)
                    assert text_area.disabled is False


class TestUIConsistency:
    """Integration tests for UI consistency."""
    
    @pytest.mark.asyncio
    async def test_preview_stays_in_sync_with_session(self, temp_sessions_dir):
        """Test that preview stays in sync with session data."""
        session_manager = SessionManager(sessions_dir=temp_sessions_dir)
        
        mock_agent = MagicMock()
        mock_agent.chat = AsyncMock(return_value=("Response", None))
        
        with patch("startup.screens.prd_screen.PRDBrainstormAgent", return_value=mock_agent):
            with patch("startup.session.SessionManager", return_value=session_manager):
                app = StartUpApp()
                async with app.run_test() as pilot:
                    session = ConversationSession(session_id="sync-test")
                    
                    await app.push_screen(PRDScreen(session))
                    await pilot.pause(0.5)
                    
                    preview = app.screen.query_one("#prd-preview")
                    
                    # Modify session directly
                    session.prd.problem_statement = "New problem"
                    
                    # Update preview
                    app.screen._update_preview()
                    await pilot.pause()
                    
                    # Preview should reflect changes
                    assert "New problem" in preview._content
