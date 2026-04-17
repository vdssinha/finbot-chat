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


class CreateRoleRequest(BaseModel):
    name: str
    accessible_collections: list[str]


class CreateCollectionRequest(BaseModel):
    name: str
    accessible_by_roles: list[str]


class UpdateUserRequest(BaseModel):
    username: str
    role: str


class UpdateRoleRequest(BaseModel):
    accessible_collections: list[str]


class UpdateCollectionRequest(BaseModel):
    accessible_by_roles: list[str]


class QueryResponse(BaseModel):
    answer: str
    sources: list[dict]
    route: str | None
    collections_searched: list[str] | None
    guardrail_triggered: bool
    guardrail_type: str | None
    output_warnings: list[str]
