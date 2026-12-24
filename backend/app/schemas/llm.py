from pydantic import BaseModel, Field


class ProviderCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    provider_type: str = "ollama"
    base_url: str = "http://localhost:11434"
    model: str = Field(min_length=1, max_length=255)


class ProviderResponse(BaseModel):
    id: str
    name: str
    provider_type: str
    base_url: str
    model: str
    enabled: bool

    model_config = {"from_attributes": True}


class ProviderTestRequest(BaseModel):
    provider_id: str | None = None
    base_url: str | None = None
    model: str | None = None


class GenerateRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=100_000)
    provider_id: str | None = None
    model: str | None = None


class UsageResponse(BaseModel):
    id: str
    provider_type: str
    model: str
    operation: str
    input_tokens: int | None
    output_tokens: int | None
    estimated_cost: float
