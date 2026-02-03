"""Chat widget for conversation interface."""

from textual.app import ComposeResult
from textual.containers import Container, ScrollableContainer
from textual.message import Message
from textual.widget import Widget
from textual.widgets import Button, Markdown, Static, TextArea


class ChatMessage(Static, can_focus=True):
    """A single chat message display. Click or press 'c' to copy."""

    def __init__(self, role: str, content: str, reasoning: str = None, **kwargs):
        super().__init__(**kwargs)
        self.role = role
        self.content = content
        self.reasoning = reasoning

    def compose(self) -> ComposeResult:
        role_class = "user-message" if self.role == "user" else "assistant-message"
        role_label = "You" if self.role == "user" else "AI"
        yield Static(f"**{role_label}**", classes=f"message-role {role_class}")
        
        # Show reasoning if present (for reasoning models like Kimi K2 Thinking)
        if self.reasoning:
            yield Static("💭 Reasoning:", classes="reasoning-label")
            yield Markdown(self.reasoning, classes="reasoning-content")
            yield Static("💬 Response:", classes="response-label")
        
        yield Markdown(self.content, classes="message-content")

    def on_click(self) -> None:
        """Copy message content to clipboard on click."""
        self.app.copy_to_clipboard(self.content)
        self.notify("Message copied to clipboard", title="Copied", severity="information")

    def on_key(self, event) -> None:
        """Copy message content on 'c' key press."""
        if event.key == "c":
            self.app.copy_to_clipboard(self.content)
            self.notify("Message copied to clipboard", title="Copied", severity="information")


class ChatWidget(Widget):
    """Reusable chat widget with message history and input."""

    DEFAULT_CSS = """
    ChatWidget {
        layout: grid;
        grid-size: 1;
        grid-rows: 1fr auto;
        height: 100%;
    }

    ChatWidget .message-container {
        height: 100%;
        scrollbar-gutter: stable;
        padding: 1;
    }

    ChatWidget .input-container {
        dock: bottom;
        height: 8;
        padding: 1;
        layout: horizontal;
    }

    ChatWidget .chat-input {
        width: 1fr;
        height: 100%;
    }

    ChatWidget .send-button {
        width: auto;
        min-width: 10;
        margin-left: 1;
        height: 100%;
    }

    ChatWidget .message-role {
        text-style: bold;
        padding-bottom: 0;
    }

    ChatWidget .user-message {
        color: $secondary;
    }

    ChatWidget .assistant-message {
        color: $primary;
    }

    ChatWidget .message-content {
        padding: 0 0 1 2;
    }

    ChatWidget .chat-message {
        margin-bottom: 1;
        padding: 1;
        background: $surface;
    }
    ChatWidget .chat-message:focus {
        border: tall $accent;
        background: $surface-lighten-1;
    }

    ChatWidget .reasoning-label {
        color: $warning;
        text-style: italic;
        margin-top: 1;
        padding-left: 2;
    }

    ChatWidget .reasoning-content {
        padding: 1 0 1 2;
        background: $panel;
        border-left: thick $warning;
        color: $text-muted;
        text-style: italic;
    }

    ChatWidget .response-label {
        color: $success;
        text-style: italic;
        margin-top: 1;
        padding-left: 2;
    }
    """

    class MessageSubmitted(Message):
        """Message emitted when user submits a chat message."""

        def __init__(self, content: str) -> None:
            self.content = content
            super().__init__()

    def __init__(self, placeholder: str = "Type your message...", **kwargs):
        super().__init__(**kwargs)
        self.placeholder = placeholder
        self._messages: list[tuple[str, str, str | None]] = []  # (role, content, reasoning)

    def compose(self) -> ComposeResult:
        with ScrollableContainer(classes="message-container", id="messages"):
            pass
        with Container(classes="input-container"):
            yield TextArea(classes="chat-input", id="chat-input")
            yield Button("Send", variant="primary", classes="send-button", id="send-btn")

    def add_message(self, role: str, content: str, reasoning: str = None) -> None:
        """Add a message to the chat history.
        
        Args:
            role: The role of the message sender (user/assistant)
            content: The main message content
            reasoning: Optional reasoning/thinking process (for reasoning models)
        """
        self._messages.append((role, content, reasoning))
        container = self.query_one("#messages", ScrollableContainer)

        # Create message widget
        message_widget = ChatMessage(role=role, content=content, reasoning=reasoning, classes="chat-message")
        container.mount(message_widget)
        container.scroll_end(animate=False)

    def clear_messages(self) -> None:
        """Clear all messages from the chat."""
        self._messages.clear()
        container = self.query_one("#messages", ScrollableContainer)
        container.remove_children()

    async def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle send button press."""
        if event.button.id == "send-btn":
            await self._submit_message()

    async def _submit_message(self) -> None:
        """Submit the current input as a message."""
        input_widget = self.query_one("#chat-input", TextArea)
        content = input_widget.text.strip()
        if content:
            input_widget.clear()
            self.post_message(self.MessageSubmitted(content))

    def set_input_disabled(self, disabled: bool) -> None:
        """Enable or disable the input controls."""
        self.query_one("#chat-input", TextArea).disabled = disabled
        self.query_one("#send-btn", Button).disabled = disabled
