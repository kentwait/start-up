"""Demo script to show chat message persistence.

This demo creates a session in the sessions/ directory.
Test sessions are stored separately in test-sessions/ (gitignored).
"""

from startup.models import ConversationSession, MessageRole, SessionStage
from startup.session import SessionManager


def demo_chat_persistence():
    """Demonstrate chat message persistence in sessions."""
    manager = SessionManager()
    
    # Create a new session
    print("Creating a new session...")
    session = manager.create_session("AI-Powered Todo App")
    
    # Simulate a PRD conversation
    print("\\nSimulating PRD conversation...")
    session.add_prd_message(
        MessageRole.ASSISTANT,
        "Hello! 👋 I'm here to help you create a comprehensive Product Requirements Document (PRD).\\n\\n"
        "Let's start by understanding your project. **What problem are you trying to solve, and who are you solving it for?**"
    )
    
    session.add_prd_message(
        MessageRole.USER,
        "I want to build a todo app that uses AI to automatically prioritize tasks based on deadlines, "
        "importance, and my work patterns."
    )
    
    session.add_prd_message(
        MessageRole.ASSISTANT,
        "That's a fascinating concept! AI-powered task prioritization can really enhance productivity. "
        "Let me understand more:\\n\\n"
        "1. Who are your target users? (e.g., students, professionals, teams)\\n"
        "2. What work patterns would the AI analyze? (e.g., completion times, task dependencies)\\n"
        "3. Do you envision this as a personal tool or collaborative?",
        reasoning="User wants AI integration for task management. Need to understand scope, target audience, "
        "and key differentiators from existing todo apps. The AI prioritization is the core value prop."
    )
    
    session.add_prd_message(
        MessageRole.USER,
        "Target users are busy professionals. The AI should analyze when I complete tasks, how long they take, "
        "and what times of day I'm most productive. It's primarily a personal tool but sharing lists would be nice."
    )
    
    # Update PRD with some content
    session.prd.executive_summary = (
        "An AI-powered todo application designed for busy professionals that automatically prioritizes "
        "tasks based on learned work patterns, deadlines, and task importance."
    )
    session.prd.problem_statement = (
        "Busy professionals struggle with task prioritization, often spending more time organizing "
        "their todo lists than completing tasks. Traditional todo apps require manual prioritization "
        "and don't adapt to individual work patterns."
    )
    
    # Save after PRD phase
    print("\\nSaving session after PRD conversation...")
    filepath = manager.save_session(session)
    print(f"Session saved to: {filepath}")
    
    # Simulate moving to TDD phase
    print("\\nMoving to TDD phase...")
    session.stage = SessionStage.TDD_BRAINSTORM
    
    session.add_tdd_message(
        MessageRole.ASSISTANT,
        "I've reviewed your PRD for **AI-Powered Todo App**. Now let's design the technical solution! 🛠️\\n\\n"
        "**To get started, could you tell me:**\\n"
        "1. Are there any specific technologies or frameworks you want to use (or avoid)?\\n"
        "2. What's your expected scale (users, data volume)?\\n"
        "3. Do you have preferences for where the AI runs (cloud vs local)?"
    )
    
    session.add_tdd_message(
        MessageRole.USER,
        "I'd like to use Python for the backend and React for the frontend. "
        "Initially targeting maybe 1000 users. AI should run in the cloud for now."
    )
    
    # Save final session
    print("\\nSaving final session...")
    filepath = manager.save_session(session)
    print(f"Session updated at: {filepath}")
    
    # Load and verify
    print("\\nLoading session to verify persistence...")
    loaded = manager.load_session(session.session_id)
    
    print(f"\\n✅ Session loaded successfully!")
    print(f"   - Project: {loaded.project_name}")
    print(f"   - Stage: {loaded.stage.value}")
    print(f"   - PRD messages: {len(loaded.prd_messages)}")
    print(f"   - TDD messages: {len(loaded.tdd_messages)}")
    
    print("\\n📄 Chat messages are now persisted and can be resumed!")
    print(f"\\nView the full session at: {filepath}")
    
    return session.session_id


if __name__ == "__main__":
    session_id = demo_chat_persistence()
    print(f"\\n🎉 Demo complete! Session ID: {session_id}")
