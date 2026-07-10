"""
维度12: Chroma 向量库测试
覆盖: 单例模式、异常兜底、搜索接口
"""
import pytest
from unittest.mock import patch, MagicMock


@pytest.fixture(autouse=True)
def mock_vector_store():
    """覆盖全局 conftest 的 mock，本测试文件需要真实的 DietVectorStore"""
    yield


class TestDietVectorStoreSingleton:
    """单例模式"""

    def test_instance_returns_same_object(self):
        """两次 instance() 返回同一对象"""
        from apps.rag.vector_store import DietVectorStore
        vs1 = DietVectorStore.instance()
        vs2 = DietVectorStore.instance()
        assert vs1 is vs2


class TestDietVectorStoreSearch:
    """搜索接口（Mock Chroma）"""

    @patch("apps.rag.vector_store.DietVectorStore._ensure_init")
    def test_search_dishes_mocked(self, mock_init):
        """Mock Chroma 搜索 → 返回 Document 列表"""
        mock_chroma = MagicMock()
        mock_chroma.similarity_search.return_value = [
            MagicMock(page_content="dish1", metadata={"dish_id": 1, "name": "d1"}),
            MagicMock(page_content="dish2", metadata={"dish_id": 3, "name": "d3"}),
        ]

        from apps.rag.vector_store import DietVectorStore
        DietVectorStore._instance = None

        vs = DietVectorStore.instance()
        vs.dish_store = mock_chroma
        results = vs.search_dishes("推荐一道辣菜")

        assert isinstance(results, list)
        assert len(results) >= 1

    @patch("apps.rag.vector_store.DietVectorStore._ensure_init")
    def test_search_history_mocked(self, mock_init):
        """Mock 历史搜索"""
        mock_chroma = MagicMock()
        mock_chroma.similarity_search.return_value = [
            MagicMock(page_content="hist1", metadata={"user_id": 1}),
        ]

        from apps.rag.vector_store import DietVectorStore
        DietVectorStore._instance = None

        vs = DietVectorStore.instance()
        vs.history_store = mock_chroma
        results = vs.search_user_history(1, "最近口味")

        assert isinstance(results, list)
        assert len(results) >= 1
