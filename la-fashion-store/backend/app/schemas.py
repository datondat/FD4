"""Validated API request and response models."""
from typing import Optional
from pydantic import BaseModel, Field


class ProductIn(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    category_id: int = Field(ge=0, le=9)
    price: float = Field(ge=0)
    description: str = Field(default="", max_length=2000)
    image_url: str = Field(default="", max_length=1000)
    stock: int = Field(default=0, ge=0)


class Product(ProductIn):
    id: int
    category: str
    seller_id: Optional[int] = None
    average_rating: float = 0
    review_count: int = 0
    similarity: Optional[float] = None


class RegisterIn(BaseModel):
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=1, max_length=120)


class LoginIn(BaseModel):
    email: str
    password: str


class PasswordRecoveryIn(BaseModel):
    email: str = Field(min_length=5, max_length=254)
    recovery_code: str = Field(min_length=20, max_length=100)
    new_password: str = Field(min_length=8, max_length=128)


class ReviewIn(BaseModel):
    rating: int = Field(ge=1, le=5)
    comment: str = Field(default="", max_length=1000)


class ReplyIn(BaseModel):
    seller_reply: str = Field(min_length=1, max_length=1000)


class OrderLineIn(BaseModel):
    product_id: int = Field(gt=0)
    quantity: int = Field(gt=0, le=99)


class CheckoutIn(BaseModel):
    items: list[OrderLineIn] = Field(min_length=1, max_length=50)
    shipping_address: str = Field(min_length=5, max_length=500)
    phone: str = Field(min_length=8, max_length=24)
