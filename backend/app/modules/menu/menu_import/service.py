# app/modules/menu_import/service.py

from sqlalchemy.orm import Session

from app.modules.menu_import.extractor import extract
from app.modules.menu_import.parser import parse_lines
from app.modules.menu_import.validator import validate
from app.modules.menu_import.schemas import ImportDraft, ImportPublishRequest
from app.modules.menu.service import CategoryService, MenuItemService
from app.modules.menu.schemas import MenuItemCreate
from decimal import Decimal


def build_draft(file_path: str) -> ImportDraft:
    """
    Stage 1: Extract → Parse → Validate.
    Returns a draft for user review. Nothing is written to DB.
    """
    raw_text = extract(file_path)
    lines    = raw_text.split("\n")
    parsed   = parse_lines(lines)
    issues   = validate(parsed["items"])

    return ImportDraft(
        categories=parsed["categories"],
        items=parsed["items"],
        issues=issues,
    )


def publish_draft(draft: ImportPublishRequest, db: Session) -> list:
    """
    Stage 2: User confirms draft → write to DB.
    All writes happen in a single transaction.
    """
    category_svc = CategoryService(db)
    item_svc     = MenuItemService(db)
    published    = []

    for item_data in draft.items:
        if not item_data.get("price") or not item_data.get("category"):
            continue

        category = category_svc.get_or_create_by_name(item_data["category"])

        item = item_svc.create_item(MenuItemCreate(
            name=item_data["name"],
            description=item_data.get("description"),
            price=Decimal(str(item_data["price"])),
            category_id=category.id,
            gst_percentage=Decimal("5.00"),
        ))
        published.append({"id": str(item.id), "name": item.name})

    db.commit()
    return published