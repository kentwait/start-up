"""Comprehensive tests for ChatWidget including reasoning and TextArea."""

import pytest
from textual.app import App, ComposeResult
from textual.widgets import Button, TextArea

from startup.widgets.chat import ChatMessage, ChatWidget

pytestmark = pytest.mark.unit


class ChatTestApp(App):
    """Test app for ChatWidget."""
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.message_submitted = None
    
    def compose(self) -> ComposeResult:
        yield ChatWidget(placeholder="Test placeholder")
    
    def on_chat_widget_message_submitted(self, event: ChatWidget.MessageSubmitted) -> None:
        """Capture message submissions for testing."""
        self.message_submitted = event.content


class TestChatWidgetBasics:
    """Tests for basic ChatWidget functionality."""
    
    @pytest.mark.asyncio
    async def test_initial_state(self):
        """Test ChatWidget initial state."""
        app = ChatTestApp()
        async with app.run_test() as pilot:
            chat = app.query_one(ChatWidget)
            assert chat._messages == []
            
            # Check if messages container is empty
            messages_container = chat.query_one("#messages")
            assert len(messages_container.children) == 0
            
            # Check if input and button exist
            text_area = chat.query_one("#chat-input", TextArea)
            assert text_area is not None
            
            send_btn = chat.query_one("#send-btn", Button)
            assert send_btn is not None
    
    @pytest.mark.asyncio
    async def test_add_simple_message(self):
        """Test adding a simple message without reasoning."""
        app = ChatTestApp()
        async with app.run_test() as pilot:
            chat = app.query_one(ChatWidget)
            
            chat.add_message("user", "Hello AI")
            await pilot.pause()
            
            assert len(chat._messages) == 1
            assert chat._messages[0] == ("user", "Hello AI", None)
            
            messages_container = chat.query_one("#messages")
            assert len(messages_container.children) == 1
            
            message_widget = messages_container.children[0]
            assert isinstance(message_widget, ChatMessage)
            assert message_widget.role == "user"
            assert message_widget.content == "Hello AI"
            assert message_widget.reasoning is None


class TestChatWidgetReasoning:
    """Tests for reasoning display functionality."""
    
    @pytest.mark.asyncio
    async def test_add_message_with_reasoning(self):
        """Test adding a message with reasoning content."""
        app = ChatTestApp()
        async with app.run_test() as pilot:
            chat = app.query_one(ChatWidget)
            
            reasoning = "Let me think about this... The user is asking about X."
            content = "Here's my response based on that analysis."
            
            chat.add_message("assistant", content, reasoning=reasoning)
            await pilot.pause()
            
            assert len(chat._messages) == 1
            assert chat._messages[0] == ("assistant", content, reasoning)
            
            message_widget = chat.query_one(ChatMessage)
            assert message_widget.role == "assistant"
            assert message_widget.content == content
            assert message_widget.reasoning == reasoning
            
            # Check that reasoning label is rendered
            reasoning_labels = message_widget.query(".reasoning-label")
            assert len(reasoning_labels) == 1
    
    @pytest.mark.asyncio
    async def test_multiple_messages_mixed_reasoning(self):
        """Test adding multiple messages with and without reasoning."""
        app = ChatTestApp()
        async with app.run_test() as pilot:
            chat = app.query_one(ChatWidget)
            
            chat.add_message("user", "Question 1")
            chat.add_message("assistant", "Answer 1", reasoning="Thinking about Q1")
            chat.add_message("user", "Question 2")
            chat.add_message("assistant", "Answer 2")  # No reasoning
            await pilot.pause()
            
            assert len(chat._messages) == 4
            assert chat._messages[0][2] is None  # User message, no reasoning
            assert chat._messages[1][2] == "Thinking about Q1"
            assert chat._messages[2][2] is None
            assert chat._messages[3][2] is None


class TestChatWidgetTextAreaInput:
    """Tests for TextArea input functionality."""
    
    @pytest.mark.asyncio
    async def test_textarea_exists(self):
        """Test that TextArea is properly initialized."""
        app = ChatTestApp()
        async with app.run_test() as pilot:
            chat = app.query_one(ChatWidget)
            text_area = chat.query_one("#chat-input", TextArea)
            
            assert text_area is not None
            assert isinstance(text_area, TextArea)
    
    @pytest.mark.asyncio
    async def test_send_button_click(self):
        """Test sending message via button click."""
        app = ChatTestApp()
        async with app.run_test() as pilot:
            chat = app.query_one(ChatWidget)
            text_area = chat.query_one("#chat-input", TextArea)
            
            # Set text in TextArea
            text_area.text = "Test message"
            await pilot.pause()
            
            # Click send button
            send_btn = chat.query_one("#send-btn", Button)
            await pilot.click("#send-btn")
            await pilot.pause()
            
            # Check that message was submitted
            assert app.message_submitted == "Test message"
            
            # Check that TextArea was cleared
            assert text_area.text == ""
    
    @pytest.mark.asyncio
    async def test_empty_message_not_submitted(self):
        """Test that empty messages are not submitted."""
        app = ChatTestApp()
        async with app.run_test() as pilot:
            chat = app.query_one(ChatWidget)
            text_area = chat.query_one("#chat-input", TextArea)
            
            # Try to send empty message
            text_area.text = "   "  # Only whitespace
            await pilot.pause()
            
            await pilot.click("#send-btn")
            await pilot.pause()
            
            # Check that message was not submitted
            assert app.message_submitted is None
    
    @pytest.mark.asyncio
    async def test_multiline_message(self):
        """Test sending multiline message."""
        app = ChatTestApp()
        async with app.run_test() as pilot:
            chat = app.query_one(ChatWidget)
            text_area = chat.query_one("#chat-input", TextArea)
            
            multiline_text = "Line 1\\nLine 2\\nLine 3"
            text_area.text = multiline_text
            await pilot.pause()
            
            await pilot.click("#send-btn")
            await pilot.pause()
            
            assert app.message_submitted == multiline_text


class TestChatWidgetInputControl:
    """Tests for input enable/disable functionality."""
    
    @pytest.mark.asyncio
    async def test_disable_input(self):
        """Test disabling input controls."""
        app = ChatTestApp()
        async with app.run_test() as pilot:
            chat = app.query_one(ChatWidget)
            
            chat.set_input_disabled(True)
            await pilot.pause()
            
            text_area = chat.query_one("#chat-input", TextArea)
            send_btn = chat.query_one("#send-btn", Button)
            
            assert text_area.disabled is True
            assert send_btn.disabled is True
    
    @pytest.mark.asyncio
    async def test_enable_input(self):
        """Test enabling input controls."""
        app = ChatTestApp()
        async with app.run_test() as pilot:
            chat = app.query_one(ChatWidget)
            
            # First disable
            chat.set_input_disabled(True)
            await pilot.pause()
            
            # Then enable
            chat.set_input_disabled(False)
            await pilot.pause()
            
            text_area = chat.query_one("#chat-input", TextArea)
            send_btn = chat.query_one("#send-btn", Button)
            
            assert text_area.disabled is False
            assert send_btn.disabled is False


class TestChatWidgetMessageManagement:
    """Tests for message management operations."""
    
    @pytest.mark.asyncio
    async def test_clear_messages(self):
        """Test clearing all messages."""
        app = ChatTestApp()
        async with app.run_test() as pilot:
            chat = app.query_one(ChatWidget)
            
            # Add some messages
            chat.add_message("user", "Message 1")
            chat.add_message("assistant", "Response 1")
            chat.add_message("user", "Message 2")
            await pilot.pause()
            
            assert len(chat._messages) == 3
            
            # Clear messages
            chat.clear_messages()
            await pilot.pause()
            
            assert len(chat._messages) == 0
            messages_container = chat.query_one("#messages")
            assert len(messages_container.children) == 0
    
    @pytest.mark.asyncio
    async def test_message_order_preserved(self):
        """Test that message order is preserved."""
        app = ChatTestApp()
        async with app.run_test() as pilot:
            chat = app.query_one(ChatWidget)
            
            messages = [
                ("user", "Q1", None),
                ("assistant", "A1", "Reasoning 1"),
                ("user", "Q2", None),
                ("assistant", "A2", "Reasoning 2"),
            ]
            
            for role, content, reasoning in messages:
                chat.add_message(role, content, reasoning=reasoning)
            await pilot.pause()
            
            assert chat._messages == messages
            
            # Verify widget order matches
            messages_container = chat.query_one("#messages")
            message_widgets = list(messages_container.children)
            
            for i, (role, content, reasoning) in enumerate(messages):
                widget = message_widgets[i]
                assert widget.role == role
                assert widget.content == content
                assert widget.reasoning == reasoning


class TestChatMessageWidget:
    """Tests for individual ChatMessage widget."""
    
    @pytest.mark.asyncio
    async def test_user_message_rendering(self):
        """Test rendering of user message."""
        from startup.widgets.chat import ChatMessage
        
        class MessageTestApp(App):
            def compose(self) -> ComposeResult:
                yield ChatMessage(role="user", content="User message")
        
        app = MessageTestApp()
        async with app.run_test() as pilot:
            message = app.query_one(ChatMessage)
            
            # Check role label
            role_labels = message.query(".user-message")
            assert len(role_labels) > 0
            
            # Check no reasoning is rendered
            reasoning_labels = message.query(".reasoning-label")
            assert len(reasoning_labels) == 0
    
    @pytest.mark.asyncio
    async def test_assistant_message_with_reasoning(self):
        """Test rendering of assistant message with reasoning."""
        from startup.widgets.chat import ChatMessage
        
        class MessageTestApp(App):
            def compose(self) -> ComposeResult:
                yield ChatMessage(
                    role="assistant",
                    content="Main response",
                    reasoning="Thinking process"
                )
        
        app = MessageTestApp()
        async with app.run_test() as pilot:
            message = app.query_one(ChatMessage)
            
            # Check assistant role
            role_labels = message.query(".assistant-message")
            assert len(role_labels) > 0
            
            # Check reasoning is rendered
            reasoning_labels = message.query(".reasoning-label")
            assert len(reasoning_labels) == 1
            
            # Check response label is rendered
            response_labels = message.query(".response-label")
            assert len(response_labels) == 1
