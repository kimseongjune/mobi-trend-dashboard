from storage.db import get_connection
from processing.classifier import classify

conn = get_connection()
rows = conn.execute("SELECT * FROM trend_items").fetchall()

updated = 0
for row in rows:
    item = dict(row)
    result = classify(item)
    if result["category"] != item["category"] or result["subcategory"] != item["subcategory"]:
        conn.execute(
            "UPDATE trend_items SET category = ?, subcategory = ? WHERE id = ?",
            (result["category"], result["subcategory"], item["id"]),
        )
        updated += 1

conn.commit()
conn.close()
print(f"재분류 완료: {updated}건 변경됨")