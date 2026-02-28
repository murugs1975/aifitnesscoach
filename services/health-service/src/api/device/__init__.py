"""Device ingestion API routes."""

from fastapi import APIRouter

from src.api.device.sources import router as sources_router
from src.api.device.device_types import router as device_types_router
from src.api.device.user_devices import router as user_devices_router
from src.api.device.overview import router as overview_router
from src.api.device.activity import router as activity_router
from src.api.device.sleep import router as sleep_router
from src.api.device.vitals import router as vitals_router
from src.api.device.sync import router as sync_router
from src.api.device.jobs import router as jobs_router
from src.api.device.staging import router as staging_router
from src.api.device.upload import router as upload_router

router = APIRouter(prefix="/device")
router.include_router(sources_router)
router.include_router(device_types_router)
router.include_router(user_devices_router)
router.include_router(overview_router)
router.include_router(activity_router)
router.include_router(sleep_router)
router.include_router(vitals_router)
router.include_router(sync_router)
router.include_router(jobs_router)
router.include_router(staging_router)
router.include_router(upload_router)
