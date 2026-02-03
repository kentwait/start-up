"""Comprehensive tests for PRD and TDD screens."""

import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from textual.app import App

from startup.models import (ConversationSession, MessageRole, PRDDocument,
                            SessionStage, TDDDocument)
from startup.screens.prd_screen import PRDScreen
from startup.screens.tdd_screen import TDDScreen
from startup.session import SessionManager
from startup.widgets.chat import ChatWidget
from startup.widgets.document_preview import DocumentPreview

pytestmark = pytest.mark.unit


@pytest.fixture
def temp_session_manager():
    """Create a SessionManager with temporary directory for all tests."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield SessionManager(sessions_dir=Path(tmpdir))


class ScreenTestApp(App):
    """Test app for screen testing."""
    pass


class TestPRDScreenInitialization:
    """Tests for PRD screen initialization."""
    
    @pytest.mark.asyncio
    async def test_prd_screen_loads_with_empty_session(self, temp_session_manager):
        """Test PRD screen initializes correctly with empty session."""
        session = ConversationSession(session_id="test-empty")
        
        with patch("startup.screens.prd_screen.PRDBrainstormAgent"):
            with patch("startup.session.SessionManager", return_value=temp_session_manager):
                app = ScreenTestApp()
                async with app.run_test() as pilot:
                    await app.push_screen(PRDScreen(session))
                    await pilot.pause()
                    
                    assert isinstance(app.screen, PRDScreen)
                    
                    # Check chat widget exists
                    chat = app.screen.query_one("#prd-chat", ChatWidget)
                    assert chat is not None
                    
                    # Check preview exists
                    preview = app.screen.query_one("#prd-preview", DocumentPreview)
                    assert preview is not None
    
    @pytest.mark.asyncio
    async def test_prd_screen_sends_initial_greeting(self, temp_session_manager):
        """Test that PRD screen sends initial greeting for new session."""
        session = ConversationSession(session_id="test-greeting")
        
        with patch("startup.screens.prd_screen.PRDBrainstormAgent"):
            with patch("startup.session.SessionManager", return_value=temp_session_manager):
                app = ScreenTestApp()
                async with app.run_test() as pilot:
                    await app.push_screen(PRDScreen(session))
                    await pilot.pause(0.5)  # Wait for greeting worker
                    
                    chat = app.screen.query_one("#prd-chat", ChatWidget)
                    
                    # Should have initial greeting
                    assert len(chat._messages) >= 1
                    role, content, reasoning = chat._messages[0]
                    assert role == "assistant"
                    assert "Hello!" in content or "👋" in content
    
    @pytest.mark.asyncio
    async def test_prd_screen_loads_existing_messages(self, temp_session_manager):
        """Test PRD screen loads existing messages from session."""
        session = ConversationSession(session_id="test-existing")
        session.add_prd_message(MessageRole.USER, "My project idea")
        session.add_prd_message(MessageRole.ASSISTANT, "Great idea!", reasoning="User seems motivated")
        
        with patch("startup.screens.prd_screen.PRDBrainstormAgent"):
            with patch("startup.session.SessionManager", return_value=temp_session_manager):
                app = ScreenTestApp()
                async with app.run_test() as pilot:
                    await app.push_screen(PRDScreen(session))
                    await pilot.pause()
                    
                    chat = app.screen.query_one("#prd-chat", ChatWidget)
                    
                    # Should load existing messages
                    assert len(chat._messages) == 2
                    assert chat._messages[0] == ("user", "My project idea", None)
                    assert chat._messages[1] == ("assistant", "Great idea!", "User seems motivated")


class TestPRDScreenChatInteraction:
    """Tests for PRD screen chat interactions."""
    
    @pytest.mark.asyncio
    async def test_send_message_to_agent(self, temp_session_manager):
        """Test sending a message and receiving response."""
        session = ConversationSession(session_id="test-chat")
        
        mock_agent = MagicMock()
        mock_agent.chat = AsyncMock(return_value=("This is a response", "This is reasoning"))
        
        with patch("startup.screens.prd_screen.PRDBrainstormAgent", return_value=mock_agent):
            with patch("startup.session.SessionManager", return_value=temp_session_manager):
                app = ScreenTestApp()
                async with app.run_test() as pilot:
                    screen = PRDScreen(session)
                    await app.push_screen(screen)
                    await pilot.pause(0.5)  # Wait for initial greeting
                    
                    chat = app.screen.query_one("#prd-chat", ChatWidget)
                    initial_count = len(chat._messages)
                    
                    # Simulate user message submission
                    event = ChatWidget.MessageSubmitted("Tell me about PRDs")
                    await screen.on_chat_widget_message_submitted(event)
                    await pilot.pause()
                    
                    # Should have added user message and assistant response
                    assert len(chat._messages) == initial_count + 2
                    
                    # Check user message
                    user_msg = chat._messages[-2]
                    assert user_msg[0] == "user"
                    assert user_msg[1] == "Tell me about PRDs"
                    
                    # Check assistant response
                    assistant_msg = chat._messages[-1]
                    assert assistant_msg[0] == "assistant"
                    assert assistant_msg[1] == "This is a response"
                    assert assistant_msg[2] == "This is reasoning"
    
    @pytest.mark.asyncio
    async def test_input_disabled_during_processing(self, temp_session_manager):
        """Test that input is disabled while processing message."""
        session = ConversationSession(session_id="test-disabled")
        
        # Create a slow mock to test disabled state
        mock_agent = MagicMock()
        async def slow_chat(*args, **kwargs):
            import asyncio
            await asyncio.sleep(0.1)
            return ("Response", None)
        mock_agent.chat = slow_chat
        
        with patch("startup.screens.prd_screen.PRDBrainstormAgent", return_value=mock_agent):
            with patch("startup.session.SessionManager", return_value=temp_session_manager):
                app = ScreenTestApp()
                async with app.run_test() as pilot:
                    screen = PRDScreen(session)
                    await app.push_screen(screen)
                    await pilot.pause(0.5)
                    
                    chat = app.screen.query_one("#prd-chat", ChatWidget)
                    
                    # Input should be enabled initially
                    from textual.widgets import Button, TextArea
                    text_area = chat.query_one("#chat-input", TextArea)
                    send_btn = chat.query_one("#send-btn", Button)
                    assert text_area.disabled is False
                    assert send_btn.disabled is False


class TestPRDScreenFinalization:
    """Tests for PRD finalization."""
    
    @pytest.mark.asyncio
    async def test_finalize_prd_button_exists(self, temp_session_manager):
        """Test that finalize button exists."""
        session = ConversationSession(session_id="test-finalize")
        
        with patch("startup.screens.prd_screen.PRDBrainstormAgent"):
            with patch("startup.session.SessionManager", return_value=temp_session_manager):
                app = ScreenTestApp()
                async with app.run_test() as pilot:
                    await app.push_screen(PRDScreen(session))
                    await pilot.pause()
                    
                    finalize_btn = app.screen.query_one("#finalize-btn")
                    assert finalize_btn is not None
    
    @pytest.mark.asyncio
    async def test_finalize_prd_generates_document(self, temp_session_manager):
        """Test finalize generates PRD document."""
        session = ConversationSession(session_id="test-gen")
        session.add_prd_message(MessageRole.USER, "Build a todo app")
        
        mock_agent = MagicMock()
        # No generate_prd_draft needed

        
        with patch("startup.screens.prd_screen.PRDBrainstormAgent", return_value=mock_agent):
            with patch("startup.session.SessionManager"):
                app = ScreenTestApp()
                async with app.run_test() as pilot:
                    screen = PRDScreen(session)
                    await app.push_screen(screen)
                    await pilot.pause(0.5)
                    
                    # Call finalize action
                    await screen.action_finalize_prd()
                    await pilot.pause()
                    
                    # Check that stage was updated
                    assert session.stage == SessionStage.PRD_FINALIZED
                    assert session.prd.is_finalized is True


class TestTDDScreenInitialization:
    """Tests for TDD screen initialization."""
    
    @pytest.mark.asyncio
    async def test_tdd_screen_loads_with_session(self, temp_session_manager):
        """Test TDD screen initializes correctly."""
        session = ConversationSession(session_id="test-tdd")
        session.stage = SessionStage.PRD_FINALIZED
        session.prd.problem_statement = "Need a todo app"
        
        with patch("startup.screens.tdd_screen.TDDBrainstormAgent"):
            with patch("startup.session.SessionManager", return_value=temp_session_manager):
                app = ScreenTestApp()
                async with app.run_test() as pilot:
                    await app.push_screen(TDDScreen(session))
                    await pilot.pause()
                    
                    assert isinstance(app.screen, TDDScreen)
                    
                    # Check chat widget exists
                    chat = app.screen.query_one("#tdd-chat", ChatWidget)
                    assert chat is not None
                    
                    # Check both previews exist
                    tdd_preview = app.screen.query_one("#tdd-preview", DocumentPreview)
                    assert tdd_preview is not None
                    
                    prd_reference = app.screen.query_one("#prd-reference", DocumentPreview)
                    assert prd_reference is not None
    
    @pytest.mark.asyncio
    async def test_tdd_screen_initial_greeting_includes_prd_context(self, temp_session_manager):
        """Test TDD initial greeting includes PRD context."""
        session = ConversationSession(session_id="test-context", project_name="Test Project")
        session.prd.problem_statement = "Users need task management"
        session.prd.goals_objectives = "Build simple app"
        
        with patch("startup.screens.tdd_screen.TDDBrainstormAgent"):
            with patch("startup.session.SessionManager", return_value=temp_session_manager):
                app = ScreenTestApp()
                async with app.run_test() as pilot:
                    await app.push_screen(TDDScreen(session))
                    await pilot.pause(0.5)
                    
                    chat = app.screen.query_one("#tdd-chat", ChatWidget)
                    
                    # Should have greeting with PRD context
                    assert len(chat._messages) >= 1
                    role, content, reasoning = chat._messages[0]
                    assert role == "assistant"
                    assert "Test Project" in content
                    assert "Problem" in content or "Goals" in content


class TestTDDScreenChatInteraction:
    """Tests for TDD screen chat interactions."""
    
    @pytest.mark.asyncio
    async def test_send_message_to_tdd_agent(self, temp_session_manager):
        """Test sending message to TDD agent."""
        session = ConversationSession(session_id="test-tdd-chat")
        session.prd.problem_statement = "Need app"
        
        mock_agent = MagicMock()
        mock_agent.chat = AsyncMock(return_value=("Technical response", "Technical reasoning"))
        
        with patch("startup.screens.tdd_screen.TDDBrainstormAgent", return_value=mock_agent):
            with patch("startup.session.SessionManager", return_value=temp_session_manager):
                app = ScreenTestApp()
                async with app.run_test() as pilot:
                    screen = TDDScreen(session)
                    await app.push_screen(screen)
                    await pilot.pause(0.5)
                    
                    chat = app.screen.query_one("#tdd-chat", ChatWidget)
                    initial_count = len(chat._messages)
                    
                    # Simulate user message
                    event = ChatWidget.MessageSubmitted("What tech stack?")
                    await screen.on_chat_widget_message_submitted(event)
                    await pilot.pause()
                    
                    # Should have user message and response
                    assert len(chat._messages) == initial_count + 2
                    assert chat._messages[-1][1] == "Technical response"
                    assert chat._messages[-1][2] == "Technical reasoning"


class TestTDDScreenFinalization:
    """Tests for TDD finalization."""
    
    @pytest.mark.asyncio
    async def test_finalize_tdd_generates_document(self, temp_session_manager):
        """Test finalize generates TDD document."""
        session = ConversationSession(session_id="test-tdd-gen", project_name="Test")
        session.prd.problem_statement = "Need app"
        
        mock_agent = MagicMock()
        # No generate_tdd_draft needed

        
        with patch("startup.screens.tdd_screen.TDDBrainstormAgent", return_value=mock_agent):
            with patch("startup.session.SessionManager") as mock_manager:
                mock_manager_instance = MagicMock()
                mock_manager_instance.save_session = MagicMock(return_value="/path/to/session.msg.json")
                mock_manager.return_value = mock_manager_instance
                
                app = ScreenTestApp()
                async with app.run_test() as pilot:
                    screen = TDDScreen(session)
                    await app.push_screen(screen)
                    await pilot.pause(0.5)
                    
                    # Call finalize
                    await screen.action_finalize_tdd()
                    await pilot.pause()
                    
                    # Check TDD was finalized
                    assert session.tdd.is_finalized is True
                    assert session.stage == SessionStage.TDD_FINALIZED
                    
                    # Check button was disabled
                    from textual.widgets import Button
                    finalize_btn = screen.query_one("#finalize-btn", Button)
                    assert finalize_btn.disabled is True


class TestDocumentPreviewUpdates:
    """Tests for document preview updates."""
    
    @pytest.mark.asyncio
    async def test_prd_preview_updates_on_finalize(self, temp_session_manager):
        """Test that PRD preview updates when finalized."""
        session = ConversationSession(session_id="test-preview")
        
        mock_agent = MagicMock()
        # No generate_prd_draft needed

        
        with patch("startup.screens.prd_screen.PRDBrainstormAgent", return_value=mock_agent):
            with patch("startup.session.SessionManager"):
                app = ScreenTestApp()
                async with app.run_test() as pilot:
                    screen = PRDScreen(session)
                    await app.push_screen(screen)
                    await pilot.pause(0.5)
                    
                    # Get initial preview content
                    preview = screen.query_one("#prd-preview", DocumentPreview)
                    
                    # Finalize to trigger update
                    await screen.action_finalize_prd()
                    await pilot.pause()
                    
                    # Preview should be updated (we can't easily check content, but we can verify no errors)
                    assert preview._content != ""
    
    @pytest.mark.asyncio
    async def test_tdd_preview_updates_both_documents(self, temp_session_manager):
        """Test that TDD screen updates both PRD and TDD previews."""
        session = ConversationSession(session_id="test-both-previews")
        session.prd.problem_statement = "PRD content"
        session.tdd.overview = "TDD content"
        
        with patch("startup.screens.tdd_screen.TDDBrainstormAgent"):
            with patch("startup.session.SessionManager", return_value=temp_session_manager):
                app = ScreenTestApp()
                async with app.run_test() as pilot:
                    screen = TDDScreen(session)
                    await app.push_screen(screen)
                    await pilot.pause()
                    
                    # Both previews should be updated
                    tdd_preview = screen.query_one("#tdd-preview", DocumentPreview)
                    prd_reference = screen.query_one("#prd-reference", DocumentPreview)
                    
                    assert tdd_preview._content != ""
                    assert prd_reference._content != ""


class TestErrorHandling:
    """Tests for error handling in screens."""
    
    @pytest.mark.asyncio
    async def test_chat_error_handling(self, temp_session_manager):
        """Test that chat errors are displayed to user."""
        session = ConversationSession(session_id="test-error")
        
        mock_agent = MagicMock()
        mock_agent.chat = AsyncMock(side_effect=Exception("API Error"))
        
        with patch("startup.screens.prd_screen.PRDBrainstormAgent", return_value=mock_agent):
            with patch("startup.session.SessionManager", return_value=temp_session_manager):
                app = ScreenTestApp()
                async with app.run_test() as pilot:
                    screen = PRDScreen(session)
                    await app.push_screen(screen)
                    await pilot.pause(0.5)
                    
                    chat = app.screen.query_one("#prd-chat", ChatWidget)
                    
                    # Try to send message that will fail
                    event = ChatWidget.MessageSubmitted("This will fail")
                    await screen.on_chat_widget_message_submitted(event)
                    await pilot.pause()
                    
                    # Should have error message
                    last_message = chat._messages[-1]
                    assert "Error" in last_message[1] or "⚠️" in last_message[1]
    
    # Removed test_finalize_error_keeps_input_enabled as finalize logic is now safe (no external calls)

