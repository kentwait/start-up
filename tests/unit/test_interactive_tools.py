"""Tests for interactive tools in agents."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from startup.models import ConversationSession, SectionUpdate, PRDDocument, SessionStage
from startup.agents import PRDBrainstormAgent, TDDBrainstormAgent

pytestmark = pytest.mark.unit

@pytest.fixture
def session():
    return ConversationSession(session_id="test", project_name="Test Project")

@pytest.fixture
def mock_run_context(session):
    ctx = MagicMock()
    ctx.deps = session
    return ctx

class TestPRDTools:
    
    @pytest.mark.asyncio
    async def test_update_prd_tool(self, mock_run_context):
        agent = PRDBrainstormAgent()
        updates = [
            SectionUpdate(section_name="Problem Statement", content="Problem here"),
            SectionUpdate(section_name="Goals", content="Goals here")
        ]
        
        result = await agent.update_prd(mock_run_context, updates)
        
        assert "Successfully updated sections" in result
        assert mock_run_context.deps.prd.problem_statement == "Problem here"
        assert mock_run_context.deps.prd.goals_objectives == "Goals here"

    @pytest.mark.asyncio
    async def test_finalize_prd(self, mock_run_context):
        agent = PRDBrainstormAgent()
        
        result = await agent.finalize_document(mock_run_context)
        
        assert "finalized" in result
        assert mock_run_context.deps.prd.is_finalized is True
        assert mock_run_context.deps.stage == SessionStage.PRD_FINALIZED

class TestContextInjection:
    
    @pytest.mark.asyncio
    @patch("startup.agents.Agent.run")
    async def test_context_refresh_triggered(self, mock_run, session):
        # Setup session to trigger refresh (turn 6)
        # We start at 5, add_prd_message increments to 6, satisfying 6 % 5 == 1
        session.turn_count = 5 
        session.prd.problem_statement = "Existing Problem"
        
        agent = PRDBrainstormAgent()
        
        # Mock run to return simple response
        mock_result = MagicMock()
        mock_result.output = "Response"
        mock_run.return_value = mock_result
        
        await agent.chat(session, "Hello")
        
        # Check that the history passed to run has the injected message
        call_args = mock_run.call_args
        history = call_args.kwargs['message_history']
        
        # Should have: 
        # 1. Previous messages (empty here)
        # 2. Refresh message
        # Actually in code: first we build history from session (empty), then append refresh if needed.
        
        system_notes = [m for m in history if "SYSTEM NOTE" in m['content']]
        assert len(system_notes) == 1
        assert "Existing Problem" in system_notes[0]['content']

    @pytest.mark.asyncio
    @patch("startup.agents.Agent.run")
    async def test_tdd_initial_context(self, mock_run, session):
        session.prd.problem_statement = "Solved Problem"
        agent = TDDBrainstormAgent()
        
        mock_result = MagicMock()
        mock_result.output = "Response"
        mock_run.return_value = mock_result
        
        await agent.chat(session, "Hello")
        
        call_args = mock_run.call_args
        history = call_args.kwargs['message_history']
        
        # First message should be system PRD context
        assert history[0]['role'] == 'system'
        assert "PRD Context" in history[0]['content']
        assert "Solved Problem" in history[0]['content']
