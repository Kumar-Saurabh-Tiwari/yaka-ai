from pydantic import BaseModel, Field


class TargetCreate(BaseModel):
    kind: str = Field(pattern="^(codebase|repository|web|api_spec)$")
    locator: str = Field(min_length=1, max_length=2048)
    authorization_confirmed: bool
    owner_reference: str = Field(min_length=1, max_length=255)
    scope: dict = Field(default_factory=dict)


class TargetResponse(BaseModel):
    id: str
    project_id: str
    kind: str
    locator: str
    authorization_confirmed: bool
    owner_reference: str

    model_config = {"from_attributes": True}


class AssessmentCreate(BaseModel):
    target_id: str
    mode: str = Field(pattern="^(Quick|Standard|Deep)$")


class AssessmentResponse(BaseModel):
    id: str
    project_id: str
    target_id: str
    mode: str
    status: str
    progress: int

    model_config = {"from_attributes": True}


class FindingResponse(BaseModel):
    id: str
    assessment_id: str
    title: str
    description: str
    severity: str
    confidence: float
    verification_status: str
    evidence: str
    file_path: str | None
    line: int | None
    cwe: str | None
    owasp: str | None

    model_config = {"from_attributes": True}
