"""
Chroma 向量库封装（带初始化超时降级）
- 首次初始化 embedding 模型最多等 8 秒，超时则标记为不可用
- 不可用时 search 等操作会抛出异常，由 recommender 降级处理
"""
import os
import threading
from pathlib import Path
from django.conf import settings
from langchain_chroma import Chroma
from langchain_core.documents import Document

from apps.diet.models import Dish, MealHistory


# HuggingFace 模型缓存路径
HF_CACHE_DIR = os.environ.get(
    "HF_HOME",
    os.path.join(os.path.expanduser("~"), ".cache", "huggingface", "hub")
)
MODEL_SNAPSHOT_DIR = os.path.join(
    HF_CACHE_DIR, "models--shibing624--text2vec-base-chinese", "snapshots"
)

INIT_TIMEOUT = 60  # 初始化超时秒数


def _model_cached() -> bool:
    """检查 embedding 模型是否已下载到缓存"""
    if os.path.isdir(MODEL_SNAPSHOT_DIR):
        for entry in os.listdir(MODEL_SNAPSHOT_DIR):
            snap = os.path.join(MODEL_SNAPSHOT_DIR, entry)
            if os.path.isdir(snap):
                for f in os.listdir(snap):
                    if f.endswith(".safetensors") or f.endswith(".bin") or f == "pytorch_model.bin":
                        return True
    return False


class DietVectorStore:
    """全局单例"""

    _instance = None

    def __init__(self):
        Path(settings.CHROMA_DIR).mkdir(parents=True, exist_ok=True)
        self._embedding = None
        self.dish_store = None
        self.history_store = None
        self._init_error = None

    @classmethod
    def instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def _do_init(self):
        """实际初始化（在子线程中运行）"""
        from langchain_community.embeddings import HuggingFaceEmbeddings
        self._embedding = HuggingFaceEmbeddings(
            model_name="shibing624/text2vec-base-chinese",
            model_kwargs={"device": "cpu"},
            encode_kwargs={"normalize_embeddings": True, "batch_size": 8},
        )
        self.dish_store = Chroma(
            collection_name="dish",
            embedding_function=self._embedding,
            persist_directory=settings.CHROMA_DIR,
        )
        self.history_store = Chroma(
            collection_name="history",
            embedding_function=self._embedding,
            persist_directory=settings.CHROMA_DIR,
        )

    def _ensure_init(self):
        """初始化 embedding 模型，带超时保护"""
        if self._init_error:
            raise self._init_error
        if self._embedding is not None:
            return

        # 如果模型未缓存 + 首次调用，短超时快速降级
        timeout = 3 if not _model_cached() else INIT_TIMEOUT

        exc_holder = []

        def worker():
            try:
                self._do_init()
            except Exception as e:
                exc_holder.append(e)

        t = threading.Thread(target=worker, daemon=True)
        t.start()
        t.join(timeout)

        if t.is_alive():
            # 超时：模型还在下载，标记不可用
            msg = "Embedding 模型下载中，请稍后重试"
            self._init_error = Exception(msg)
            # 不 join，让线程继续后台下载
            raise self._init_error

        if exc_holder:
            self._init_error = exc_holder[0]
            raise self._init_error

    # ---------- 建库 ----------
    def rebuild_dishes(self) -> int:
        self._ensure_init()
        self.dish_store.reset_collection()
        docs = []
        for d in Dish.objects.filter(is_active=1):
            text = (
                f"菜名：{d.name}；类别：{d.category}；口味：{d.taste}；"
                f"原料：{d.ingredients}；辣度：{d.spicy_level}；"
                f"热量：{d.calorie}kcal；蛋白：{d.protein_g}g；脂肪：{d.fat_g}g；"
                f"价格：{d.price}元。介绍：{d.description or ''}"
            )
            docs.append(Document(page_content=text, metadata={"dish_id": d.id, "name": d.name}))
        if docs:
            self.dish_store.add_documents(docs)
        return len(docs)

    def add_history(self, user_id: int, dish_name: str, feedback: str, rating: int, htype: str = "eaten"):
        try:
            self._ensure_init()
        except Exception:
            return
        label = "想吃" if htype == "want" else "吃过"
        content = f"用户{user_id}{label}了{dish_name}后评价：{feedback}，评分{rating}"
        self.history_store.add_documents([
            Document(page_content=content, metadata={"user_id": user_id, "htype": htype})
        ])

    # ---------- 检索 ----------
    def search_dishes(self, query: str, k: int = 5):
        self._ensure_init()
        return self.dish_store.similarity_search(query, k=k)

    def search_user_history(self, user_id: int, query: str, k: int = 3):
        self._ensure_init()
        return self.history_store.similarity_search(
            query, k=k, filter={"user_id": user_id}
        )
