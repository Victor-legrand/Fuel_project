from fastapi import APIRouter, status
from sqlmodel import select

from app.api.deps import CurrentUser, SessionDep
from app.models.entities import Product
from app.schemas.schemas import ProductCreate, ProductOut

router = APIRouter(prefix="/products", tags=["products"])


@router.get("", response_model=list[ProductOut])
def list_products(user: CurrentUser, session: SessionDep) -> list[ProductOut]:
    """Bibliothèque : produits de base + produits créés par l'utilisateur."""
    products = session.exec(
        select(Product).where(
            (Product.created_by_user_id == None) | (Product.created_by_user_id == user.id)  # noqa: E711
        )
    ).all()
    return [ProductOut(**p.model_dump()) for p in products]


@router.post("", response_model=ProductOut, status_code=status.HTTP_201_CREATED)
def create_product(body: ProductCreate, user: CurrentUser, session: SessionDep) -> ProductOut:
    product = Product(**body.model_dump(), created_by_user_id=user.id)
    session.add(product)
    session.commit()
    session.refresh(product)
    return ProductOut(**product.model_dump())
