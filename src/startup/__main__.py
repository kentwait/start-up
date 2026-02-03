"""Entry point for the StartUp application."""

import sys

from startup.ai_provider import validate_ai_config
from startup.app import run_app


def main() -> None:
    """Main entry point for the StartUp CLI."""
    # Validate AI configuration
    if not validate_ai_config():
        print("Error: Missing required environment variables.")
        print()
        print("Please ensure you have a .env file with:")
        print("  AZURE_AI_FOUNDRY_ENDPOINT=<your endpoint URL>")
        print("  AZURE_AI_FOUNDRY_API_KEY=<your API key>")
        print("  AZURE_AI_FOUNDRY_MODEL=kimi-k2-thinking")
        print()
        print("See .env.example for a template.")
        sys.exit(1)

    # Run the TUI application
    run_app()


if __name__ == "__main__":
    main()
