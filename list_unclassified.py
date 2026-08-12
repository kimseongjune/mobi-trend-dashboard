from storage.db import get_all_items

items = [i for i in get_all_items() if i["category"] == "미분류"]

print(f"총 {len(items)}건\n")
for item in items:
    print(f"- [{item['source']}] {item['title']}")