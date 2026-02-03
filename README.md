# StartUp

A terminal user interface (TUI) for creating Product Requirements Documents (PRD) and Technical Design Documents (TDD) through AI-assisted brainstorming.

## Features

- 📝 **AI-Powered Brainstorming**: Chat with an AI assistant to flesh out your project ideas
- **PRD Generation**: Create comprehensive Product Requirements Documents
- **TDD Generation**: Generate Technical Design Documents based on your PRD
- **Session Persistence**: Save and resume brainstorming sessions as Markdown files
- **Beautiful TUI**: Modern terminal interface built with Textual
- **Editable Prompts**: Customize AI behavior by editing markdown files in `prompts/`

## Requirements

- Python 3.11+
- [uv](https://docs.astral.sh/uv/) package manager
- Azure AI Foundry account with Kimi K2 Thinking model access

## Quick Start

### Option 1: Shell Script (Recommended)

```bash
# Clone the repository
git clone <repository-url>
cd startup

# Configure credentials
cp .env.example .env
# Edit .env with your Azure AI Foundry credentials

# Run the app (handles initialization automatically)
./run.sh
```

### Option 2: Docker

```bash
# Configure credentials
cp .env.example .env
# Edit .env with your Azure AI Foundry credentials

# Run with Docker Compose
docker compose up --build
```

### Option 3: Manual

```bash
# Install dependencies
uv sync

# Run the app
uv run startup
```

## Configuration

Create a `.env` file with your Azure AI Foundry credentials:

```bash
AZURE_AI_FOUNDRY_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_AI_FOUNDRY_API_KEY=your-api-key-here
AZURE_AI_FOUNDRY_MODEL=kimi-k2-thinking
```

## Customizing AI Behavior

Edit the markdown files in the `prompts/` directory to customize how the AI assists you:

- `prompts/prd_prompt.md` - PRD brainstorming system prompt
- `prompts/tdd_prompt.md` - TDD brainstorming system prompt

## Workflow

1. **Start a New Session**: Enter your project name
2. **PRD Brainstorming**: Chat with the AI to define requirements
3. **Finalize PRD**: Lock in requirements and proceed to technical design
4. **TDD Brainstorming**: Discuss implementation with PRD context
5. **Complete Session**: Save both documents to `sessions/`

## Project Structure

```
startup/
├── run.sh              # Run script with auto-initialization
├── Dockerfile          # Container build
├── docker-compose.yml  # Container orchestration
├── prompts/            # Editable AI prompts
│   ├── prd_prompt.md
│   └── tdd_prompt.md
├── templates/          # Document templates
├── sessions/           # Saved user sessions
├── test-sessions/      # Test session files (gitignored)
├── src/startup/        # Main package
├── tests/              # Unit and integration tests
```

## Development

```bash
# Run all tests
uv run pytest -v

# Run only unit tests (mocked AI API)
uv run pytest -m unit -v

# Run only integration tests (live AI API calls)
uv run pytest -m integration -v
```

## License

MIT
