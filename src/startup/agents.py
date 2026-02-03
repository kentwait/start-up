"""AI agents for PRD and TDD document generation."""

import re
from pathlib import Path
from typing import Optional, Tuple, List

from pydantic_ai import Agent, RunContext

from startup.ai_provider import get_ai_config
from startup.models import (ConversationSession, MessageRole, PRDDocument,
                            TDDDocument, SectionUpdate, SessionStage)


def extract_reasoning_and_content(response: str) -> Tuple[Optional[str], str]:
    """Extract reasoning and main content from model response."""
    # Pattern 1: <thinking>...</thinking> tags
    thinking_match = re.search(r'<thinking>(.*?)</thinking>\s*(.*)', response, re.DOTALL | re.IGNORECASE)
    if thinking_match:
        reasoning = thinking_match.group(1).strip()
        content = thinking_match.group(2).strip()
        return (reasoning, content)
    
    # Pattern 2: **Thinking:** or **Reasoning:** sections
    thinking_match = re.search(r'\*\*(?:Thinking|Reasoning):\*\*\s*(.*?)(?:\n\*\*(?:Response|Answer):\*\*\s*|\n\n(?=[A-Z]))(.*)', 
                               response, re.DOTALL | re.IGNORECASE)
    if thinking_match:
        reasoning = thinking_match.group(1).strip()
        content = thinking_match.group(2).strip()
        return (reasoning, content)
    
    # Pattern 3: "Let me think..." or "Thinking:" at the start
    thinking_match = re.match(r'(?:Let me think\.\.\.|Thinking:)\s*(.*?)(?:\n\n(?:[A-Z])|$)(.*)', 
                              response, re.DOTALL | re.IGNORECASE)
    if thinking_match:
        reasoning = thinking_match.group(1).strip()
        content = thinking_match.group(2).strip()
        if content:
            return (reasoning, content)
    
    # No reasoning found, return entire response as content
    return (None, response)


def load_prompt(prompt_name: str) -> str:
    """Load a prompt from the prompts directory."""
    # Look for prompts relative to the project root
    prompts_dir = Path(__file__).parent.parent.parent / "prompts"
    prompt_file = prompts_dir / f"{prompt_name}.md"
    
    if prompt_file.exists():
        return prompt_file.read_text()
    
    # Fallback: check current working directory
    cwd_prompts = Path.cwd() / "prompts" / f"{prompt_name}.md"
    if cwd_prompts.exists():
        return cwd_prompts.read_text()
    
    raise FileNotFoundError(f"Prompt file not found: {prompt_name}.md")


class PRDBrainstormAgent:
    """Agent for PRD brainstorming conversations."""

    def __init__(self):
        config = get_ai_config()
        self.prompt_template = load_prompt("prd_prompt")
        self.agent = Agent(
            model=config.get_model(),
            system_prompt=self.prompt_template,
            deps_type=ConversationSession,
        )
        
        # Register tools
        self.agent.tool(self.update_prd)
        self.agent.tool(self.finalize_document)

    async def update_prd(
        self, ctx: RunContext[ConversationSession], updates: List[SectionUpdate]
    ) -> str:
        """Update specific sections of the PRD document.
        
        Args:
            updates: A list of updates to apply, each containing a section name and content.
        
        Returns:
            A success message confirming which sections were updated.
        """
        session = ctx.deps
        updated_sections = []
        
        # Map nice names to field names if needed
        # We assume the AI uses the field names directly or we sanitize them
        # Note: In a real system, we might want strict validation here
        
        for update in updates:
            # Simple sanitization to match field names
            field_name = update.section_name.lower().replace(" ", "_").replace("&", "").replace("__", "_").strip("_")
            
            # Map common variations
            mapping = {
                "executive_summary": "executive_summary",
                "problem_statement": "problem_statement",
                "goals_objectives": "goals_objectives",
                "goals": "goals_objectives",
                "objectives": "goals_objectives",
                "target_users": "target_users",
                "users": "target_users",
                "user_stories": "user_stories",
                "user_stories_requirements": "user_stories",
                "requirements": "user_stories",
                "success_metrics": "success_metrics",
                "metrics": "success_metrics",
                "scope_constraints": "scope_constraints",
                "scope": "scope_constraints",
                "constraints": "scope_constraints",
                "timeline_milestones": "timeline_milestones",
                "timeline": "timeline_milestones",
                "milestones": "timeline_milestones",
                "open_questions": "open_questions",
                "questions": "open_questions",
            }
            
            actual_field = mapping.get(field_name, field_name)
            
            if hasattr(session.prd, actual_field):
                setattr(session.prd, actual_field, update.content)
                updated_sections.append(actual_field)
            else:
                # Log warning or return info about invalid field?
                # For now, just ignore or note it
                pass
                
        return f"Successfully updated sections: {', '.join(updated_sections)}"

    async def finalize_document(self, ctx: RunContext[ConversationSession]) -> str:
        """Mark the PRD document as finalized.
        
        Returns:
            A confirmation message.
        """
        session = ctx.deps
        session.prd.is_finalized = True
        session.stage = SessionStage.PRD_FINALIZED
        return "PRD document marked as finalized."

    async def chat(
        self, session: ConversationSession, user_message: str
    ) -> tuple[str, str | None]:
        """Send a message and get a response, updating the session."""
        # Add user message to session
        session.add_prd_message(MessageRole.USER, user_message)

        # Build message history
        messages = [
            {"role": msg.role.value, "content": msg.content}
            for msg in session.prd_messages[:-1]
        ]
        
        # Context Refresh Logic
        # If it has been 5 turns since the last refresh (or start), inject the full doc
        # We start turn_count at 1 (first user query). 
        # Refresh on turn 6, 11, etc. (every 5 turns)
        if session.turn_count > 1 and session.turn_count % 5 == 1:
            # Inject a system note into the history for context refresh
            current_prd = session.prd.to_markdown()
            refresh_msg = {
                "role": "model", # It's effectively a system note but we inject it as a model 'observation' or just a prior message
                "content": f"SYSTEM NOTE: Period context refresh. Current Document State:\n\n{current_prd}"
            }
            # We insert it before the last few messages to give context
            # Or just append it? Appending it right before the new user message is strongest.
            messages.append(refresh_msg)

        # Run the agent
        # We pass session as dependency for tools
        result = await self.agent.run(
            user_message,
            message_history=messages if messages else None,
            deps=session
        )

        raw_response = getattr(result, "output", None) or getattr(result, "data", str(result))
        
        # Extract reasoning and content
        reasoning, content = extract_reasoning_and_content(raw_response)
        
        # Store the message with reasoning
        session.add_prd_message(MessageRole.ASSISTANT, content, reasoning=reasoning)

        return content, reasoning


class TDDBrainstormAgent:
    """Agent for TDD brainstorming conversations."""

    def __init__(self):
        config = get_ai_config()
        self.prompt_template = load_prompt("tdd_prompt")
        self.agent = Agent(
            model=config.get_model(),
            system_prompt=self.prompt_template,
            deps_type=ConversationSession,
        )
        
        # Register tools
        self.agent.tool(self.update_tdd)
        self.agent.tool(self.finalize_document)

    async def update_tdd(
        self, ctx: RunContext[ConversationSession], updates: List[SectionUpdate]
    ) -> str:
        """Update specific sections of the TDD document.
        
        Args:
            updates: A list of updates to apply, each containing a section name and content.
        
        Returns:
            A success message confirming which sections were updated.
        """
        session = ctx.deps
        updated_sections = []
        
        for update in updates:
            # Simple sanitization
            field_name = update.section_name.lower().replace(" ", "_").replace("&", "").replace("__", "_").strip("_")
            
            mapping = {
                "overview": "overview",
                "system_architecture": "system_architecture",
                "architecture": "system_architecture",
                "data_models": "data_models",
                "data": "data_models",
                "api_design": "api_design",
                "api": "api_design",
                "technical_requirements": "technical_requirements",
                "dependencies_integrations": "dependencies_integrations",
                "dependencies": "dependencies_integrations",
                "integrations": "dependencies_integrations",
                "security_considerations": "security_considerations",
                "security": "security_considerations",
                "testing_strategy": "testing_strategy",
                "testing": "testing_strategy",
                "deployment_plan": "deployment_plan",
                "deployment": "deployment_plan",
                "implementation_phases": "implementation_phases",
                "phases": "implementation_phases",
            }
            
            actual_field = mapping.get(field_name, field_name)
            
            if hasattr(session.tdd, actual_field):
                setattr(session.tdd, actual_field, update.content)
                updated_sections.append(actual_field)
            else:
                pass
                
        return f"Successfully updated sections: {', '.join(updated_sections)}"

    async def finalize_document(self, ctx: RunContext[ConversationSession]) -> str:
        """Mark the TDD document as finalized.
        
        Returns:
            A confirmation message.
        """
        session = ctx.deps
        session.tdd.is_finalized = True
        session.stage = SessionStage.TDD_FINALIZED
        return "TDD document marked as finalized."

    async def generate_initial_draft(self, session: ConversationSession) -> str:
        """Generate the initial TDD draft based on the PRD."""
        prompt = """
Based on the finalized PRD, please generate a comprehensive initial draft of the Technical Design Document (TDD). 
Populate ALL sections (Overview, System Architecture, Data Models, API Design, etc.) with a solid starting point.
Use the `update_tdd` tool to save the content.
"""
        # We use the chat method to ensure the same context and tool usage
        content, _ = await self.chat(session, prompt)
        return content


    async def chat(
        self, session: ConversationSession, user_message: str
    ) -> tuple[str, str | None]:
        """Send a message and get a response, updating the session."""
        # Add user message to session
        session.add_tdd_message(MessageRole.USER, user_message)

        # Build message history
        messages = [
            {"role": msg.role.value, "content": msg.content}
            for msg in session.tdd_messages[:-1]
        ]
        
        # Context Refresh Logic
        if session.turn_count > 1 and session.turn_count % 5 == 1:
            current_tdd = session.tdd.to_markdown()
            refresh_msg = {
                "role": "model", 
                "content": f"SYSTEM NOTE: Period context refresh. Current Document State:\n\n{current_tdd}"
            }
            messages.append(refresh_msg)

        # Inject PRD context
        prd_context = f"""
## PRD Summary for Reference:
**Project**: {session.project_name}
Problem: {session.prd.problem_statement}
Goals: {session.prd.goals_objectives}
Scope: {session.prd.scope_constraints}
"""
        messages.insert(0, {"role": "system", "content": f"PRD Context:\n{prd_context}"})

        # Run the agent
        result = await self.agent.run(
            user_message,
            message_history=messages,
            deps=session
        )

        raw_response = getattr(result, "output", None) or getattr(result, "data", str(result))
        
        # Extract reasoning and content
        reasoning, content = extract_reasoning_and_content(raw_response)
        
        # Store the message with reasoning
        session.add_tdd_message(MessageRole.ASSISTANT, content, reasoning=reasoning)

        return content, reasoning

