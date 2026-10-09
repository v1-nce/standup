from functools import lru_cache

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from standup.config import provider_from_key, save_model_api_key, settings
from standup.core import llm
from standup.core.llm import ModelClient
from standup.core.models import Health, ModelCheck, ModelKey, ModelStatus
from standup.errors import (
    Busy,
    InvalidInput,
    NotConfigured,
    NotFound,
    StandupError,
    Upstream,
)

router = APIRouter()

STATUS = {NotFound: 404, InvalidInput: 400, Busy: 409, NotConfigured: 503, Upstream: 502}


async def handle_error(request: Request, exc: Exception) -> JSONResponse:
    status = next((code for kind, code in STATUS.items() if isinstance(exc, kind)), 500)
    return JSONResponse({"detail": str(exc)}, status_code=status)


@lru_cache(maxsize=1)
def get_client() -> ModelClient:
    return llm.from_settings()


@router.get("/health")
def health() -> Health:
    return Health(status="ok")


@router.get("/model")
def model_status() -> ModelStatus:
    provider = llm.active_provider()
    return ModelStatus(
        provider=provider if provider in llm.PROVIDERS else None,
        model=llm.active_model() or "",
        configured=provider in llm.PROVIDERS,
        via_gateway=bool(settings.model_base_url or settings.llm_base_url),
        models=llm.MODEL_CATALOG.get(provider, []),
    )


async def _ping(client: ModelClient) -> str:
    # No max_tokens: a thinking model spends a small cap before it answers and reads as a dead key.
    return await client.text("Reply with the single word: ready")


async def _verify(key: str) -> None:
    """One tiny call with the pasted key before it is saved. The GUI has no screen to replace a key
    once one is configured, so a mistyped key must be refused here, not discovered in every chat."""
    previous = settings.model_api_key
    # ponytail: the shared settings carry the candidate key for one call; this only runs at first-run
    # setup, before anything else is using the model.
    settings.model_api_key = key
    try:
        client = llm.from_settings()
        try:
            await _ping(client)
        finally:
            await client.aclose()
    except StandupError as refused:
        raise InvalidInput(f"That key did not work: {refused}") from refused
    finally:
        settings.model_api_key = previous


@router.post("/model/key")
async def set_model_key(body: ModelKey) -> ModelStatus:
    """Save a pasted key to the user's .env and apply it, so first-run setup never opens a file."""
    key = body.api_key.strip()
    if not key:
        raise InvalidInput("Paste a model API key.")
    if provider_from_key(key) is None:
        raise InvalidInput(
            "Could not detect the provider from that key. Use an Anthropic (sk-ant-...), "
            "Gemini (AIza...), or OpenAI (sk-...) key."
        )
    await _verify(key)
    save_model_api_key(key)
    get_client.cache_clear()
    return model_status()


@router.post("/model/check")
async def model_check() -> ModelCheck:
    reply = await _ping(get_client())
    return ModelCheck(ok=True, reply=reply.strip())
