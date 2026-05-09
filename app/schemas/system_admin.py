from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class AdminUserBase(BaseModel):
    username: str
    real_name: str = ""
    is_active: bool = True
    remark: str | None = None


class AdminUserCreate(AdminUserBase):
    password: str


class AdminUserUpdate(BaseModel):
    username: str | None = None
    real_name: str | None = None
    is_active: bool | None = None
    remark: str | None = None
    password: str | None = None


class AdminUserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    real_name: str
    is_active: bool
    remark: str | None = None
    role_ids: list[int] = Field(default_factory=list)
    role_names: list[str] = Field(default_factory=list)


class RoleBase(BaseModel):
    code: str
    name: str
    is_active: bool = True
    remark: str | None = None


class RoleCreate(RoleBase):
    pass


class RoleUpdate(BaseModel):
    code: str | None = None
    name: str | None = None
    is_active: bool | None = None
    remark: str | None = None


class RoleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    is_active: bool
    remark: str | None = None
    user_count: int = 0


class UserRoleBindingUpdate(BaseModel):
    role_ids: list[int] = Field(default_factory=list)

