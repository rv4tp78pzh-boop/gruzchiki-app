from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import executors, orders, payments

app = FastAPI(title="Gruzchiki Tashkent API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(orders.router)
app.include_router(executors.router)
app.include_router(payments.router)


@app.get("/health")
async def health():
    return {"status": "ok"}
