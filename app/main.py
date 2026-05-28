import logging

from fastapi import FastAPI

from app.routers import departments

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s — %(message)s",
)

app = FastAPI(
    title="Org Structure API",
    description="API для управления организационной структурой (подразделения и сотрудники)",
    version="1.0.0",
)

app.include_router(departments.router)


@app.get("/health")
def health():
    return {"status": "ok"}
