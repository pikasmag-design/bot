from typing import List, Optional

from pydantic import BaseModel, Field


class AuthRegister(BaseModel):
    full_name: str
    organization_name: Optional[str] = None
    is_private: bool = False
    phone: str
    delivery_address: str
    work_time: str
    email: Optional[str] = None
    password: str


class AuthLogin(BaseModel):
    phone: str
    password: str


class AuthRecover(BaseModel):
    phone: str


class AccessRequest(BaseModel):
    owner_phone: str
    requester_phone: str


class SearchParseRequest(BaseModel):
    text: str


class SearchMatchItem(BaseModel):
    raw: str
    qty: int = Field(default=1, ge=1)


class SearchMatchRequest(BaseModel):
    items: List[SearchMatchItem]


class OrderItemCreate(BaseModel):
    product_id: str
    qty: int = Field(default=1, ge=1)


class OrderCreate(BaseModel):
    org_id: str
    items: List[OrderItemCreate]
    delivery_date: Optional[str] = None
