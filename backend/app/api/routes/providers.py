import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.integrations.llm.ollama_client import generate_ollama, test_ollama
from app.models.llm_provider import LLMProvider
from app.models.llm_usage import LLMUsage
from app.models.user import User
from app.schemas.llm import (
    GenerateRequest,
    ProviderCreate,
    ProviderResponse,
    ProviderTestRequest,
    UsageResponse,
)

router = APIRouter(prefix="/api", tags=["llm"])


@router.get("/providers", response_model=list[ProviderResponse])
async def list_providers(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[LLMProvider]:
    result = await db.execute(
        select(LLMProvider).where(LLMProvider.owner_id == user.id).order_by(LLMProvider.created_at.desc())
    )
    return list(result.scalars())


@router.post("/providers", response_model=ProviderResponse, status_code=status.HTTP_201_CREATED)
async def create_provider(
    payload: ProviderCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> LLMProvider:
    if payload.provider_type.lower() != "ollama":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only the Ollama provider is implemented in this milestone.",
        )
    provider = LLMProvider(
        owner_id=user.id,
        name=payload.name,
        provider_type="ollama",
        base_url=payload.base_url.rstrip("/"),
        model=payload.model,
    )
    db.add(provider)
    await db.commit()
    await db.refresh(provider)
    return provider


async def resolve_provider(
    db: AsyncSession,
    user: User,
    provider_id: str | None,
    base_url: str | None,
    model: str | None,
) -> tuple[str | None, str | None]:
    if provider_id:
        result = await db.execute(
            select(LLMProvider).where(LLMProvider.id == provider_id, LLMProvider.owner_id == user.id)
        )
        provider = result.scalar_one_or_none()
        if provider is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Provider not found")
        return provider.base_url, model or provider.model
    return base_url, model


@router.post("/providers/test")
async def test_provider(
    payload: ProviderTestRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    base_url, model = await resolve_provider(db, user, payload.provider_id, payload.base_url, payload.model)
    try:
        return await test_ollama(base_url, model)
    except (httpx.HTTPError, ValueError) as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc


@router.post("/providers/generate")
async def generate(
    payload: GenerateRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    base_url, model = await resolve_provider(db, user, payload.provider_id, None, payload.model)
    try:
        result = await generate_ollama(payload.prompt, base_url, model)
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc

    usage = LLMUsage(
        owner_id=user.id,
        provider_id=payload.provider_id,
        provider_type="ollama",
        model=result["model"],
        operation="generate",
        input_tokens=result["prompt_tokens"],
        output_tokens=result["completion_tokens"],
        estimated_cost=0,
    )
    db.add(usage)
    await db.commit()
    return result


@router.get("/usage", response_model=list[UsageResponse])
async def usage(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[LLMUsage]:
    result = await db.execute(
        select(LLMUsage).where(LLMUsage.owner_id == user.id).order_by(LLMUsage.created_at.desc()).limit(100)
    )
    records = list(result.scalars())
    for record in records:
        record.estimated_cost = float(record.estimated_cost or 0)
    return records
