"""TDD brainstorming screen."""

from datetime import datetime
from textual.app import ComposeResult
from textual.containers import Container, Horizontal
from textual.screen import Screen
from textual.widgets import Button, ContentSwitcher, Footer, Header, Static

from startup.agents import TDDBrainstormAgent
from startup.models import ConversationSession, SessionStage
from startup.widgets.chat import ChatWidget
from startup.widgets.document_preview import DocumentPreview


class TDDScreen(Screen):
    """Screen for TDD brainstorming with AI assistant."""

    BINDINGS = [
        ("f", "finalize_tdd", "Finalize TDD"),
        ("escape", "app.pop_screen", "Back"),
    ]

    DEFAULT_CSS = """
    TDDScreen {
        layout: grid;
        grid-size: 2;
        grid-columns: 2fr 1fr;
    }

    TDDScreen .left-panel {
        height: 100%;
        padding: 1;
    }

    TDDScreen .right-panel {
        height: 100%;
        padding: 1;
        layout: vertical;
    }

    TDDScreen .finalize-container {
        dock: bottom;
        height: auto;
        padding: 1;
        align: center middle;
    }

    TDDScreen .stage-indicator {
        dock: top;
        padding: 1;
        text-align: center;
        background: $success;
        color: $text;
        text-style: bold;
    }

    /* Side Panel Tabs */
    TDDScreen .tabs-container {
        height: 3;
        dock: top;
        margin-bottom: 1;
    }

    TDDScreen .tab-btn {
        width: 1fr;
        height: 100%;
        border: none;
        text-align: center;
    }

    TDDScreen .tab-btn.active {
        background: $accent;
        color: $text;
        text-style: bold;
        border-bottom: heavy $primary;
    }

    TDDScreen .content-switcher {
        height: 1fr;
    }
    """

    def __init__(self, session: ConversationSession, **kwargs):
        super().__init__(**kwargs)
        self.session = session
        self.agent = TDDBrainstormAgent()
        self._is_processing = False
        self._active_tab = "tdd"

    def compose(self) -> ComposeResult:
        yield Header()
        yield Static("🔧 TDD Brainstorming", classes="stage-indicator")

        with Container(classes="left-panel"):
            yield ChatWidget(placeholder="Discuss technical implementation...", id="tdd-chat")
            with Container(classes="finalize-container"):
                yield Button("✅ Finalize TDD & Complete Session", variant="success", id="finalize-btn")

        with Container(classes="right-panel"):
            # Manual Tabs
            with Horizontal(classes="tabs-container"):
                yield Button("TDD Preview", id="tab-tdd", classes="tab-btn active")
                yield Button("PRD Reference", id="tab-prd", classes="tab-btn")

            # Content Switcher
            with ContentSwitcher(initial="tdd-preview", classes="content-switcher", id="preview-switcher"):
                yield DocumentPreview(title="🔧 TDD Preview", id="tdd-preview")
                yield DocumentPreview(title="📋 PRD Reference", id="prd-reference")

        yield Footer()

    def on_mount(self) -> None:
        """Initialize the screen with existing messages."""
        chat = self.query_one("#tdd-chat", ChatWidget)

        # DEBUG: Check PRD content
        with open("debug_log.txt", "a") as f:
             f.write(f"\n[{datetime.now()}] TDDScreen mounted (Rewrite)\n")
             f.write(f"PRD Finalized: {self.session.prd.is_finalized}\n")
             f.write(f"PRD Content Preview: {self.session.prd.to_markdown()[:200]}\n")

        # Load existing messages
        for msg in self.session.tdd_messages:
            chat.add_message(msg.role.value, msg.content, reasoning=msg.reasoning)

        # Update previews
        self._update_previews()

        # If no messages, add initial AI greeting -> which will now trigger generation
        if not self.session.tdd_messages:
            self.run_worker(self._send_initial_greeting())

    async def _send_initial_greeting(self) -> None:
        """Send the AI's initial greeting for TDD phase."""
        chat = self.query_one("#tdd-chat", ChatWidget)
        chat.set_input_disabled(True)

        try:
            # If TDD is empty (no overview), generate initial draft
            if not self.session.tdd.overview:
                chat.add_message("assistant", "🔄 Reading PRD and generating initial TDD draft... (this may take a moment)")
                
                # Generate draft
                await self.agent.generate_initial_draft(self.session)
                
                # Update UI with the result
                # Get the last message which is the generation response
                if self.session.tdd_messages:
                    last_msg = self.session.tdd_messages[-1]
                    chat.add_message(last_msg.role.value, last_msg.content, reasoning=last_msg.reasoning)
                
                # Save session
                from startup.session import SessionManager
                manager = SessionManager()
                manager.save_session(self.session)
                
                # Update previews
                self._update_previews()
                
            else:
                # Create a summary of the PRD for context (Legacy/Fallback)
                prd = self.session.prd
                prd_summary = f"""I've reviewed your PRD for **{self.session.project_name}**. Here's what I understand:

**Problem**: {prd.problem_statement[:200] + '...' if len(prd.problem_statement) > 200 else prd.problem_statement or 'Not specified yet'}

**Goals**: {prd.goals_objectives[:200] + '...' if len(prd.goals_objectives) > 200 else prd.goals_objectives or 'Not specified yet'}

Now let's design the technical solution! 🛠️

**To get started, could you tell me:**
1. Are there any specific technologies or frameworks you want to use (or avoid)?
2. What's your expected scale (users, data volume, traffic)?
3. Are there existing systems this needs to integrate with?"""

                chat.add_message("assistant", prd_summary)
                from startup.models import MessageRole
                self.session.add_tdd_message(MessageRole.ASSISTANT, prd_summary)
                
                # Save session after initial message
                from startup.session import SessionManager
                manager = SessionManager()
                manager.save_session(self.session)
        finally:
            chat.set_input_disabled(False)
            from textual.widgets import TextArea
            chat.query_one("#chat-input", TextArea).focus()

    async def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "finalize-btn":
            await self.action_finalize_tdd()
        elif event.button.id == "tab-tdd":
            self._switch_tab("tdd")
        elif event.button.id == "tab-prd":
            self._switch_tab("prd")

    def _switch_tab(self, tab: str) -> None:
        """Switch between TDD and PRD tabs."""
        self._active_tab = tab
        
        # Update buttons
        tdd_btn = self.query_one("#tab-tdd", Button)
        prd_btn = self.query_one("#tab-prd", Button)
        
        if tab == "tdd":
            tdd_btn.add_class("active")
            prd_btn.remove_class("active")
            self.query_one("#preview-switcher", ContentSwitcher).current = "tdd-preview"
        else:
            tdd_btn.remove_class("active")
            prd_btn.add_class("active")
            self.query_one("#preview-switcher", ContentSwitcher).current = "prd-reference"

    async def on_chat_widget_message_submitted(self, event: ChatWidget.MessageSubmitted) -> None:
        """Handle user message submission."""
        if self._is_processing:
            return

        self._is_processing = True
        chat = self.query_one("#tdd-chat", ChatWidget)
        chat.set_input_disabled(True)

        # Display user message
        chat.add_message("user", event.content)

        # Get AI response
        try:
            content, reasoning = await self.agent.chat(self.session, event.content)
            chat.add_message("assistant", content, reasoning=reasoning)
            
            # TDD update happens automatically via tools during chat
            self._update_previews()
            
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

    async def action_finalize_tdd(self) -> None:
        """Finalize the TDD and complete the session."""
        if self._is_processing:
            return

        self._is_processing = True
        chat = self.query_one("#tdd-chat", ChatWidget)
        chat.set_input_disabled(True)

        chat.add_message("assistant", "📝 Generating final TDD draft...")

        try:
            # Finalize manually acts as a confirmation
            self.session.tdd.is_finalized = True
            self.session.stage = SessionStage.TDD_FINALIZED

            # Save session
            from startup.session import SessionManager
            manager = SessionManager()
            filepath = manager.save_session(self.session)

            self._update_previews()

            completion_message = f"""✅ **Session Complete!**

Your PRD and TDD have been saved to:
`{filepath}`

**Summary:**
- **Project**: {self.session.project_name}
- **PRD Messages**: {len(self.session.prd_messages)}
- **TDD Messages**: {len(self.session.tdd_messages)}

Thank you for using StartUp! You can close this window or start a new session from the main menu."""

            chat.add_message("assistant", completion_message)

            # Update button to show completion
            finalize_btn = self.query_one("#finalize-btn", Button)
            finalize_btn.label = "✅ Session Complete"
            finalize_btn.disabled = True

        except Exception as e:
            chat.add_message("assistant", f"⚠️ Error finalizing TDD: {str(e)}\n\nPlease try again or press Escape to go back.")
            self._is_processing = False
            chat.set_input_disabled(False)
            from textual.widgets import TextArea
            chat.query_one("#chat-input", TextArea).focus()

    def _update_previews(self) -> None:
        """Update both PRD and TDD previews."""
        # Always update both, visibility is handled by ContentSwitcher
        tdd_preview = self.query_one("#tdd-preview", DocumentPreview)
        tdd_preview.update_content(self.session.tdd.to_markdown())

        prd_reference = self.query_one("#prd-reference", DocumentPreview)
        prd_reference.update_content(self.session.prd.to_markdown())
