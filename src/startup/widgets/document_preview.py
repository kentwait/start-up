"""Document preview widget for PRD/TDD display."""

from textual.app import ComposeResult
from textual.containers import ScrollableContainer
from textual.widget import Widget
from textual.widgets import Markdown, Static


class DocumentPreview(Widget):
    """Widget for previewing PRD or TDD documents with Markdown rendering."""

    DEFAULT_CSS = """
    DocumentPreview {
        height: 100%;
        border: solid $primary;
        padding: 1;
    }

    DocumentPreview .preview-title {
        text-style: bold;
        padding-bottom: 1;
        border-bottom: solid $primary;
        margin-bottom: 1;
    }

    DocumentPreview .preview-content {
        height: 100%;
    }

    DocumentPreview .empty-preview {
        color: $text-muted;
        text-align: center;
        padding: 2;
    }
    """

    def __init__(self, title: str = "Document Preview", **kwargs):
        super().__init__(**kwargs)
        self._title = title
        self._content = ""

    def compose(self) -> ComposeResult:
        yield Static(self._title, classes="preview-title")
        with ScrollableContainer(classes="preview-content"):
            if self._content:
                yield Markdown(self._content)
            else:
                yield Static("No content yet. Start brainstorming!", classes="empty-preview")

    def update_content(self, content: str) -> None:
        """Update the preview with new Markdown content."""
        self._content = content
        container = self.query_one(".preview-content", ScrollableContainer)

        # Remove existing content
        container.remove_children()

        if content:
            container.mount(Markdown(content))
        else:
            container.mount(Static("No content yet. Start brainstorming!", classes="empty-preview"))

    def update_title(self, title: str) -> None:
        """Update the preview title."""
        self._title = title
        title_widget = self.query_one(".preview-title", Static)
        title_widget.update(title)
