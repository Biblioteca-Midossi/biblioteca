from pydantic import BaseModel


class LoginRequest(BaseModel):
    # accepts either a username or an email
    login: str
    password: str


# ─── Role & Permission Models ────────────────────────────────────────────────


class RoleOut(BaseModel):
    id: int
    name: str
    display_name: str
    position: int
    color: str
    permissions: list[str] = []


class PermissionOut(BaseModel):
    id: int
    name: str
    display_name: str
    group_name: str
