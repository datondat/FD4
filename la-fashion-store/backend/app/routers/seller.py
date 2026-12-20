from fastapi import APIRouter, Depends, File, Form, UploadFile

from ..schemas import Product
from ..services.auth import seller_or_admin
from ..services.store import store_service

router = APIRouter(prefix="/api/seller", tags=["Người bán"])


@router.get("/products")
def seller_products(user: dict = Depends(seller_or_admin)):
    return store_service.seller_products(user)


@router.post("/products", response_model=Product, status_code=201)
async def seller_create_product(name: str = Form(...), category_id: int = Form(...), price: float = Form(...), stock: int = Form(0), description: str = Form(""), image: UploadFile = File(...), user: dict = Depends(seller_or_admin)):
    class ProductForm:
        pass
    form = ProductForm()
    form.name, form.category_id, form.price, form.stock, form.description = name, category_id, price, stock, description
    return await store_service.create_product_with_image(form, image, user)


@router.post("/products/{product_id}/image", response_model=Product)
async def seller_replace_product_image(product_id: int, image: UploadFile = File(...), user: dict = Depends(seller_or_admin)):
    return await store_service.replace_product_image(product_id, image, user)
