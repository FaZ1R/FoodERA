"""
RAG 推荐主流程（带兜底降级）：
1. 优先：Chroma 向量检索 + LLM 生成
2. 降级：Chroma 不可用/无数据 → 直接从 DB 随机选菜
3. 再降级：LLM 调用失败 → 返回静态推荐说明
"""
import json
import re
import random
from datetime import datetime
from apps.diet.models import Dish, MealHistory, Recommendation
from .vector_store import DietVectorStore
from .llm_client import BailianLLM


SYSTEM_PROMPT = """你是一名校园营养师，服务对象是本校学生。
请根据学生画像、近期用餐记录和候选菜品，为其推荐**2-3 道**适合当下（中午）的菜。
硬性规则：
1. 严格避开学生的过敏原；
2. 参考健康目标（减脂/增肌/普通）匹配热量与蛋白；
3. 避免与最近 3 天重复；
4. 只能从候选菜品列表里选；
5. 如果用户开启了省钱模式，在预算范围内推荐营养均衡、口味好的搭配，总价不超过预算。**注意：不要刻意选最便宜的，要兼顾品质和营养**；
6. 输出**严格 JSON**，字段：dish_ids(数组), reason(字符串, 用中文口语解释, 不超过 120 字)。
"""


def _profile_text(user) -> str:
    parts = [f"性别={['未知','男','女'][user.gender or 0]}"]
    if user.height_cm: parts.append(f"身高{user.height_cm}cm")
    if user.weight_kg: parts.append(f"体重{user.weight_kg}kg")
    if user.allergy:      parts.append(f"过敏={user.allergy}")
    if user.taste_prefer: parts.append(f"口味偏好={user.taste_prefer}")
    if user.health_goal:  parts.append(f"健康目标={user.health_goal}")
    return "；".join(parts)


def _recent_history(user_id: int, limit: int = 5) -> str:
    rows = (MealHistory.objects
            .filter(user_id=user_id)
            .order_by("-eaten_at")[:limit])
    if not rows: return "无"
    parts = []
    for r in rows:
        label = "想吃" if r.type == "want" else "吃过"
        parts.append(f"{r.eaten_at:%m-%d} {label} dish#{r.dish_id} 评分{r.rating or '-'}")
    return "；".join(parts)


def _recent_dish_ids(user_id: int, days: int = 3) -> set:
    """最近 N 天**实际吃过**(type=eaten)的 dish_id 集合，用于去重。
    想吃(want)不参与去重——只是意向，不应阻挡推荐。"""
    from datetime import timedelta
    cutoff = datetime.now() - timedelta(days=days)
    return set(
        MealHistory.objects
        .filter(user_id=user_id, eaten_at__gte=cutoff, type="eaten")
        .values_list("dish_id", flat=True)
    )


def _fallback_recommend(user, max_price=None) -> dict:
    """
    降级方案：直接从数据库随机选 2-3 道菜，不依赖 Chroma/LLM。
    尽量避开过敏原和最近 3 天吃过的。
    如果指定 max_price，过滤并优先推荐便宜的菜。
    """
    qs = Dish.objects.filter(is_active=1)

    # 省钱模式：按预算过滤
    if max_price is not None:
        qs = qs.filter(price__lte=max_price)

    # 过敏原过滤
    if user.allergy:
        parts = [a.strip() for a in user.allergy.replace("，", ",").split(",") if a.strip()]
        for part in parts:
            qs = qs.exclude(ingredients__icontains=part)

    # 近期去重
    recent_ids = _recent_dish_ids(user.id)
    candidates = list(qs.exclude(id__in=recent_ids))

    # 如果过滤后太少，退回到全量
    if len(candidates) < 2:
        candidates = list(qs)

    if not candidates:
        return {"dish_ids": [], "dishes": [], "reason": "当前无可推荐菜品"}

    # 排序策略：健康目标优先，省钱模式下价格作为二级排序
    if user.health_goal == "减脂":
        candidates.sort(key=lambda d: (d.calorie or 999, d.price or 999))
    elif user.health_goal == "增肌":
        candidates.sort(key=lambda d: (-(d.protein_g or 0), d.price or 999))
    else:
        candidates.sort(key=lambda d: (d.price or 999))

    selected = random.sample(candidates[:10], min(3, len(candidates[:10])))

    dish_ids = [d.id for d in selected]
    dishes = list(Dish.objects.filter(id__in=dish_ids).values(
        "id", "name", "price", "calorie", "description", "merchant_id"))

    score_words = {1: "不太推荐", 2: "可以一试", 3: "推荐试试", 4: "强烈推荐", 5: "今日必吃"}
    if user.health_goal:
        reason = f"根据你的「{user.health_goal}」目标为你挑选了 {len(selected)} 道菜，"
    else:
        reason = f"为你随机挑选了 {len(selected)} 道菜，"
    reason += f"希望对胃口！"
    if max_price is not None:
        reason += f"（已按预算 ¥{max_price} 筛选）"

    # 写日志
    rec = Recommendation.objects.create(
        user_id=user.id,
        dish_ids=",".join(str(i) for i in dish_ids),
        reason=reason,
    )
    return {"rec_id": rec.id, "dish_ids": dish_ids, "dishes": dishes, "reason": reason}


def _rag_recommend(user, max_price=None) -> dict:
    """完整 RAG 推荐流程：向量检索 + LLM"""
    vs = DietVectorStore.instance()

    profile = _profile_text(user)
    history = _recent_history(user.id)

    query = f"{profile}；最近吃了：{history}；求今天中午的推荐"
    hits = vs.search_dishes(query, k=15)
    candidates = [{
        "dish_id": h.metadata["dish_id"],
        "text": h.page_content,
    } for h in hits]

    # 省钱模式：从候选菜中过滤超预算的
    if max_price is not None and candidates:
        dish_ids_in_budget = set(
            Dish.objects.filter(id__in=[c["dish_id"] for c in candidates], price__lte=max_price)
            .values_list("id", flat=True)
        )
        candidates = [c for c in candidates if c["dish_id"] in dish_ids_in_budget]

    if not candidates:
        return _fallback_recommend(user, max_price)

    hist_hits = vs.search_user_history(user.id, profile, k=3)
    history_ctx = "\n".join(h.page_content for h in hist_hits) or "（暂无）"

    user_prompt = (
        f"【学生画像】{profile}\n"
        f"【近期用餐】{history}\n"
        f"【历史反馈参考】\n{history_ctx}\n"
        + (f"【省钱模式】预算上限 ¥{max_price}，请推荐总价不超过预算的搭配\n" if max_price is not None else "")
        + f"【候选菜品】\n"
        + "\n".join(f"- id={c['dish_id']} | {c['text']}" for c in candidates) +
        "\n\n请输出 JSON。"
    )

    llm = BailianLLM()
    try:
        raw = llm.chat(SYSTEM_PROMPT, user_prompt)
    except Exception as e:
        # LLM 失败，返回候选菜的前 3 个
        dish_ids = [c["dish_id"] for c in candidates[:3]]
        dishes = list(Dish.objects.filter(id__in=dish_ids).values(
            "id", "name", "price", "calorie", "description", "merchant_id"))
        rec = Recommendation.objects.create(
            user_id=user.id,
            dish_ids=",".join(str(i) for i in dish_ids),
            reason="AI 助手暂时不可用，为你准备了推荐搭配",
        )
        return {"rec_id": rec.id, "dish_ids": dish_ids, "dishes": dishes, "reason": "AI 助手暂时不可用，为你准备了推荐搭配"}

    result = _safe_json(raw)
    dish_ids = [int(x) for x in result.get("dish_ids", [])][:3]
    if not dish_ids and candidates:
        dish_ids = [candidates[0]["dish_id"]]

    dishes = list(Dish.objects.filter(id__in=dish_ids).values(
        "id", "name", "price", "calorie", "description", "merchant_id"))

    rec = Recommendation.objects.create(
        user_id=user.id,
        dish_ids=",".join(str(i) for i in dish_ids),
        reason=result.get("reason", ""),
    )
    return {"rec_id": rec.id, "dish_ids": dish_ids, "dishes": dishes, "reason": result.get("reason", "")}


def recommend_for_user(user, max_price=None) -> dict:
    """
    入口：为用户生成午餐推荐。
    优先 RAG 管道，Chroma 不可用/超时则降级到 DB 随机选。
    max_price: 省钱模式预算上限，None 表示不限价
    """
    try:
        return _rag_recommend(user, max_price)
    except Exception as e:
        # Chroma 初始化失败（如模型下载中/网络问题）→ 降级
        print(f"[RAG] 降级推荐，原因: {e}")
        return _fallback_recommend(user, max_price)


PLAN_SYSTEM_PROMPT = """你是一名校园营养师AI助手，请根据学生的个人资料，生成一段个性化的饮食健康计划。
你需要分析该学生属于哪类人群、口味偏好、健康状况，并给出具体的每日营养目标和饮食建议。

输出**严格JSON**，字段如下：
{
  "crowd": "人群标签，如'减脂期男生'、'增肌期女生'、'普通学生'，10字以内",
  "crowd_tags": ["3-5个关键词标签，如'低热量'、'高蛋白'、'控糖'、'清淡'"],
  "taste_analysis": "对口味偏好的分析，30字以内",
  "health_advice": "健康建议，基于BMI和健康目标，50字以内",
  "daily_targets": {
    "calories": 每日推荐热量(整数),
    "protein": 每日蛋白质克数(整数),
    "carbs": 每日碳水克数(整数),
    "fat": 每日脂肪克数(整数)
  },
  "lunch_target": "午餐推荐热量范围，如'500-650千卡'，15字以内",
  "tips": ["3-4条具体饮食小贴士，每条20字以内"],
  "summary": "一句话总结，鼓励性语言，25字以内"
}
注意：只输出JSON，不要输出任何其他文字。
"""


def _calc_bmi(height_cm, weight_kg) -> float | None:
    if height_cm and weight_kg:
        h = float(height_cm) / 100
        w = float(weight_kg)
        if h > 0:
            return round(w / (h * h), 1)
    return None


def _fallback_plan(user) -> dict:
    """降级方案：LLM不可用时用规则生成基础计划"""
    gender_text = ["未知", "男", "女"][user.gender or 0]
    bmi = _calc_bmi(user.height_cm, user.weight_kg)
    goal = user.health_goal or "普通"

    # 基础代谢估算
    weight = float(user.weight_kg or 60)
    height = float(user.height_cm or 170)
    age = 20  # 学生默认
    bmr = 10 * weight + 6.25 * height - 5 * age + (5 if gender_text == "男" else -161)
    if goal == "减脂":
        daily_cal = int(bmr * 1.2 * 0.8)
    elif goal == "增肌":
        daily_cal = int(bmr * 1.5)
    else:
        daily_cal = int(bmr * 1.3)

    crowd_map = {"减脂": "减脂期学生", "增肌": "增肌期学生", "普通": "普通学生"}
    crowd = crowd_map.get(goal, "普通学生")

    tags = []
    if goal == "减脂": tags = ["低热量", "高蛋白", "控糖", "清淡"]
    elif goal == "增肌": tags = ["高蛋白", "高碳水", "增重", "力量训练"]
    else: tags = ["均衡饮食", "营养搭配", "规律三餐"]

    bmi_text = "体重正常"
    if bmi:
        if bmi < 18.5: bmi_text = "偏瘦，建议适当增加营养摄入"
        elif bmi >= 25: bmi_text = "偏胖，建议控制热量摄入"
        elif bmi >= 28: bmi_text = "肥胖，建议严格控制热量"

    return {
        "crowd": crowd,
        "crowd_tags": tags,
        "taste_analysis": f"偏好{user.taste_prefer or '均衡'}口味，注意过敏原：{user.allergy or '无'}",
        "health_advice": f"BMI {bmi or '未知'}，{bmi_text}",
        "daily_targets": {
            "calories": daily_cal,
            "protein": int(daily_cal * 0.2 / 4),
            "carbs": int(daily_cal * 0.55 / 4),
            "fat": int(daily_cal * 0.25 / 9),
        },
        "lunch_target": f"{int(daily_cal*0.35)}-{int(daily_cal*0.4)}千卡",
        "tips": [
            "每餐先吃蔬菜再吃主食",
            "午餐占全天热量35%左右",
            "避免油炸和高糖饮料",
            "保证每日饮水1500ml以上",
        ],
        "summary": f"根据你的{goal}目标，为你定制了专属饮食计划！",
    }


def generate_plan(user) -> dict:
    """为用户生成个人定制计划，调用百炼LLM，失败时降级到规则方案"""
    profile = _profile_text(user)
    history = _recent_history(user.id)
    bmi = _calc_bmi(user.height_cm, user.weight_kg)

    user_prompt = (
        f"【学生画像】{profile}\n"
        f"BMI: {bmi or '未知'}\n"
        f"【近期用餐记录】{history}\n"
        "请为该学生生成个性化饮食健康计划。"
    )

    llm = BailianLLM()
    try:
        raw = llm.chat(PLAN_SYSTEM_PROMPT, user_prompt)
        result = _safe_json(raw)
        # 校验必要字段
        if result.get("crowd") and result.get("daily_targets"):
            # 确保字段完整性
            plan = {
                "crowd": result.get("crowd", "普通学生"),
                "crowd_tags": result.get("crowd_tags", ["均衡饮食"]),
                "taste_analysis": result.get("taste_analysis", ""),
                "health_advice": result.get("health_advice", ""),
                "daily_targets": result.get("daily_targets", {}),
                "lunch_target": result.get("lunch_target", ""),
                "tips": result.get("tips", []),
                "summary": result.get("summary", ""),
            }
            return plan
        return _fallback_plan(user)
    except Exception as e:
        print(f"[Plan] LLM降级，原因: {e}")
        return _fallback_plan(user)


def _safe_json(text: str) -> dict:
    try:
        return json.loads(text)
    except Exception:
        m = re.search(r"\{.*\}", text, re.S)
        if m:
            try:
                return json.loads(m.group(0))
            except Exception:
                pass
    return {}
