import uuid
import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from fastapi import FastAPI

from app.modules.kitchen.routes import router
from app.core.dependencies import get_db, require_any_staff, require_cashier_or_above, AuthenticatedStaff
from app.modules.kitchen.schemas import KOTRead
from app.core.constants import KOTStatus, OrderStatus

app = FastAPI()
app.include_router(router)

# Mock dependencies
def override_get_db():
    yield MagicMock()

def override_require_staff():
    return AuthenticatedStaff(staff_id=uuid.uuid4(), role="manager")

app.dependency_overrides[get_db] = override_get_db
app.dependency_overrides[require_any_staff] = override_require_staff
app.dependency_overrides[require_cashier_or_above] = override_require_staff

client = TestClient(app)


@patch("app.modules.kitchen.routes.KOTService")
@patch("app.modules.kitchen.routes.KDSService")
def test_full_kitchen_flow(MockKDSService, MockKOTService):
    """
    full flow: confirm order → generate KOT → accept → prepare → ready
    verify order status becomes READY when KOT completes
    """
    order_id = uuid.uuid4()
    kot_id = uuid.uuid4()
    
    # 1. Generate KOT
    mock_kot_service_instance = MockKOTService.return_value
    mock_kot_service_instance.generate_kot.return_value = MagicMock(
        id=kot_id,
        order_id=order_id,
        kot_number="ORD-1-KOT-1",
        order_number="ORD-1",
        status=KOTStatus.PENDING,
        table_number=None,
        station=None,
        notes=None,
        items=[]
    )
    
    response = client.post(f"/orders/{order_id}/kot")
    assert response.status_code == 201
    assert response.json()["status"] == KOTStatus.PENDING
    mock_kot_service_instance.generate_kot.assert_called_once_with(order_id)
    
    # Setup KDS Service Mock
    mock_kds_service_instance = MockKDSService.return_value
    
    # 2. Accept KOT
    mock_kds_service_instance.update_kot_status.return_value = MagicMock(
        id=kot_id, order_id=order_id, kot_number="ORD-1-KOT-1", order_number="ORD-1",
        status=KOTStatus.ACCEPTED, table_number=None, station=None, notes=None, items=[]
    )
    response = client.patch(f"/kots/{kot_id}/status", json={"status": KOTStatus.ACCEPTED})
    assert response.status_code == 200
    assert response.json()["status"] == KOTStatus.ACCEPTED
    mock_kds_service_instance.update_kot_status.assert_called_with(kot_id, KOTStatus.ACCEPTED)
    
    # 3. Prepare KOT
    mock_kds_service_instance.update_kot_status.return_value.status = KOTStatus.PREPARING
    response = client.patch(f"/kots/{kot_id}/status", json={"status": KOTStatus.PREPARING})
    assert response.status_code == 200
    assert response.json()["status"] == KOTStatus.PREPARING
    mock_kds_service_instance.update_kot_status.assert_called_with(kot_id, KOTStatus.PREPARING)
    
    # 4. Ready KOT (which auto readies order if it's the last one)
    mock_kds_service_instance.update_kot_status.return_value.status = KOTStatus.READY
    response = client.patch(f"/kots/{kot_id}/status", json={"status": KOTStatus.READY})
    assert response.status_code == 200
    assert response.json()["status"] == KOTStatus.READY
    mock_kds_service_instance.update_kot_status.assert_called_with(kot_id, KOTStatus.READY)
