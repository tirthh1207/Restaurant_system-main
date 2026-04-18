import uuid
import pytest
from unittest.mock import MagicMock

from app.core.constants import OrderStatus, KOTStatus
from app.modules.kitchen.kds_service import KDSService
from app.modules.orders.models import Order
from app.modules.kitchen.models import KOT, KOTItem


@pytest.fixture
def mock_db():
    return MagicMock()


@pytest.fixture
def mock_order_repo():
    return MagicMock()


@pytest.fixture
def mock_kot_repo():
    return MagicMock()


@pytest.fixture
def kds_service(mock_db, mock_order_repo, mock_kot_repo):
    service = KDSService(mock_db)
    service.order_repo = mock_order_repo
    service.repo = mock_kot_repo
    return service


def test_valid_kot_transitions(kds_service, mock_kot_repo, mock_db):
    """valid KOT transitions: PENDING → ACCEPTED → PREPARING → READY"""
    kot_id = uuid.uuid4()
    
    # 1. PENDING -> ACCEPTED
    kot = KOT(id=kot_id, status=KOTStatus.PENDING)
    mock_kot_repo.get_by_id.return_value = kot
    kds_service.update_kot_status(kot_id, KOTStatus.ACCEPTED)
    assert kot.status == KOTStatus.ACCEPTED
    
    # 2. ACCEPTED -> PREPARING
    kds_service.update_kot_status(kot_id, KOTStatus.PREPARING)
    assert kot.status == KOTStatus.PREPARING
    
    # 3. PREPARING -> READY
    mock_kot_repo.all_kots_ready.return_value = False
    kds_service.update_kot_status(kot_id, KOTStatus.READY)
    assert kot.status == KOTStatus.READY


def test_invalid_transition_pending_to_ready(kds_service, mock_kot_repo):
    """invalid transition PENDING → READY (skipping) → raises ValueError"""
    kot_id = uuid.uuid4()
    kot = KOT(id=kot_id, status=KOTStatus.PENDING)
    mock_kot_repo.get_by_id.return_value = kot
    
    with pytest.raises(ValueError, match="Cannot transition KOT from 'PENDING' to 'READY'"):
        kds_service.update_kot_status(kot_id, KOTStatus.READY)


def test_mark_all_items_ready_auto_ready_kot(kds_service, mock_kot_repo, mock_db):
    """mark all items ready → KOT auto becomes READY"""
    kot_id = uuid.uuid4()
    item1 = KOTItem(id=uuid.uuid4(), is_ready=False)
    item2 = KOTItem(id=uuid.uuid4(), is_ready=False)
    kot = KOT(id=kot_id, status=KOTStatus.PREPARING, items=[item1, item2], order_id=uuid.uuid4())
    mock_kot_repo.get_by_id.return_value = kot
    
    # Assuming not all KOTs for order are ready yet
    mock_kot_repo.all_kots_ready.return_value = False
    
    kds_service.mark_items_ready(kot_id, [item1.id, item2.id])
    
    assert item1.is_ready is True
    assert item2.is_ready is True
    assert kot.status == KOTStatus.READY
    mock_db.commit.assert_called()


def test_all_kots_ready_auto_order_ready(kds_service, mock_kot_repo, mock_order_repo, mock_db):
    """all KOTs ready → order auto becomes READY"""
    kot_id = uuid.uuid4()
    order_id = uuid.uuid4()
    
    kot = KOT(id=kot_id, status=KOTStatus.PREPARING, order_id=order_id)
    mock_kot_repo.get_by_id.return_value = kot
    
    order = Order(id=order_id, status=OrderStatus.PREPARING)
    mock_order_repo.get_by_id.return_value = order
    
    # Mock that this is the last KOT to become ready
    mock_kot_repo.all_kots_ready.return_value = True
    
    kds_service.update_kot_status(kot_id, KOTStatus.READY)
    
    assert kot.status == KOTStatus.READY
    assert order.status == OrderStatus.READY


def test_mark_items_from_wrong_kot_raises_error(kds_service, mock_kot_repo):
    """mark items from wrong KOT → raises ValueError"""
    kot_id = uuid.uuid4()
    valid_item = KOTItem(id=uuid.uuid4(), is_ready=False)
    kot = KOT(id=kot_id, status=KOTStatus.ACCEPTED, items=[valid_item])
    mock_kot_repo.get_by_id.return_value = kot
    
    wrong_item_id = uuid.uuid4()
    
    with pytest.raises(ValueError, match="Item IDs not found on this KOT"):
        kds_service.mark_items_ready(kot_id, [wrong_item_id])
