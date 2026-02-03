"""PRD brainstorming screen."""

from textual.app import ComposeResult
from textual.containers import Container
from textual.screen import Screen
from textual.widgets import Button, Footer, Header, Static

from startup.agents import PRDBrainstormAgent
from startup.models import ConversationSession, SessionStage
from startup.widgets.chat import ChatWidget
from startup.widgets.document_preview import DocumentPreview


class PRDScreen(Screen):
    """Screen for PRD brainstorming with AI assistant."""

    BINDINGS = [
        ("f", "finalize_prd", "Finalize PRD"),
        ("escape", "app.pop_screen", "Back"),
    ]

    DEFAULT_CSS = """
    PRDScreen {
        layout: grid;
        grid-size: 2;
        grid-columns: 2fr 1fr;
    }

    PRDScreen .left-panel {
        height: 100%;
        padding: 1;
    }

    PRDScreen .right-panel {
        height: 100%;
        padding: 1;
    }

    PRDScreen .finalize-container {
        dock: bottom;
        height: auto;
        padding: 1;
        align: center middle;
    }

    PRDScreen .stage-indicator {
        dock: top;
        padding: 1;
        text-align: center;
        background: $primary;
        color: $text;
        text-style: bold;
    }
    """

    def __init__(self, session: ConversationSession, **kwargs):
        super().__init__(**kwargs)
        self.session = session
        self.agent = PRDBrainstormAgent()
        self._is_processing = False

    def compose(self) -> ComposeResult:
        yield Header()
        yield Static("📋 PRD Brainstorming", classes="stage-indicator")

        with Container(classes="left-panel"):
            yield ChatWidget(placeholder="Describe your project idea...", id="prd-chat")
            with Container(classes="finalize-container"):
                yield Button("✅ Finalize PRD & Continue to TDD", variant="success", id="finalize-btn")

        with Container(classes="right-panel"):
            yield DocumentPreview(title="📄 PRD Preview", id="prd-preview")

        yield Footer()

    def on_mount(self) -> None:
        """Initialize the screen with existing messages."""
        chat = self.query_one("#prd-chat", ChatWidget)

        # Load existing messages
        for msg in self.session.prd_messages:
            chat.add_message(msg.role.value, msg.content, reasoning=msg.reasoning)

        # Update preview
        self._update_preview()

        # If no messages, add initial AI greeting
        if not self.session.prd_messages:
            self.run_worker(self._send_initial_greeting())

    async def _send_initial_greeting(self) -> None:
        """Send the AI's initial greeting."""
        chat = self.query_one("#prd-chat", ChatWidget)
        chat.set_input_disabled(True)

        try:
            initial_message = """Hello! 👋 I'm here to help you create a comprehensive Product Requirements Document (PRD).

Let's start by understanding your project. **What problem are you trying to solve, and who are you solving it for?**

Feel free to describe your idea in as much or as little detail as you'd like - we'll work through it together!"""

            chat.add_message("assistant", initial_message)
            from startup.models import MessageRole
            self.session.add_prd_message(MessageRole.ASSISTANT, initial_message)
            
            # Save session after initial message
            from startup.session import SessionManager
            manager = SessionManager()
            manager.save_session(self.session)
        finally:
            chat.set_input_disabled(False)
            from textual.widgets import TextArea
            chat.query_one("#chat-input", TextArea).focus()

    async def on_chat_widget_message_submitted(self, event: ChatWidget.MessageSubmitted) -> None:
        """Handle user message submission."""
        if self._is_processing:
            return

        self._is_processing = True
        chat = self.query_one("#prd-chat", ChatWidget)
        chat.set_input_disabled(True)

        # Display user message
        chat.add_message("user", event.content)

        # Get AI response
        try:
            content, reasoning = await self.agent.chat(self.session, event.content)
            chat.add_message("assistant", content, reasoning=reasoning)
            
            # PRD update happens automatically via tools during chat
            self._update_preview()
            
            # Save session after message exchange
            from startup.session import SessionManager
            manager = SessionManager()
            manager.save_session(self.session)
        except Exception as e:
            chat.add_message("assistant", f"⚠️ Error: {str(e)}\n\nPlease try again.")
        finally:
            self._is_processing = False
            chat.set_input_disabled(False)
            from textual.widgets import TextArea
            chat.query_one("#chat-input", TextArea).focus()

    async def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "finalize-btn":
            await self.action_finalize_prd()

    async def action_finalize_prd(self) -> None:
        """Finalize the PRD and move to TDD phase."""
        if self._is_processing:
            return

        self._is_processing = True
        chat = self.query_one("#prd-chat", ChatWidget)
        chat.set_input_disabled(True)

        chat.add_message("assistant", "📝 Generating final PRD draft...")

        try:
            # Finalize manually acts as a confirmation since agent might have done it
            self.session.prd.is_finalized = True
            self.session.stage = SessionStage.PRD_FINALIZED

            # Save session
            from startup.session import SessionManager
            manager = SessionManager()
            manager.save_session(self.session)

            self._update_preview()
            chat.add_message("assistant", "✅ PRD finalized! Moving to TDD brainstorming...")

            # Transition to TDD screen
            from startup.screens.tdd_screen import TDDScreen
            self.app.switch_screen(TDDScreen(self.session))

        except Exception as e:
            chat.add_message("assistant", f"⚠️ Error finalizing PRD: {str(e)}\n\nPlease try again or press Escape to go back.")
            self._is_processing = False
            chat.set_input_disabled(False)

    def _update_preview(self) -> None:
        """Update the PRD preview."""
        preview = self.query_one("#prd-preview", DocumentPreview)
        preview.update_content(self.session.prd.to_markdown())
