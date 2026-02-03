"""Session management for conversation persistence."""

import json
import re
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional

import yaml

from startup.models import ConversationSession, SessionStage


class SessionManager:
    """Manages conversation session persistence as Markdown files."""

    def __init__(self, sessions_dir: Optional[Path] = None):
        self.sessions_dir = sessions_dir or Path("sessions")
        self.sessions_dir.mkdir(parents=True, exist_ok=True)

    def generate_session_id(self) -> str:
        """Generate a unique session ID with timestamp."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        short_uuid = uuid.uuid4().hex[:8]
        return f"{timestamp}_{short_uuid}"

    def create_session(self, project_name: str = "Untitled Project") -> ConversationSession:
        """Create a new conversation session."""
        session_id = self.generate_session_id()
        session = ConversationSession(
            session_id=session_id,
            project_name=project_name,
        )
        session.prd.title = f"{project_name} - PRD"
        session.tdd.title = f"{project_name} - TDD"
        return session

    def get_session_filepath(self, session_id: str) -> Path:
        """Get the file path for a session (deprecated - returns message file path)."""
        return self.get_messages_filepath(session_id)

    def get_messages_filepath(self, session_id: str) -> Path:
        """Get the file path for session messages (JSON)."""
        return self.sessions_dir / f"{session_id}.msg.json"

    def get_prd_filepath(self, session_id: str) -> Path:
        """Get the file path for PRD document."""
        return self.sessions_dir / f"{session_id}.prd.md"

    def get_tdd_filepath(self, session_id: str) -> Path:
        """Get the file path for TDD document."""
        return self.sessions_dir / f"{session_id}.tdd.md"

    def save_session(self, session: ConversationSession) -> Path:
        """Save a session to 3 separate files: messages (JSON), PRD (MD), TDD (MD).
        
        Returns the path to the messages file for backwards compatibility.
        """
        session.updated_at = datetime.now()
        
        # Save messages as JSON
        messages_filepath = self.get_messages_filepath(session.session_id)
        messages_data = {
            "session_id": session.session_id,
            "project_name": session.project_name,
            "created_at": session.created_at.isoformat(),
            "updated_at": session.updated_at.isoformat(),
            "stage": session.stage.value,
            "prd_messages": [msg.model_dump(mode='json') for msg in session.prd_messages],
            "tdd_messages": [msg.model_dump(mode='json') for msg in session.tdd_messages],
        }
        messages_filepath.write_text(json.dumps(messages_data, indent=2))
        
        # Save PRD as Markdown
        prd_filepath = self.get_prd_filepath(session.session_id)
        prd_filepath.write_text(session.prd.to_markdown())
        
        # Save TDD as Markdown
        tdd_filepath = self.get_tdd_filepath(session.session_id)
        tdd_filepath.write_text(session.tdd.to_markdown())
        
        return messages_filepath

    def load_session(self, session_id: str) -> ConversationSession:
        """Load a session from 3 separate files: messages (JSON), PRD (MD), TDD (MD)."""
        messages_filepath = self.get_messages_filepath(session_id)
        prd_filepath = self.get_prd_filepath(session_id)
        tdd_filepath = self.get_tdd_filepath(session_id)

        if not messages_filepath.exists():
            raise FileNotFoundError(f"Session messages file not found: {messages_filepath}")

        # Load messages and metadata from JSON
        messages_data = json.loads(messages_filepath.read_text())
        
        # Create session from messages data
        session = ConversationSession(
            session_id=messages_data["session_id"],
            project_name=messages_data["project_name"],
            created_at=datetime.fromisoformat(messages_data["created_at"]),
            updated_at=datetime.fromisoformat(messages_data["updated_at"]),
            stage=SessionStage(messages_data["stage"]),
        )
        
        # Load messages
        from startup.models import ConversationMessage
        for msg_data in messages_data.get("prd_messages", []):
            msg = ConversationMessage.model_validate(msg_data)
            session.prd_messages.append(msg)
        for msg_data in messages_data.get("tdd_messages", []):
            msg = ConversationMessage.model_validate(msg_data)
            session.tdd_messages.append(msg)
        
        # Load PRD if file exists
        if prd_filepath.exists():
            prd_content = prd_filepath.read_text()
            session.prd.parse_markdown(prd_content)
        
        # Load TDD if file exists
        if tdd_filepath.exists():
            tdd_content = tdd_filepath.read_text()
            session.tdd.parse_markdown(tdd_content)
        
        return session

    def list_sessions(self) -> list[dict]:
        """List all available sessions with metadata."""
        sessions = []
        for filepath in self.sessions_dir.glob("*.msg.json"):
            try:
                messages_data = json.loads(filepath.read_text())
                # Extract metadata
                metadata = {
                    "session_id": messages_data.get("session_id"),
                    "project_name": messages_data.get("project_name"),
                    "created_at": messages_data.get("created_at"),
                    "updated_at": messages_data.get("updated_at"),
                    "stage": messages_data.get("stage"),
                }
                sessions.append(metadata)
            except Exception:
                # Skip invalid session files
                continue

        # Sort by updated_at descending
        sessions.sort(key=lambda x: x.get("updated_at", ""), reverse=True)
        return sessions

    def delete_session(self, session_id: str) -> bool:
        """Delete all session files (messages, PRD, TDD)."""
        deleted = False
        
        # Delete messages file
        messages_filepath = self.get_messages_filepath(session_id)
        if messages_filepath.exists():
            messages_filepath.unlink()
            deleted = True
        
        # Delete PRD file
        prd_filepath = self.get_prd_filepath(session_id)
        if prd_filepath.exists():
            prd_filepath.unlink()
            deleted = True
        
        # Delete TDD file
        tdd_filepath = self.get_tdd_filepath(session_id)
        if tdd_filepath.exists():
            tdd_filepath.unlink()
            deleted = True
        
        return deleted
