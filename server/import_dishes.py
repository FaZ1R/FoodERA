"""
导入食物列表.docx 中的菜品到数据库
CF-001 -> id=1, CF-002 -> id=2, ..., CF-050 -> id=50
"""
import os
import sys
import re
import docx

# Django setup
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core.settings")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import django
django.setup()

from apps.diet.models import Dish, MealHistory, Recommendation


def parse_num(val):
    """解析数值，支持范围如 '230-260' -> 245, '8-15' -> 11.5, '160' -> 160"""
    val = str(val).strip()
    if not val or val == "0":
        return 0
    # 匹配范围 "230-260" 或 "230~260"
    m = re.match(r"(\d+\.?\d*)\s*[-~]\s*(\d+\.?\d*)", val)
    if m:
        lo, hi = float(m.group(1)), float(m.group(2))
        return round((lo + hi) / 2, 1)
    # 匹配单个数字
    m = re.match(r"(\d+\.?\d*)", val)
    if m:
        return float(m.group(1))
    return 0


def parse_spicy(text):
    """从 '0% & 重辣' 等文本中提取辣度等级"""
    text = str(text)
    if "重辣" in text:
        return 3
    elif "中辣" in text:
        return 2
    elif "微辣" in text:
        return 1
    return 0


def parse_vegetarian(category, name):
    """根据类别判断是否素食"""
    cat = str(category)
    if any(k in cat for k in ["蔬菜", "蛋类", "豆制品"]):
        if "肉" in str(name) or "鸡" in str(name) or "鱼" in str(name):
            return 0
        return 1
    return 0


def derive_taste(spicy_text, category):
    """从辣度文本和类别推导口味"""
    spicy_text = str(spicy_text)
    cat = str(category)
    if "重辣" in spicy_text:
        return "辣"
    elif "中辣" in spicy_text:
        return "中辣"
    elif "微辣" in spicy_text:
        return "微辣"
    elif "清淡" in cat:
        return "清淡"
    elif "咸鲜" in cat:
        return "咸鲜"
    return "咸鲜"


# 各类别基准价格
CATEGORY_PRICE = {
    "主食": 12, "主食/小吃": 12,
    "蔬菜": 10, "蔬菜/凉拌": 10, "蔬菜/蛋白混合": 12, "蔬菜/主料炒": 12,
    "蛋类": 10, "汤/蛋类": 8,
    "豆制品": 12, "豆制品/热菜": 14, "豆制品/荤素": 15, "豆制品/汤/热菜": 12,
    "豆制品/蔬菜": 12, "豆制品/凉拌或热菜": 12,
    "鸡肉热菜": 18, "鸡肉凉菜": 16, "鸡肉/蔬菜": 16,
    "猪肉热菜": 20, "牛肉热菜": 22, "羊肉热菜": 25,
    "猪肉/蔬菜": 16, "肉类/混合": 18,
    "鱼类热菜": 25,
}


def get_price(category, idx):
    """根据类别和序号生成合理价格"""
    cat = str(category).strip()
    base = CATEGORY_PRICE.get(cat, 15)
    # 根据序号微调，避免价格完全一样
    variation = (idx % 5) * 2 - 4  # -4, -2, 0, 2, 4
    price = base + variation
    return max(6, price)  # 最低6元


def main():
    doc_path = r"D:/工作/小学期/食物列表.docx"
    doc = docx.Document(doc_path)

    dishes = []

    for table in doc.tables:
        for row in table.rows[1:]:  # 跳过表头
            cells = [cell.text.strip() for cell in row.cells]
            if len(cells) < 12 or not cells[0]:
                continue

            cf_id = cells[0]       # CF-001
            name = cells[1]        # 菜品名称
            category = cells[2]    # 类别
            # cells[3] = 口径 (100g, 不存)
            calorie_raw = cells[4]    # kcal(100g)
            protein_raw = cells[5]    # 蛋白%
            fat_raw = cells[6]        # 脂肪%
            carb_raw = cells[7]       # 谷物%
            # cells[8] = 香辛料% (不存)
            # cells[9] = 纯盐% (不存)
            # cells[10] = 酱料钠% (不存)
            spicy_text = cells[11]    # 水果奶类%&辣度

            # 从 CF-001 提取序号
            m = re.match(r"CF-(\d+)", cf_id)
            if not m:
                continue
            dish_id = int(m.group(1))

            calorie = int(parse_num(calorie_raw))
            protein = parse_num(protein_raw)
            fat = parse_num(fat_raw)
            carb = parse_num(carb_raw)
            spicy = parse_spicy(spicy_text)
            is_veg = parse_vegetarian(category, name)
            taste = derive_taste(spicy_text, category)
            price = get_price(category, dish_id)

            # merchant_id 轮流分配到 3 个食堂
            merchant_id = (dish_id - 1) % 3 + 1

            dishes.append({
                "id": dish_id,
                "merchant_id": merchant_id,
                "name": name,
                "category": category,
                "taste": taste,
                "ingredients": None,
                "calorie": calorie,
                "protein_g": protein,
                "fat_g": fat,
                "carb_g": carb,
                "price": price,
                "spicy_level": spicy,
                "is_vegetarian": is_veg,
                "description": f"{category} - {name}（{calorie}kcal/100g）",
                "image_url": None,
                "is_active": 1,
            })

    print(f"解析到 {len(dishes)} 道菜品")
    print(f"ID 范围: {dishes[0]['id']} ~ {dishes[-1]['id']}")

    # 打印前3条预览
    for d in dishes[:3]:
        print(f"  {d['id']:>2}. {d['name']}  | {d['category']} | {d['calorie']}kcal | 蛋白{d['protein_g']}g | ¥{d['price']} | 辣度{d['spicy_level']}")

    # 清空旧数据（有外键关联的表也要清）
    deleted_history = MealHistory.objects.all().count()
    deleted_rec = Recommendation.objects.all().count()
    deleted_dish = Dish.objects.all().count()

    MealHistory.objects.all().delete()
    Recommendation.objects.all().delete()
    Dish.objects.all().delete()
    print(f"\n已清空旧数据: {deleted_dish} 道菜, {deleted_history} 条用餐历史, {deleted_rec} 条推荐记录")

    # 批量插入新菜品（带显式 ID）
    for d in dishes:
        Dish.objects.create(
            id=d["id"],
            merchant_id=d["merchant_id"],
            name=d["name"],
            category=d["category"],
            taste=d["taste"],
            ingredients=d["ingredients"],
            calorie=d["calorie"],
            protein_g=d["protein_g"],
            fat_g=d["fat_g"],
            carb_g=d["carb_g"],
            price=d["price"],
            spicy_level=d["spicy_level"],
            is_vegetarian=d["is_vegetarian"],
            description=d["description"],
            image_url=d["image_url"],
            is_active=d["is_active"],
        )

    print(f"成功导入 {len(dishes)} 道菜品 (ID 1~{dishes[-1]['id']})")

    # 重置 AUTO_INCREMENT
    from django.db import connection
    with connection.cursor() as cursor:
        cursor.execute(f"ALTER TABLE dish AUTO_INCREMENT = {dishes[-1]['id'] + 1}")

    # 验证
    total = Dish.objects.count()
    print(f"\n数据库现有 {total} 道菜品")

    # 按类别统计
    from django.db.models import Count
    cats = Dish.objects.values("category").annotate(cnt=Count("id")).order_by("category")
    for c in cats:
        print(f"  {c['category']}: {c['cnt']} 道")


if __name__ == "__main__":
    main()
