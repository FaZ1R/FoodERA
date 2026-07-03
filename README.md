# 学生午餐 RAG 推荐系统

基于 Django + Vue 3 的校园午餐智能推荐平台，使用 RAG（检索增强生成）为学生提供个性化午餐推荐。

## 技术栈

| 层级 | 技术 |
|------|------|
| 后端 | Django 5.x + Django REST Framework + PyMySQL |
| 数据库 | MySQL 8.0 |
| 向量库 | ChromaDB（本地持久化） |
| LLM | MyAI (aritask.com) — Anthropic Messages 兼容接口 |
| 前端 | Vue 3 + Vite 5 + Element Plus + Pinia + Vue Router |
| 认证 | 自实现 JWT（HS256, 12h TTL） |

## 功能

- 学生注册 / 登录 / 个人画像（身高体重、过敏原、口味偏好、健康目标）
- 管理员后台：菜品 CRUD、商户管理、数据统计仪表盘
- RAG 推荐引擎：向量检索 + LLM 生成，三层降级保障
- 省钱模式：可设预算上限，AI 优先推荐预算内菜品
- 用餐历史记录与反馈闭环
- "我饿了"一键推荐

## 快速开始

### 1. 环境准备

- Python >= 3.11
- Node.js >= 18
- MySQL 8.0

### 2. 后端

```bash
cd server

# 创建虚拟环境
python -m venv .venv
.venv/Scripts/activate    # Windows
# source .venv/bin/activate  # macOS/Linux

# 安装依赖
pip install django djangorestframework django-cors-headers pymysql cryptography python-dotenv langchain langchain-community langchain-chroma chromadb sentence-transformers httpx pyjwt pytest pytest-django

# 配置环境变量
cp .env.example .env
# 编辑 .env，填入你的数据库密码和 LLM API Key

# 初始化数据库
mysql -uroot -p < sql/schema.sql
mysql -uroot -p < sql/seed.sql

# 运行
python manage.py migrate
python manage.py runserver
```

### 3. 前端

```bash
cd client
npm install
npm run dev
```

前端默认运行在 `http://127.0.0.1:5173`，API 代理到后端 `8000` 端口。

## 测试

```bash
cd server
python -m pytest apps/ -v
```

186 个单元测试，覆盖模型、序列化器、认证、权限、RAG 推荐、API 端点等 12 个维度。

## 项目结构

```
diet-recommend/
  server/                 # Django 后端
    apps/
      users/              # 用户模块 (注册/登录/JWT)
      diet/               # 菜品模块 (菜品/商户/用餐历史)
      rag/                # RAG 推荐 (向量检索/LLM/降级)
      stats/              # 统计仪表盘
    core/                 # Django 项目配置
    sql/                  # 数据库 schema + 种子数据
    conftest.py           # pytest 公共 fixtures
  client/                 # Vue 3 前端
    src/
      api/                # HTTP 客户端
      views/              # 页面 (user/admin)
      router/             # 路由
      stores/             # Pinia 状态管理
```

## 环境变量说明

| 变量 | 说明 | 示例 |
|------|------|------|
| `DJANGO_SECRET_KEY` | Django 密钥 | 随机字符串 |
| `DB_PASSWORD` | MySQL 密码 | your-password |
| `LLM_API_KEY` | aritask.com API Key | sk-myai-xxx |
| `LLM_MODEL` | LLM 模型名 | myai-chat |
| `CHROMA_DIR` | ChromaDB 持久化路径 | ./chroma_store |

## License

MIT
