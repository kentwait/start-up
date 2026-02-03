FROM python:3.13-slim

WORKDIR /app

# Install uv
RUN pip install uv

# Copy project files
COPY pyproject.toml uv.lock README.md ./
COPY src/ ./src/
COPY templates/ ./templates/
COPY prompts/ ./prompts/

# Create sessions directory
RUN mkdir -p sessions

# Install dependencies
RUN uv sync --frozen

# Set environment variables (these should be overridden at runtime)
ENV AZURE_AI_FOUNDRY_ENDPOINT=""
ENV AZURE_AI_FOUNDRY_API_KEY=""
ENV AZURE_AI_FOUNDRY_MODEL="kimi-k2-thinking"

# Run the application
CMD ["uv", "run", "startup"]
