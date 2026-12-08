from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Response

from ..database import database
from ..schemas import Product, ProductIn, ReplyIn, ReviewIn
from ..services.auth import current_user, seller_or_admin
from ..services.store import store_service

router = APIRouter(prefix="/api", tags=["Sản phẩm và đánh giá"])


@router.get("/categories")
def categories():
    from ai.train import LABELS
    return [{"id": index, "name": name} for index, name in LABELS.items()]


@router.get("/products", response_model=list[Product])
def list_products(category_id: Optional[int] = None, q: Optional[str] = None, limit: int = 100, offset: int = 0):
    return store_service.products(category_id, q, limit, offset)


@router.post("/products", response_model=Product, status_code=201)
def create_product(item: ProductIn, user: dict = Depends(seller_or_admin)):
    return store_service.create_product(item, user)


@router.put("/products/{product_id}", response_model=Product)
def update_product(product_id: int, item: ProductIn, user: dict = Depends(seller_or_admin)):
    return store_service.update_product(product_id, item, user)


@router.delete("/products/{product_id}", status_code=204)
def delete_product(product_id: int, user: dict = Depends(seller_or_admin)):
    store_service.delete_product(product_id, user)
    return Response(status_code=204)


@router.get("/products/{product_id}/reviews")
def list_reviews(product_id: int):
    return store_service.reviews(product_id)


@router.post("/products/{product_id}/reviews", status_code=201)
def save_review(product_id: int, body: ReviewIn, user: dict = Depends(current_user)):
    return store_service.save_review(product_id, body, user)


@router.put("/reviews/{review_id}/reply")
def reply_review(review_id: int, body: ReplyIn, user: dict = Depends(seller_or_admin)):
    return store_service.reply_review(review_id, body, user)
