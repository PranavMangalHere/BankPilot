from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import LoanType
from app.schemas.product import ProductListOut, ProductOut
from app.utils.db_helpers import (
    get_all_active_products,
    get_product_by_id,
    get_products_by_type,
)

router = APIRouter(prefix="/api/products", tags=["Products"])


@router.get("", response_model=ProductListOut)
def list_products(loan_type: LoanType | None = None, db: Session = Depends(get_db)):
    products = (
        get_products_by_type(db, loan_type) if loan_type else get_all_active_products(db)
    )
    return {"count": len(products), "products": products}


@router.get("/{product_id}", response_model=ProductOut)
def read_product(product_id: int, db: Session = Depends(get_db)):
    product = get_product_by_id(db, product_id)
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return product
