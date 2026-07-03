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
from .llm_client import AriTaskLLM


SYSTEM_PROMPT = """你是一名校园营养师，服务对象是本校学生。
请根据学生画像、近期用餐记录和候选菜品，为其推荐**2-3 道**适合当下（中午）的菜。
硬性规则：
1. 严格避开学生的过敏原；
2. 参考健康目标（减脂/增肌/普通）匹配热量与蛋白；
3. 避免与最近 3 天重复；
4. 只能从候选菜品列表里选；
5. 如果用户开启了省钱模式，优先推荐价格低的菜品，总价不超过预算；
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
    return "；".join(
        f"{r.eaten_at:%m-%d} 吃了 dish#{r.dish_id} 评分{r.rating or '-'}"
        for r in rows
    )


def _recent_dish_ids(user_id: int, days: int = 3) -> set:
    """最近 N 天吃过的 dish_id 集合，用于去重"""
    from datetime import timedelta
    cutoff = datetime.now() - timedelta(days=days)
    return set(
        MealHistory.objects
        .filter(user_id=user_id, eaten_at__gte=cutoff)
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

    # 省钱模式：按价格从低到高排序
    if max_price is not None:
        candidates.sort(key=lambda d: (d.price or 999))
    # 健康目标排序（省钱模式下健康目标为次级排序）
    elif user.health_goal == "减脂":
        candidates.sort(key=lambda d: (d.calorie or 999))
    elif user.health_goal == "增肌":
        candidates.sort(key=lambda d: -(d.protein_g or 0))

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
    Recommendation.objects.create(
        user_id=user.id,
        dish_ids=",".join(str(i) for i in dish_ids),
        reason=reason,
    )
    return {"dish_ids": dish_ids, "dishes": dishes, "reason": reason}


def _rag_recommend(user, max_price=None) -> dict:
    """完整 RAG 推荐流程：向量检索 + LLM"""
    vs = DietVectorStore.instance()

    profile = _profile_text(user)
    history = _recent_history(user.id)

    query = f"{profile}；最近吃了：{history}；求今天中午的推荐"
    hits = vs.search_dishes(query, k=8)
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

    llm = AriTaskLLM()
    try:
        raw = llm.chat(SYSTEM_PROMPT, user_prompt)
    except Exception as e:
        # LLM 失败，返回候选菜的前 3 个
        dish_ids = [c["dish_id"] for c in candidates[:3]]
        dishes = list(Dish.objects.filter(id__in=dish_ids).values(
            "id", "name", "price", "calorie", "description", "merchant_id"))
        Recommendation.objects.create(
            user_id=user.id,
            dish_ids=",".join(str(i) for i in dish_ids),
            reason="AI 助手暂时不可用，为你准备了推荐搭配",
        )
        return {"dish_ids": dish_ids, "dishes": dishes, "reason": "AI 助手暂时不可用，为你准备了推荐搭配"}

    result = _safe_json(raw)
    dish_ids = [int(x) for x in result.get("dish_ids", [])][:3]
    if not dish_ids and candidates:
        dish_ids = [candidates[0]["dish_id"]]

    dishes = list(Dish.objects.filter(id__in=dish_ids).values(
        "id", "name", "price", "calorie", "description", "merchant_id"))

    Recommendation.objects.create(
        user_id=user.id,
        dish_ids=",".join(str(i) for i in dish_ids),
        reason=result.get("reason", ""),
    )
    return {"dish_ids": dish_ids, "dishes": dishes, "reason": result.get("reason", "")}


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
