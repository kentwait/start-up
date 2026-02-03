"""Tests for Pydantic models."""

from datetime import datetime

import pytest

from startup.models import (ConversationMessage, ConversationSession,
                            MessageRole, PRDDocument, PRDSection, SessionStage,
                            TDDDocument, TDDSection)

pytestmark = pytest.mark.unit


class TestMessageRole:
    """Tests for MessageRole enum."""

    def test_message_roles_exist(self):
        """Test that all expected message roles exist."""
        assert MessageRole.USER.value == "user"
        assert MessageRole.ASSISTANT.value == "assistant"
        assert MessageRole.SYSTEM.value == "system"


class TestSessionStage:
    """Tests for SessionStage enum."""

    def test_session_stages_exist(self):
        """Test that all expected session stages exist."""
        assert SessionStage.PRD_BRAINSTORM.value == "prd_brainstorm"
        assert SessionStage.PRD_FINALIZED.value == "prd_finalized"
        assert SessionStage.TDD_BRAINSTORM.value == "tdd_brainstorm"
        assert SessionStage.TDD_FINALIZED.value == "tdd_finalized"


class TestConversationMessage:
    """Tests for ConversationMessage model."""

    def test_create_user_message(self):
        """Test creating a user message."""
        msg = ConversationMessage(role=MessageRole.USER, content="Hello")
        assert msg.role == MessageRole.USER
        assert msg.content == "Hello"
        assert isinstance(msg.timestamp, datetime)

    def test_create_assistant_message(self):
        """Test creating an assistant message."""
        msg = ConversationMessage(role=MessageRole.ASSISTANT, content="Hi there!")
        assert msg.role == MessageRole.ASSISTANT
        assert msg.content == "Hi there!"

    def test_message_serialization(self):
        """Test message can be serialized to JSON."""
        msg = ConversationMessage(role=MessageRole.USER, content="Test")
        json_data = msg.model_dump_json()
        assert "user" in json_data
        assert "Test" in json_data


class TestPRDSection:
    """Tests for PRDSection model."""

    def test_create_section(self):
        """Test creating a PRD section."""
        section = PRDSection(title="Executive Summary", content="This is a summary")
        assert section.title == "Executive Summary"
        assert section.content == "This is a summary"

    def test_empty_content_default(self):
        """Test that content defaults to empty string."""
        section = PRDSection(title="Goals")
        assert section.content == ""


class TestPRDDocument:
    """Tests for PRDDocument model."""

    def test_create_empty_prd(self):
        """Test creating an empty PRD document."""
        prd = PRDDocument()
        assert prd.title == "Untitled PRD"
        assert prd.executive_summary == ""
        assert prd.problem_statement == ""

    def test_create_prd_with_content(self):
        """Test creating a PRD with content."""
        prd = PRDDocument(
            title="My Project PRD",
            executive_summary="Building a cool app",
            problem_statement="Users need better tools",
        )
        assert prd.title == "My Project PRD"
        assert prd.executive_summary == "Building a cool app"
        assert prd.problem_statement == "Users need better tools"

    def test_prd_to_markdown(self):
        """Test PRD to Markdown conversion."""
        prd = PRDDocument(
            title="Test PRD",
            executive_summary="This is the summary",
        )
        markdown = prd.to_markdown()
        assert "# Test PRD" in markdown
        assert "## Executive Summary" in markdown
        assert "This is the summary" in markdown

    def test_prd_to_markdown_empty_sections(self):
        """Test that empty sections show placeholder."""
        prd = PRDDocument(title="Empty PRD")
        markdown = prd.to_markdown()
        assert "<!-- To be filled -->" in markdown


class TestTDDSection:
    """Tests for TDDSection model."""

    def test_create_section(self):
        """Test creating a TDD section."""
        section = TDDSection(title="System Architecture", content="Microservices")
        assert section.title == "System Architecture"
        assert section.content == "Microservices"


class TestTDDDocument:
    """Tests for TDDDocument model."""

    def test_create_empty_tdd(self):
        """Test creating an empty TDD document."""
        tdd = TDDDocument()
        assert tdd.title == "Untitled TDD"
        assert tdd.overview == ""
        assert tdd.system_architecture == ""

    def test_create_tdd_with_content(self):
        """Test creating a TDD with content."""
        tdd = TDDDocument(
            title="My Project TDD",
            overview="Technical overview",
            system_architecture="Monolith",
        )
        assert tdd.title == "My Project TDD"
        assert tdd.overview == "Technical overview"
        assert tdd.system_architecture == "Monolith"

    def test_tdd_to_markdown(self):
        """Test TDD to Markdown conversion."""
        tdd = TDDDocument(
            title="Test TDD",
            overview="Technical overview here",
        )
        markdown = tdd.to_markdown()
        assert "# Test TDD" in markdown
        assert "## Overview" in markdown
        assert "Technical overview here" in markdown


class TestConversationSession:
    """Tests for ConversationSession model."""

    def test_create_session(self):
        """Test creating a new session."""
        session = ConversationSession(
            session_id="test_123",
            project_name="Test Project",
        )
        assert session.session_id == "test_123"
        assert session.project_name == "Test Project"
        assert session.stage == SessionStage.PRD_BRAINSTORM
        assert session.prd_messages == []
        assert session.tdd_messages == []

    def test_add_prd_message(self):
        """Test adding a message to PRD conversation."""
        session = ConversationSession(session_id="test_123")
        session.add_prd_message(MessageRole.USER, "Hello")

        assert len(session.prd_messages) == 1
        assert session.prd_messages[0].role == MessageRole.USER
        assert session.prd_messages[0].content == "Hello"

    def test_add_tdd_message(self):
        """Test adding a message to TDD conversation."""
        session = ConversationSession(session_id="test_123")
        session.add_tdd_message(MessageRole.ASSISTANT, "Let's discuss architecture")

        assert len(session.tdd_messages) == 1
        assert session.tdd_messages[0].role == MessageRole.ASSISTANT
        assert session.tdd_messages[0].content == "Let's discuss architecture"

    def test_session_serialization(self):
        """Test session can be serialized to JSON."""
        session = ConversationSession(
            session_id="test_123",
            project_name="Test Project",
        )
        session.add_prd_message(MessageRole.USER, "Test message")

        json_data = session.model_dump_json()
        assert "test_123" in json_data
        assert "Test Project" in json_data
        assert "Test message" in json_data

    def test_session_deserialization(self):
        """Test session can be deserialized from JSON."""
        session = ConversationSession(
            session_id="test_123",
            project_name="Test Project",
        )
        session.add_prd_message(MessageRole.USER, "Hello")

        json_data = session.model_dump_json()
        restored = ConversationSession.model_validate_json(json_data)

        assert restored.session_id == session.session_id
        assert restored.project_name == session.project_name
        assert len(restored.prd_messages) == 1
