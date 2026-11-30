import os

from langchain.chat_models import init_chat_model
from langchain_core.language_models import BaseChatModel

from app.config import get_settings

settings = get_settings()


def get_llm() -> BaseChatModel:
    model = settings.llm_model
    provider = settings.llm_provider

    if provider == "moonshot":
        return init_chat_model(
            model=model,
            model_provider="openai",
            api_key=settings.moonshot_api_key,
            base_url=settings.moonshot_base_url,
            temperature=1,
            max_retries=3,
        )

    return init_chat_model(model=model, model_provider=provider, temperature=0)
