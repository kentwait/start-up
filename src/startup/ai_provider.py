"""AI provider configuration for Azure AI Foundry with Kimi K2 Thinking."""

import os
from typing import Optional, Union

from dotenv import load_dotenv
from openai import AsyncOpenAI
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider

# Load environment variables from .env file
load_dotenv()


class AIProviderConfig:
    """Configuration for the AI provider."""

    def __init__(
        self,
        endpoint: Optional[str] = None,
        api_key: Optional[str] = None,
        model_name: Optional[str] = None,
    ):
        raw_endpoint = endpoint or os.getenv("AZURE_AI_FOUNDRY_ENDPOINT")
        self.api_key = api_key or os.getenv("AZURE_AI_FOUNDRY_API_KEY")
        self.model_name = model_name or os.getenv(
            "AZURE_AI_FOUNDRY_MODEL", "kimi-k2-thinking"
        )

        if not raw_endpoint:
            raise ValueError(
                "AZURE_AI_FOUNDRY_ENDPOINT environment variable is required"
            )
        
        # Ensure endpoint is correctly formatted for pydantic-ai / openai client
        # The openai client used by pydantic-ai appends /chat/completions to the base_url.
        endpoint = raw_endpoint.split("?")[0].rstrip("/")
        
        # Strip trailing path components that the client will append anyway
        # We need to find the actual base domain part
        if ".services.ai.azure.com" in endpoint:
            # Azure AI Foundry project-based endpoint
            # It should be https://{name}.services.ai.azure.com/openai/v1/
            base = endpoint.split(".services.ai.azure.com")[0]
            self.endpoint = f"{base}.services.ai.azure.com/openai/v1/"
        elif ".inference.ai.azure.com" in endpoint:
            # Azure AI Inference (MaaS) endpoint
            # It should be https://{name}.inference.ai.azure.com/v1/
            base = endpoint.split(".inference.ai.azure.com")[0]
            self.endpoint = f"{base}.inference.ai.azure.com/v1/"
        else:
            # Generic cleanup
            for suffix in ["/chat/completions", "/completions", "/chat", "/v1", "/openai/v1"]:
                if endpoint.endswith(suffix):
                    endpoint = endpoint[:-len(suffix)]
                    break
            self.endpoint = f"{endpoint.rstrip('/')}/"

        if not self.endpoint:
            raise ValueError(
                "AZURE_AI_FOUNDRY_ENDPOINT environment variable is required"
            )
        if not self.api_key:
            raise ValueError("AZURE_AI_FOUNDRY_API_KEY environment variable is required")

    def get_openai_client(self) -> AsyncOpenAI:
        """Create an async OpenAI client configured for Azure AI Foundry."""
        return AsyncOpenAI(
            base_url=self.endpoint,
            api_key=self.api_key,
        )

    def get_model_string(self) -> str:
        """Get the model string for use with pydantic-ai Agent."""
        # Return a model string that pydantic-ai can use
        return f"openai:{self.model_name}"

    def get_provider(self) -> OpenAIProvider:
        """Create an Azure OpenAI provider for pydantic-ai."""
        return OpenAIProvider(
            base_url=self.endpoint,
            api_key=self.api_key,
        )

    def get_model(self) -> OpenAIChatModel:
        """Get the model for use with pydantic-ai Agent."""
        return OpenAIChatModel(
            self.model_name,
            provider=self.get_provider(),
        )


def get_ai_config() -> AIProviderConfig:
    """Get the default AI provider configuration from environment variables."""
    return AIProviderConfig()


def validate_ai_config() -> bool:
    """Validate that all required AI configuration is present."""
    try:
        get_ai_config()
        return True
    except ValueError:
        return False
