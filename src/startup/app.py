"""Main Textual application for StartUp."""

from textual.app import App, ComposeResult
from textual.containers import Container
from textual.screen import Screen
from textual.widgets import (Button, Footer, Header, Input, ListItem, ListView,
                             Static)

from startup.models import SessionStage
from startup.session import SessionManager


class WelcomeScreen(Screen):
    """Welcome screen with session management options."""

    BINDINGS = [
        ("n", "new_session", "New Session"),
        ("q", "app.quit", "Quit"),
    ]

    DEFAULT_CSS = """
    WelcomeScreen {
        align: center middle;
    }

    WelcomeScreen .welcome-container {
        width: 80;
        height: auto;
        padding: 2;
        border: solid $primary;
        background: $surface;
    }

    WelcomeScreen .title {
        text-align: center;
        text-style: bold;
        padding-bottom: 1;
    }

    WelcomeScreen .subtitle {
        text-align: center;
        color: $text-muted;
        padding-bottom: 2;
    }

    WelcomeScreen .section-title {
        text-style: bold;
        padding: 1 0;
    }

    WelcomeScreen .project-name-input {
        margin: 1 0;
    }

    WelcomeScreen .button-container {
        layout: horizontal;
        align: center middle;
        padding: 1;
    }

    WelcomeScreen .new-session-btn {
        margin-right: 1;
    }

    WelcomeScreen .sessions-list {
        height: 10;
        margin: 1 0;
        border: solid $secondary;
    }

    WelcomeScreen .no-sessions {
        color: $text-muted;
        text-align: center;
        padding: 2;
    }
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.session_manager = SessionManager()

    def compose(self) -> ComposeResult:
        yield Header()

        with Container(classes="welcome-container"):
            yield Static("📝 StartUp", classes="title")
            yield Static("AI-Powered PRD & TDD Generator", classes="subtitle")

            yield Static("➕ Start New Project", classes="section-title")
            yield Input(placeholder="Enter project name...", id="project-name", classes="project-name-input")

            with Container(classes="button-container"):
                yield Button("Start New Session", variant="primary", id="new-session-btn", classes="new-session-btn")

            yield Static("📂 Recent Sessions", classes="section-title")

            sessions = self.session_manager.list_sessions()
            if sessions:
                yield ListView(
                    *[
                        ListItem(
                            Static(f"{s.get('project_name', 'Unknown')} ({s.get('stage', 'unknown')})")
                        )
                        for s in sessions[:5]
                    ],
                    id="sessions-list",
                    classes="sessions-list"
                )
            else:
                yield Static("No recent sessions", classes="no-sessions")

        yield Footer()

    def on_mount(self) -> None:
        """Focus the project name input on mount."""
        self.query_one("#project-name", Input).focus()

    async def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle new session button."""
        if event.button.id == "new-session-btn":
            await self.action_new_session()

    async def on_input_submitted(self, event: Input.Submitted) -> None:
        """Handle Enter key on project name input."""
        if event.input.id == "project-name":
            await self.action_new_session()

    async def action_new_session(self) -> None:
        """Start a new brainstorming session."""
        project_name_input = self.query_one("#project-name", Input)
        project_name = project_name_input.value.strip() or "Untitled Project"

        session = self.session_manager.create_session(project_name)
        self.session_manager.save_session(session)

        from startup.screens.prd_screen import PRDScreen
        self.app.push_screen(PRDScreen(session))

    async def on_list_view_selected(self, event: ListView.Selected) -> None:
        """Handle session selection from list."""
        sessions = self.session_manager.list_sessions()
        if event.list_view.id == "sessions-list" and sessions:
            index = event.list_view.index
            if index is not None and index < len(sessions):
                session_id = sessions[index].get("session_id")
                if session_id:
                    await self._load_session(session_id)

    async def _load_session(self, session_id: str) -> None:
        """Load and resume an existing session."""
        try:
            session = self.session_manager.load_session(session_id)

            # Navigate to appropriate screen based on stage
            if session.stage in (SessionStage.PRD_BRAINSTORM, SessionStage.PRD_FINALIZED):
                from startup.screens.prd_screen import PRDScreen
                self.app.push_screen(PRDScreen(session))
            else:
                from startup.screens.tdd_screen import TDDScreen
                self.app.push_screen(TDDScreen(session))

        except Exception as e:
            self.notify(f"Error loading session: {e}", severity="error")


class StartUpApp(App):
    """Main StartUp TUI application."""

    TITLE = "StartUp - PRD & TDD Generator"
    
    # Disable mouse to prevent escape sequences in Docker
    mouse_enabled = False
    CSS = """
    Screen {
        background: $background;
    }
    """

    BINDINGS = [
        ("d", "toggle_dark", "Toggle Dark Mode"),
        ("q", "quit", "Quit"),
    ]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Initialize dark mode state
        self.dark = True

    def on_mount(self) -> None:
        """Push the welcome screen on mount."""
        self.push_screen(WelcomeScreen())

    def action_toggle_dark(self) -> None:
        """Toggle dark mode."""
        self.dark = not self.dark


def run_app() -> None:
    """Run the StartUp application."""
    app = StartUpApp()
    app.run()


if __name__ == "__main__":
    run_app()
