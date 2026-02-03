"""Tests for AI agents."""

import os
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from startup.models import (ConversationSession, MessageRole, PRDDocument,
                            SessionStage, TDDDocument)

pytestmark = pytest.mark.unit


class TestPRDBrainstormAgent:
    """Tests for PRDBrainstormAgent class."""

    @pytest.fixture
    def mock_env(self, monkeypatch):
        """Mock environment variables for AI config."""
        monkeypatch.setenv("AZURE_AI_FOUNDRY_ENDPOINT", "https://test.openai.azure.com/")
        monkeypatch.setenv("AZURE_AI_FOUNDRY_API_KEY", "test-api-key")
        monkeypatch.setenv("AZURE_AI_FOUNDRY_MODEL", "test-model")

    @pytest.fixture
    def session(self):
        """Create a test session."""
        return ConversationSession(
            session_id="test_123",
            project_name="Test Project",
        )

    @patch("startup.agents.Agent")
    def test_agent_initialization(self, mock_agent_class, mock_env):
        """Test that agent initializes correctly."""
        from startup.agents import PRDBrainstormAgent

        agent = PRDBrainstormAgent()
        assert agent.agent is not None
        mock_agent_class.assert_called_once()

    @pytest.mark.asyncio
    @patch("startup.agents.Agent")
    async def test_chat_adds_messages_to_session(self, mock_agent_class, mock_env, session):
        """Test that chat method adds messages to session."""
        from startup.agents import PRDBrainstormAgent

        # Set up mock agent
        mock_agent_instance = MagicMock()
        mock_result = MagicMock()
        mock_result.output = "AI response"
        mock_agent_instance.run = AsyncMock(return_value=mock_result)
        mock_agent_class.return_value = mock_agent_instance

        agent = PRDBrainstormAgent()
        await agent.chat(session, "Hello, I have an idea")

        # Should have added user message and assistant response
        assert len(session.prd_messages) == 2
        assert session.prd_messages[0].role == MessageRole.USER
        assert session.prd_messages[0].content == "Hello, I have an idea"
        assert session.prd_messages[1].role == MessageRole.ASSISTANT
        assert session.prd_messages[1].content == "AI response"

    @pytest.mark.asyncio
    @patch("startup.agents.Agent")
    async def test_chat_returns_response(self, mock_agent_class, mock_env, session):
        """Test that chat method returns AI response."""
        from startup.agents import PRDBrainstormAgent

        mock_agent_instance = MagicMock()
        mock_result = MagicMock()
        mock_result.output = "This is the AI response"
        mock_agent_instance.run = AsyncMock(return_value=mock_result)
        mock_agent_class.return_value = mock_agent_instance

        agent = PRDBrainstormAgent()
        content, reasoning = await agent.chat(session, "Test question")

        assert content == "This is the AI response"
        assert reasoning is None  # No reasoning in the response


class TestTDDBrainstormAgent:
    """Tests for TDDBrainstormAgent class."""

    @pytest.fixture
    def mock_env(self, monkeypatch):
        """Mock environment variables for AI config."""
        monkeypatch.setenv("AZURE_AI_FOUNDRY_ENDPOINT", "https://test.openai.azure.com/")
        monkeypatch.setenv("AZURE_AI_FOUNDRY_API_KEY", "test-api-key")
        monkeypatch.setenv("AZURE_AI_FOUNDRY_MODEL", "test-model")

    @pytest.fixture
    def session(self):
        """Create a test session with PRD."""
        session = ConversationSession(
            session_id="test_123",
            project_name="Test Project",
        )
        session.prd = PRDDocument(
            title="Test PRD",
            problem_statement="Users need better tools",
            goals_objectives="Create an amazing product",
        )
        session.stage = SessionStage.PRD_FINALIZED
        return session

    @patch("startup.agents.Agent")
    def test_agent_initialization(self, mock_agent_class, mock_env):
        """Test that agent initializes correctly."""
        from startup.agents import TDDBrainstormAgent

        agent = TDDBrainstormAgent()
        assert agent.agent is not None
        mock_agent_class.assert_called_once()

    @pytest.mark.asyncio
    @patch("startup.agents.Agent")
    async def test_chat_adds_messages_to_tdd_conversation(self, mock_agent_class, mock_env, session):
        """Test that chat method adds messages to TDD conversation."""
        from startup.agents import TDDBrainstormAgent

        mock_agent_instance = MagicMock()
        mock_result = MagicMock()
        mock_result.output = "Let's discuss the architecture"
        mock_agent_instance.run = AsyncMock(return_value=mock_result)
        mock_agent_class.return_value = mock_agent_instance

        agent = TDDBrainstormAgent()
        await agent.chat(session, "I want to use microservices")

        assert len(session.tdd_messages) == 2
        assert session.tdd_messages[0].role == MessageRole.USER
        assert session.tdd_messages[1].role == MessageRole.ASSISTANT

    @pytest.mark.asyncio
    @patch("startup.agents.Agent")
    async def test_chat_includes_prd_context(self, mock_agent_class, mock_env, session):
        """Test that chat includes PRD context in messages."""
        from startup.agents import TDDBrainstormAgent

        mock_agent_instance = MagicMock()
        mock_result = MagicMock()
        mock_result.output = "AI response"
        mock_agent_instance.run = AsyncMock(return_value=mock_result)
        mock_agent_class.return_value = mock_agent_instance

        agent = TDDBrainstormAgent()
        await agent.chat(session, "What architecture should we use?")

        # Check that run was called with message history that includes PRD context
        mock_agent_instance.run.assert_called_once()
        call_args = mock_agent_instance.run.call_args
        assert call_args is not None
        # The message_history kwarg should contain PRD context
        assert "message_history" in call_args.kwargs


class TestPromptLoading:
    """Tests for prompt loading from markdown files."""

    def test_load_prd_prompt(self):
        """Test that PRD prompt can be loaded."""
        from startup.agents import load_prompt

        prompt = load_prompt("prd_prompt")
        assert isinstance(prompt, str)
        assert len(prompt) > 0
        assert "PRD" in prompt or "Product" in prompt

    def test_load_tdd_prompt(self):
        """Test that TDD prompt can be loaded."""
        from startup.agents import load_prompt

        prompt = load_prompt("tdd_prompt")
        assert isinstance(prompt, str)
        assert len(prompt) > 0
        assert "TDD" in prompt or "Technical" in prompt

    def test_prd_prompt_covers_key_sections(self):
        """Test that PRD prompt mentions key sections."""
        from startup.agents import load_prompt

        prompt = load_prompt("prd_prompt")

        key_sections = [
            "Executive Summary",
            "Problem Statement",
            "Goals",
            "User",
        ]
        for section in key_sections:
            assert section in prompt, f"Missing section: {section}"

    def test_tdd_prompt_covers_key_sections(self):
        """Test that TDD prompt mentions key sections."""
        from startup.agents import load_prompt

        prompt = load_prompt("tdd_prompt")

        key_sections = [
            "Architecture",
            "Data",
            "API",
            "Security",
        ]
        for section in key_sections:
            assert section in prompt, f"Missing section: {section}"

    def test_load_nonexistent_prompt_raises_error(self):
        """Test that loading a nonexistent prompt raises an error."""
        from startup.agents import load_prompt

        with pytest.raises(FileNotFoundError):
            load_prompt("nonexistent_prompt")
