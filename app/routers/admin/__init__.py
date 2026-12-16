"""Administrace."""
from fastapi import APIRouter, Depends
from fastapi.responses import RedirectResponse

from app.dependencies import nacti_hlavicku, require_role
from app.routers.admin import ciselniky, objednavky, produkty, sklad, sluzby, uzivatele

router = APIRouter(
    prefix="/admin",
    tags=["Administrace"],
    dependencies=[Depends(nacti_hlavicku), Depends(require_role("spravce", "admin"))],   # administrace pro správce a admina
)


@router.get("", include_in_schema=False)
def admin_uvod():
    return RedirectResponse("/admin/produkty", status_code=303)


for cast in (produkty, ciselniky, sklad, objednavky, uzivatele, sluzby):
    router.include_router(cast.router)
