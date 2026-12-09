from fastapi import APIRouter

from app.api.v1.endpoints import (
    ai_assistant,
    analytics,
    auth,
    consumption,
    expiry,
    forecasting,
    hospitals,
    inventory,
    medicines,
    network_map,
    notifications,
    settings,
    simulation,
    transfers,
    users,
)
from app.api.v1 import procurement

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(hospitals.router, prefix="/hospitals", tags=["hospitals"])
api_router.include_router(medicines.router, prefix="/medicines", tags=["medicines"])
api_router.include_router(inventory.router, prefix="/inventory", tags=["inventory"])
api_router.include_router(consumption.router, prefix="/consumption", tags=["consumption"])
api_router.include_router(forecasting.router, tags=["forecasting"])
api_router.include_router(transfers.router, prefix="/transfers", tags=["transfers"])
api_router.include_router(expiry.router, prefix="/expiry", tags=["expiry"])
api_router.include_router(procurement.router, prefix="/procurement", tags=["procurement"])
api_router.include_router(simulation.router, prefix="/simulations", tags=["simulations"])
api_router.include_router(network_map.router, prefix="/network-map", tags=["network-map"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["analytics"])
api_router.include_router(ai_assistant.router, prefix="/ai/assistant", tags=["ai-assistant"])
api_router.include_router(notifications.router, prefix="/notifications", tags=["notifications"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(settings.router, prefix="/settings", tags=["settings"])