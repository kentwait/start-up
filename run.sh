#!/bin/bash
# StartUp - PRD/TDD Generator TUI
# Run script with automatic initialization

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}🚀 StartUp - PRD/TDD Generator${NC}"
echo ""

# Check if uv is installed
if ! command -v uv &> /dev/null; then
    echo -e "${YELLOW}⚠️  uv not found. Installing uv...${NC}"
    curl -LsSf https://astral.sh/uv/install.sh | sh
    export PATH="$HOME/.local/bin:$PATH"
fi

# Check for .env file
if [ ! -f ".env" ]; then
    if [ -f ".env.example" ]; then
        echo -e "${YELLOW}⚠️  No .env file found. Creating from .env.example...${NC}"
        cp .env.example .env
        echo -e "${RED}❌ Please edit .env with your Azure AI Foundry credentials before running.${NC}"
        echo ""
        echo "Required environment variables:"
        echo "  AZURE_AI_FOUNDRY_ENDPOINT=<your endpoint URL>"
        echo "  AZURE_AI_FOUNDRY_API_KEY=<your API key>"
        echo "  AZURE_AI_FOUNDRY_MODEL=kimi-k2-thinking"
        echo ""
        exit 1
    else
        echo -e "${RED}❌ No .env or .env.example file found.${NC}"
        exit 1
    fi
fi

# Create sessions directory if it doesn't exist
mkdir -p sessions

# Check if virtual environment exists, if not sync dependencies
if [ ! -d ".venv" ]; then
    echo -e "${YELLOW}📦 First run detected. Installing dependencies...${NC}"
    uv sync
fi

# Run the application
echo -e "${GREEN}✅ Starting application...${NC}"
echo ""
uv run startup
