import uuid
import pytest
from unittest.mock import MagicMock

from app.core.constants import OrderStatus, KOTStatus
from app.modules.kitchen.kot_service import KOTService
from app.modules.orders.models import Order, OrderItem
from app.modules.kitchen.models import KOT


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
def kot_service(mock_db, mock_order_repo, mock_kot_repo):
    service = KOTService(mock_db)
    service.order_repo = mock_order_repo
    service.repo = mock_kot_repo
    return service


def test_generate_kot_on_confirmed_order(kot_service, mock_order_repo, mock_kot_repo, mock_db):
    """generate KOT on CONFIRMED order → success, order becomes PREPARING"""
    order_id = uuid.uuid4()
    
    # Setup mock order
    order_item = OrderItem(id=uuid.uuid4(), name="Burger", quantity=1, kot_sent=False)
    order = Order(
        id=order_id, 
        status=OrderStatus.CONFIRMED, 
        order_number="ORD-123",
        table_number="T1",
        items=[order_item]
    )
    mock_order_repo.get_by_id.return_value = order
    
    # Setup mock KOT repo
    mock_kot_repo.get_by_order_id.return_value = []
    created_kot = KOT(id=uuid.uuid4(), kot_number="ORD-123-KOT-1", order_id=order_id, status=KOTStatus.PENDING)
    mock_kot_repo.create_kot.return_value = created_kot
    
    # Execute
    kot = kot_service.generate_kot(order_id)
    
    # Assert
    assert kot == created_kot
    assert order.status == OrderStatus.PREPARING
    assert order_item.kot_sent is True
    mock_kot_repo.create_kot.assert_called_once()
    mock_kot_repo.add_kot_item.assert_called_once()
    mock_db.commit.assert_called_once()


def test_generate_kot_on_draft_order_raises_error(kot_service, mock_order_repo):
    """generate KOT on DRAFT order → raises ValueError"""
    order_id = uuid.uuid4()
    order = Order(id=order_id, status=OrderStatus.DRAFT, items=[])
    mock_order_repo.get_by_id.return_value = order
    
    with pytest.raises(ValueError, match="KOT can only be generated for CONFIRMED or PREPARING orders"):
        kot_service.generate_kot(order_id)


def test_generate_second_kot_after_items_added(kot_service, mock_order_repo, mock_kot_repo, mock_db):
    """generate second KOT after items added → only new items included"""
    order_id = uuid.uuid4()
    
    # Setup mock order with one sent item and one unsent item
    item1 = OrderItem(id=uuid.uuid4(), name="Burger", quantity=1, kot_sent=True)
    item2 = OrderItem(id=uuid.uuid4(), name="Fries", quantity=2, kot_sent=False)
    order = Order(
        id=order_id, 
        status=OrderStatus.PREPARING, # Already generated first KOT
        order_number="ORD-123",
        table_number="T1",
        items=[item1, item2]
    )
    mock_order_repo.get_by_id.return_value = order
    
    # Setup mock KOT repo to return one existing KOT
    existing_kot = KOT(id=uuid.uuid4())
    mock_kot_repo.get_by_order_id.return_value = [existing_kot]
    
    new_kot = KOT(id=uuid.uuid4(), kot_number="ORD-123-KOT-2", order_id=order_id, status=KOTStatus.PENDING)
    mock_kot_repo.create_kot.return_value = new_kot
    
    # Execute
    kot = kot_service.generate_kot(order_id)
    
    # Assert
    assert kot == new_kot
    mock_kot_repo.create_kot.assert_called_once_with(
        order_id=order_id,
        kot_number="ORD-123-KOT-2",
        order_number="ORD-123",
        table_number="T1",
        status=KOTStatus.PENDING
    )
    # Only added item2
    mock_kot_repo.add_kot_item.assert_called_once_with(
        kot_id=new_kot.id,
        order_item_id=item2.id,
        name=item2.name,
        quantity=item2.quantity,
        notes=item2.notes
    )
    assert item2.kot_sent is True
    assert order.status == OrderStatus.PREPARING # Status shouldn't change
    mock_db.commit.assert_called_once()


def test_generate_kot_all_items_sent_raises_error(kot_service, mock_order_repo):
    """generate KOT when all items already sent → raises ValueError"""
    order_id = uuid.uuid4()
    
    item1 = OrderItem(id=uuid.uuid4(), name="Burger", quantity=1, kot_sent=True)
    order = Order(
        id=order_id, 
        status=OrderStatus.PREPARING,
        items=[item1]
    )
    mock_order_repo.get_by_id.return_value = order
    
    with pytest.raises(ValueError, match="All items in this order have already been sent to kitchen"):
        kot_service.generate_kot(order_id)
