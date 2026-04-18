"""
Role: Data Import Publisher

This module is responsible for taking validated imported menu data and
publishing it to the main database by calling the `menu_.service` functions.
"""

from typing import List, Dict
from sqlalchemy.orm import Session

from menu_.schemas import MenuItemCreate
from menu_.service import create_item
from menu_.models import SessionLocal


def publish(draft_data: Dict) -> List[Dict]:
    """
    Publishes parsed and validated menu items to the main database.
    
    Args:
        draft_data: Dictionary containing 'categories' and 'items' lists.
        
    Returns:
        A formatted list of categories and their imported items.
    """
    items = draft_data.get("items", [])
    
    db: Session = SessionLocal()
    published_items = []

    try:
        for item_data in items:
            # We skip items without a price or those not assigned a category during parsing
            if not item_data.get("price") or not item_data.get("category"):
                continue

            item_create = MenuItemCreate(
                name=item_data["name"],
                description=item_data.get("description", ""),
                price=float(item_data["price"]),
                category_name=item_data["category"],
                available=True
            )
            
            db_item = create_item(db, item_create)
            published_items.append({
                "id": db_item.id,
                "name": db_item.name,
                "category": db_item.category.name
            })
            
    finally:
        db.close()

    # Re-format for the API response
    final_menu = {}
    for item in published_items:
        cat_name = item["category"]
        if cat_name not in final_menu:
            final_menu[cat_name] = []
        final_menu[cat_name].append(item)

    return [{"category": k, "items": v} for k, v in final_menu.items()]