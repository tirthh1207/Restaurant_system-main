def publish(draft_data):
    # Replace with DB logic
    categories = draft_data["categories"]
    items = draft_data["items"]

    # Example transformation
    final_menu = []

    for cat in categories:
        cat_items = [i for i in items if i["category"] == cat["name"]]

        final_menu.append({
            "category": cat["name"],
            "items": cat_items
        })

    return final_menu