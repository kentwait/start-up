import os

import pytest

from startup.agents import PRDBrainstormAgent, TDDBrainstormAgent
from startup.ai_provider import AIProviderConfig, get_ai_config
from startup.models import ConversationSession

# Skip tests if API key or endpoint is not set
pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        not os.getenv("AZURE_AI_FOUNDRY_API_KEY") or not os.getenv("AZURE_AI_FOUNDRY_ENDPOINT"),
        reason="AZURE_AI_FOUNDRY environment variables not set"
    )
]

@pytest.mark.asyncio
async def test_live_connectivity():
    """Test basic connectivity to the AI provider."""
    config = get_ai_config()
    client = config.get_openai_client()
    
    # Simple completion to verify endpoint and key
    response = await client.chat.completions.create(
        model=config.model_name,
        messages=[{"role": "user", "content": "Say Hello"}],
        max_tokens=500
    )
    content = response.choices[0].message.content
    assert content is not None
    assert len(content) > 0

@pytest.mark.asyncio
async def test_prd_agent_live():
    """Test PRDBrainstormAgent with a live call."""
    session = ConversationSession(session_id="test-live-prd")
    agent = PRDBrainstormAgent()
    
    response = await agent.chat(session, "Help me build a coffee shop app.")
    assert len(response) > 0
    assert len(session.prd_messages) == 2

@pytest.mark.asyncio
async def test_tdd_agent_live():
    """Test TDDBrainstormAgent with a live call."""
    session = ConversationSession(session_id="test-live-tdd")
    session.prd.problem_statement = "Coffee shop app"
    
    agent = TDDBrainstormAgent()
    response = await agent.chat(session, "What database should I use?")
    assert len(response) > 0
    assert len(session.tdd_messages) == 2
