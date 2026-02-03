"""Pydantic models for PRD and TDD document generation."""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class SessionStage(str, Enum):
    """Workflow stages for document generation."""

    PRD_BRAINSTORM = "prd_brainstorm"
    PRD_FINALIZED = "prd_finalized"
    TDD_BRAINSTORM = "tdd_brainstorm"
    TDD_FINALIZED = "tdd_finalized"


class MessageRole(str, Enum):
    """Role of a message in a conversation."""

    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class ConversationMessage(BaseModel):
    """A single message in a conversation."""

    role: MessageRole
    content: str
    reasoning: Optional[str] = None  # For reasoning models (e.g., Kimi K2 Thinking)
    timestamp: datetime = Field(default_factory=datetime.now)


class PRDSection(BaseModel):
    """A section of the PRD document."""

    title: str
    content: str = ""


class SectionUpdate(BaseModel):
    """An update to a specific document section."""
    section_name: str
    content: str


class PRDDocument(BaseModel):
    """Product Requirements Document."""

    title: str = "Untitled PRD"
    is_finalized: bool = False
    executive_summary: str = ""
    problem_statement: str = ""
    goals_objectives: str = ""
    target_users: str = ""
    user_stories: str = ""
    success_metrics: str = ""
    scope_constraints: str = ""
    timeline_milestones: str = ""
    open_questions: str = ""

    def to_markdown(self) -> str:
        """Convert PRD to Markdown format."""
        sections = [
            f"# {self.title}",
            "",
            "## Executive Summary",
            "",
            self.executive_summary or "<!-- To be filled -->",
            "",
            "## Problem Statement",
            "",
            self.problem_statement or "<!-- To be filled -->",
            "",
            "## Goals & Objectives",
            "",
            self.goals_objectives or "<!-- To be filled -->",
            "",
            "## Target Users",
            "",
            self.target_users or "<!-- To be filled -->",
            "",
            "## User Stories / Requirements",
            "",
            self.user_stories or "<!-- To be filled -->",
            "",
            "## Success Metrics",
            "",
            self.success_metrics or "<!-- To be filled -->",
            "",
            "## Scope & Constraints",
            "",
            self.scope_constraints or "<!-- To be filled -->",
            "",
            "## Timeline & Milestones",
            "",
            self.timeline_milestones or "<!-- To be filled -->",
            "",
            "## Open Questions",
            "",
            self.open_questions or "<!-- To be filled -->",
        ]
        return "\n".join(sections)

    def parse_markdown(self, content: str) -> None:
        """Parse Markdown content to populate document fields."""
        import re
        
        # Extract title
        title_match = re.search(r'^# (.*?)$', content, re.MULTILINE)
        if title_match:
            self.title = title_match.group(1).strip()
            
        # Define sections to extract
        sections = [
            ("executive_summary", "Executive Summary"),
            ("problem_statement", "Problem Statement"),
            ("goals_objectives", "Goals & Objectives"),
            ("target_users", "Target Users"),
            ("user_stories", "User Stories / Requirements"),
            ("success_metrics", "Success Metrics"),
            ("scope_constraints", "Scope & Constraints"),
            ("timeline_milestones", "Timeline & Milestones"),
            ("open_questions", "Open Questions"),
        ]
        
        for field, header in sections:
            # Regex to find content between specific header and the next header (or end of file)
            pattern = re.compile(rf"^## {re.escape(header)}\s*\n(.*?)(?=\n## |\Z)", re.MULTILINE | re.DOTALL)
            match = pattern.search(content)
            if match:
                value = match.group(1).strip()
                setattr(self, field, value)


class TDDSection(BaseModel):
    """A section of the TDD document."""

    title: str
    content: str = ""


class TDDDocument(BaseModel):
    """Technical Design Document."""

    title: str = "Untitled TDD"
    is_finalized: bool = False
    overview: str = ""
    system_architecture: str = ""
    data_models: str = ""
    api_design: str = ""
    technical_requirements: str = ""
    dependencies_integrations: str = ""
    security_considerations: str = ""
    testing_strategy: str = ""
    deployment_plan: str = ""
    implementation_phases: str = ""

    def to_markdown(self) -> str:
        """Convert TDD to Markdown format."""
        sections = [
            f"# {self.title}",
            "",
            "## Overview",
            "",
            self.overview or "<!-- To be filled -->",
            "",
            "## System Architecture",
            "",
            self.system_architecture or "<!-- To be filled -->",
            "",
            "## Data Models",
            "",
            self.data_models or "<!-- To be filled -->",
            "",
            "## API Design",
            "",
            self.api_design or "<!-- To be filled -->",
            "",
            "## Technical Requirements",
            "",
            self.technical_requirements or "<!-- To be filled -->",
            "",
            "## Dependencies & Integrations",
            "",
            self.dependencies_integrations or "<!-- To be filled -->",
            "",
            "## Security Considerations",
            "",
            self.security_considerations or "<!-- To be filled -->",
            "",
            "## Testing Strategy",
            "",
            self.testing_strategy or "<!-- To be filled -->",
            "",
            "## Deployment Plan",
            "",
            self.deployment_plan or "<!-- To be filled -->",
            "",
            "## Implementation Phases",
            "",
            self.implementation_phases or "<!-- To be filled -->",
        ]
        return "\n".join(sections)

    def parse_markdown(self, content: str) -> None:
        """Parse Markdown content to populate document fields."""
        import re
        
        # Extract title
        title_match = re.search(r'^# (.*?)$', content, re.MULTILINE)
        if title_match:
            self.title = title_match.group(1).strip()
            
        # Define sections to extract
        sections = [
            ("overview", "Overview"),
            ("system_architecture", "System Architecture"),
            ("data_models", "Data Models"),
            ("api_design", "API Design"),
            ("technical_requirements", "Technical Requirements"),
            ("dependencies_integrations", "Dependencies & Integrations"),
            ("security_considerations", "Security Considerations"),
            ("testing_strategy", "Testing Strategy"),
            ("deployment_plan", "Deployment Plan"),
            ("implementation_phases", "Implementation Phases"),
        ]
        
        for field, header in sections:
            pattern = re.compile(rf"^## {re.escape(header)}\s*\n(.*?)(?=\n## |\Z)", re.MULTILINE | re.DOTALL)
            match = pattern.search(content)
            if match:
                value = match.group(1).strip()
                setattr(self, field, value)


class ConversationSession(BaseModel):
    """A complete conversation session with PRD and TDD documents."""

    session_id: str
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    stage: SessionStage = SessionStage.PRD_BRAINSTORM
    prd_messages: list[ConversationMessage] = Field(default_factory=list)
    tdd_messages: list[ConversationMessage] = Field(default_factory=list)
    prd: PRDDocument = Field(default_factory=PRDDocument)
    tdd: TDDDocument = Field(default_factory=TDDDocument)
    project_name: str = "Untitled Project"
    turn_count: int = 0

    def add_prd_message(self, role: MessageRole, content: str, reasoning: Optional[str] = None) -> None:
        """Add a message to the PRD conversation."""
        self.prd_messages.append(ConversationMessage(role=role, content=content, reasoning=reasoning))
        self.updated_at = datetime.now()
        self.turn_count += 1

    def add_tdd_message(self, role: MessageRole, content: str, reasoning: Optional[str] = None) -> None:
        """Add a message to the TDD conversation."""
        self.tdd_messages.append(ConversationMessage(role=role, content=content, reasoning=reasoning))
        self.updated_at = datetime.now()
        self.turn_count += 1
