from fastapi import APIRouter, Header, Request
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import Depends

from app.database import get_db
from app.services import click, payme

router = APIRouter(prefix="/payments", tags=["payments"])


@router.post("/payme")
async def payme_webhook(request: Request, authorization: str | None = Header(default=None), db: AsyncSession = Depends(get_db)):
    body = await request.json()

    if not payme.check_auth(authorization):
        return JSONResponse({"error": {"code": payme.ERR_UNAUTHORIZED, "message": "Неавторизован"}})

    method = body.get("method")
    params = body.get("params", {})
    result = await payme.handle_method(db, method, params)
    return JSONResponse({"id": body.get("id"), **result})


@router.post("/click/prepare")
async def click_prepare(request: Request, db: AsyncSession = Depends(get_db)):
    form = await request.form()
    result = await click.prepare(db, dict(form))
    return JSONResponse(result)


@router.post("/click/complete")
async def click_complete(request: Request, db: AsyncSession = Depends(get_db)):
    form = await request.form()
    result = await click.complete(db, dict(form))
    return JSONResponse(result)
