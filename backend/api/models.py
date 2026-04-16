from pydantic import BaseModel


class LoginRequest(BaseModel):
    username: str
    password: str


class QueryRequest(BaseModel):
    query: str


class CreateUserRequest(BaseModel):
    username: str
    password: str
    role: str


class QueryResponse(BaseModel):
    answer: str
    sources: list[dict]
    route: str | None
    collections_searched: list[str] | None
    guardrail_triggered: bool
    guardrail_type: str | None
    output_warnings: list[str]
