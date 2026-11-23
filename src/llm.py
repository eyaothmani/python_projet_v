"""Create the chat model from .env, so the provider can change without touching the code.

LLM_PROVIDER=openai  -> any OpenAI-compatible API (Groq, Gemini, OpenRouter, Ollama...)
LLM_PROVIDER=bedrock -> Amazon Bedrock (AWS credentials come from `aws configure`)

ENV_FILE selects another settings file (default ".env"), e.g. ENV_FILE=.env.gemini to compare two LLMs.
"""
import os

from dotenv import load_dotenv
from langchain_core.language_models.chat_models import BaseChatModel

from src.config import ROOT_DIR

load_dotenv(ROOT_DIR / os.getenv("ENV_FILE", ".env"))


def get_llm(temperature: float = 0.0) -> BaseChatModel:
    """Return the configured chat model (temperature 0 for reproducible answers)."""
    load_dotenv(ROOT_DIR / os.getenv("ENV_FILE", ".env"))  # again: a .env created after start-up is read
    provider = os.getenv("LLM_PROVIDER", "openai").lower()
    model = os.getenv("LLM_MODEL")
    if not model:
        raise RuntimeError("LLM_MODEL is not set. Copy .env.example to .env and fill it in.")

    if provider == "openai":
        from langchain_openai import ChatOpenAI

        if not os.getenv("LLM_API_KEY"):
            raise RuntimeError("LLM_API_KEY is not set in .env.")
        return ChatOpenAI(
            model=model,
            api_key=os.getenv("LLM_API_KEY"),
            base_url=os.getenv("LLM_BASE_URL") or None,
            temperature=temperature,
            max_retries=6,  # free tiers have rate limits: retry with backoff on HTTP 429
        )
    if provider == "bedrock":
        from langchain_aws import ChatBedrockConverse

        return ChatBedrockConverse(
            model=model,
            region_name=os.getenv("AWS_REGION", "us-east-1"),
            temperature=temperature,
        )
    raise RuntimeError(f"Unknown LLM_PROVIDER {provider!r}: use 'openai' or 'bedrock'.")
