"""Root API router."""

from fastapi import APIRouter

from app.api.routes.health import router as health_router
from app.modules.accounts.router import router as accounts_router
from app.modules.approvals.router import router as approvals_router
from app.modules.customers.router import router as customers_router
from app.modules.transactions.router import router as transactions_router

api_router = APIRouter()
api_router.include_router(health_router, tags=["Health"])
api_router.include_router(customers_router)
api_router.include_router(accounts_router)
api_router.include_router(transactions_router)
api_router.include_router(approvals_router)
