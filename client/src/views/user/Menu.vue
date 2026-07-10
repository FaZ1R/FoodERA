<script setup lang="ts">
import { ref, computed, onMounted, shallowRef, triggerRef } from 'vue'
import { ElMessage } from 'element-plus'
import http from '../../api/http'

interface Dish {
  id: number; name: string; category: string | null; taste: string | null
  calorie: number | null; price: number; spicy_level: number
  is_vegetarian: number; merchant_id: number
}

const categoryGroups: Record<string, string[]> = {
  '主食/面点': ['主食/小吃', '主食'],
  '蔬菜类':   ['蔬菜', '蔬菜/凉拌', '蔬菜/主料炒', '蔬菜/蛋白混合'],
  '蛋类':     ['蛋类', '汤/蛋类'],
  '豆制品':   ['豆制品/荤素', '豆制品/凉拌或热菜', '豆制品/汤/热菜', '豆制品/热菜', '豆制品/蔬菜'],
  '鸡肉类':   ['鸡肉热菜', '鸡肉/蔬菜', '鸡肉凉菜'],
  '猪牛羊/肉类': ['猪肉热菜', '猪肉/蔬菜', '牛肉热菜', '羊肉热菜', '肉类/混合'],
  '鱼虾类':   ['鱼类热菜'],
}
const tabKeys = ['全部', ...Object.keys(categoryGroups)] as const
type TabName = (typeof tabKeys)[number]

const activeTab = ref<TabName>('全部')
const allDishes = shallowRef<Dish[]>([])
const loading = ref(false)
const wanting = ref<Record<number, boolean>>({})   // 「想吃」loading
const eating = ref<Record<number, boolean>>({})    // 「已吃」loading
const uneating = ref<Record<number, boolean>>({})  // 「取消已吃」loading
const wantDone = ref<Record<number, boolean>>({})  // 「想吃」已完成
const eatDone = ref<Record<number, boolean>>({})   // 「已吃」已完成（含历史记录）

const showCount = ref(20)

const visibleDishes = computed(() => {
  let list = allDishes.value
  if (activeTab.value !== '全部') {
    const cats = categoryGroups[activeTab.value]
    if (cats) {
      const catSet = new Set(cats)
      list = list.filter(d => catSet.has(d.category || ''))
    }
  }
  return list.slice(0, showCount.value)
})

const hasMore = computed(() => {
  if (activeTab.value !== '全部') {
    const cats = categoryGroups[activeTab.value]
    const catSet = cats ? new Set(cats) : null
    const total = catSet
      ? allDishes.value.filter(d => catSet.has(d.category || '')).length
      : allDishes.value.length
    return showCount.value < total
  }
  return showCount.value < allDishes.value.length
})

async function loadMenu() {
  loading.value = true
  try {
    const [list, history] = await Promise.all([
      http.get<Dish[]>('/diet/menu/'),
      http.get<any[]>('/diet/history/', { params: { page_size: 999 } })
    ])
    allDishes.value = Array.isArray(list) ? list : []
    triggerRef(allDishes)
    showCount.value = 20

    // 根据用餐历史初始化已吃状态
    const hist = Array.isArray(history) ? history : (history as any)?.results || []
    for (const h of hist) {
      if (h.dish_id) eatDone.value[h.dish_id] = true
    }
  } catch {
    allDishes.value = []
  } finally {
    loading.value = false
  }
}

function switchTab(tab: TabName) {
  activeTab.value = tab
  showCount.value = 20
}

function loadMore() {
  showCount.value += 20
}

function onScroll(e: Event) {
  const el = e.target as HTMLElement
  if (el.scrollHeight - el.scrollTop - el.clientHeight < 80 && hasMore.value) {
    loadMore()
  }
}

async function wantIt(dish: Dish) {
  if (wantDone.value[dish.id]) return
  wanting.value[dish.id] = true
  try {
    const res = await http.post('/rag/want/', { dish_id: dish.id })
    wantDone.value[dish.id] = true
    ElMessage.success(res.msg || `已将「${dish.name}」加入偏好`)
  } catch { /* 拦截器处理 */ }
  finally { wanting.value[dish.id] = false }
}

async function markEaten(dish: Dish) {
  if (eatDone.value[dish.id]) return
  eating.value[dish.id] = true
  try {
    const res = await http.post('/rag/eaten/', { dish_id: dish.id })
    eatDone.value[dish.id] = true
    ElMessage.success(res.msg || `已记录「${dish.name}」为已用餐`)
  } catch { /* 拦截器处理 */ }
  finally { eating.value[dish.id] = false }
}

async function unmarkEaten(dish: Dish) {
  if (!eatDone.value[dish.id]) return
  uneating.value[dish.id] = true
  try {
    await http.delete('/rag/eaten/', { params: { dish_id: dish.id } })
    eatDone.value[dish.id] = false
    ElMessage.success(`已取消「${dish.name}」的用餐记录`)
  } catch { /* 拦截器处理 */ }
  finally { uneating.value[dish.id] = false }
}

onMounted(loadMenu)
</script>

<template>
  <div class="menu-page" @scroll="onScroll">
    <div class="bar">
      <h2>校园食谱</h2>
      <span class="bar-hint">标记「想吃」塑造偏好 · 标记「已吃」避免重复推荐</span>
    </div>

    <!-- 分类标签 -->
    <div class="tab-bar">
      <button
        v-for="t in tabKeys" :key="t"
        :class="['tab-btn', { active: activeTab === t }]"
        @click="switchTab(t)"
      >{{ t }}</button>
    </div>

    <!-- 加载骨架 -->
    <div v-if="loading" class="dish-grid">
      <div v-for="i in 6" :key="i" class="dish-card skeleton">
        <div class="sk w60" /><div class="sk w30" />
      </div>
    </div>

    <!-- 菜品网格 -->
    <div v-else class="dish-grid">
      <div
        v-for="(d, i) in visibleDishes" :key="d.id"
        class="dish-card"
        :style="{ animationDelay: `${(i % 20) * 0.03}s` }"
      >
        <div class="card-accent" />

        <!-- 已吃印章 -->
        <div v-if="eatDone[d.id]" class="stamp">已吃</div>

        <div class="card-body">
          <span class="card-icon">🍽️</span>
          <h3>{{ d.name }}</h3>

          <!-- 按钮组 -->
          <div class="btn-group">
            <!-- 想吃 -->
            <button
              v-if="wantDone[d.id]"
              class="action-btn want-done" disabled
            >已标记</button>
            <button
              v-else
              :class="['action-btn', 'btn-want', { loading: wanting[d.id] }]"
              :disabled="wanting[d.id]"
              @click.stop="wantIt(d)"
            >🤤 想吃</button>

            <!-- 已吃 -->
            <button
              v-if="eatDone[d.id]"
              :class="['action-btn', 'btn-uneat', { loading: uneating[d.id] }]"
              :disabled="uneating[d.id]"
              @click.stop="unmarkEaten(d)"
              title="点击取消记录"
            >已记录 ✕</button>
            <button
              v-else
              :class="['action-btn', 'btn-eaten', { loading: eating[d.id] }]"
              :disabled="eating[d.id]"
              @click.stop="markEaten(d)"
            >✅ 已吃</button>
          </div>
        </div>
      </div>

      <div v-if="visibleDishes.length === 0" class="empty">该分类暂无菜品</div>
    </div>

    <div v-if="hasMore && !loading" class="load-more">
      <button @click="loadMore">加载更多</button>
    </div>
  </div>
</template>

<style scoped>
.menu-page {
  padding: 24px 28px; max-width: 1200px; margin: 0 auto;
  height: calc(100vh - 60px); overflow-y: auto;
}
.bar { display: flex; align-items: baseline; gap: 12px; margin-bottom: 18px; flex-wrap: wrap }
.bar h2 { margin: 0; font-size: 22px; color: #303133; font-weight: 700; letter-spacing: .5px }
.bar-hint { color: #a8abb2; font-size: 13px }

/* 分类标签 */
.tab-bar { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 20px }
.tab-btn {
  padding: 7px 16px; font-size: 13px; border: 1px solid #e4e7ed;
  border-radius: 20px; background: #fff; color: #606266;
  cursor: pointer; transition: all .2s; outline: none; font-family: inherit;
}
.tab-btn:hover { color: #409eff; border-color: #409eff; background: #ecf5ff }
.tab-btn.active { background: #409eff; color: #fff; border-color: #409eff; box-shadow: 0 2px 8px rgba(64,158,255,.3) }

/* 网格 */
.dish-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: 14px;
}

/* 卡片 */
.dish-card {
  position: relative; overflow: hidden;
  border-radius: 12px; background: #fff;
  border: 1px solid #ebeef5;
  box-shadow: 0 1px 4px rgba(0,0,0,.04);
  content-visibility: auto;
  contain-intrinsic-size: 1px 168px;
  contain: content;
  transition: all .25s cubic-bezier(.4,0,.2,1);
  animation: cardIn .35s ease both;
}
.dish-card:hover {
  border-color: #c6d9f0;
  box-shadow: 0 4px 20px rgba(64,158,255,.12);
  transform: translateY(-2px);
}
@keyframes cardIn { from { opacity: 0; transform: translateY(12px) } to { opacity: 1; transform: translateY(0) } }

/* 左侧彩色装饰条 */
.card-accent {
  position: absolute; left: 0; top: 0; bottom: 0;
  width: 4px;
  background: linear-gradient(180deg, #409eff 0%, #79bbff 100%);
  border-radius: 0 2px 2px 0;
}

/* ─── 已吃印章 ─── */
.stamp {
  position: absolute;
  top: 10px; right: -8px;
  padding: 2px 12px 1px 10px;
  font-size: 13px; font-weight: 900; letter-spacing: 4px;
  color: #e74c3c;
  background: transparent;
  border: 2.5px solid #e74c3c;
  border-radius: 6px;
  transform: rotate(15deg);
  opacity: .72;
  pointer-events: none;
  z-index: 2;
  line-height: 1.6;
  text-shadow: 0 1px 1px rgba(231,76,60,.12);
  box-shadow: 0 1px 4px rgba(231,76,60,.08);
  animation: stampIn .4s cubic-bezier(.22,.61,.36,1) both;
}
@keyframes stampIn {
  from { opacity: 0; transform: rotate(15deg) scale(2) }
  to   { opacity: .72; transform: rotate(15deg) scale(1) }
}

/* 卡片内容区 */
.card-body {
  display: flex; flex-direction: column; align-items: center;
  padding: 16px 12px 14px; gap: 8px;
}
.card-icon {
  font-size: 26px; line-height: 1;
  opacity: .4; transition: opacity .2s;
}
.dish-card:hover .card-icon { opacity: .8 }

.card-body h3 {
  margin: 0; font-size: 15px; color: #303133; font-weight: 600;
  line-height: 1.4; text-align: center;
  min-height: 36px; display: flex; align-items: center;
}

/* 双按钮组 */
.btn-group {
  display: flex; gap: 8px; width: 100%;
  margin-top: 4px;
}

/* 通用按钮样式 */
.action-btn {
  flex: 1; padding: 6px 0; font-size: 12px;
  border: 1.5px solid transparent; border-radius: 16px;
  cursor: pointer; transition: all .22s cubic-bezier(.4,0,.2,1);
  font-family: inherit; line-height: 1.5; font-weight: 600;
  text-align: center; white-space: nowrap;
}

/* 想吃按钮 */
.btn-want {
  background: linear-gradient(135deg, #ff9a56 0%, #ff6b6b 100%);
  color: #fff; border-color: transparent;
  box-shadow: 0 2px 8px rgba(255,107,107,.2);
}
.btn-want:hover {
  transform: translateY(-1px);
  box-shadow: 0 4px 14px rgba(255,107,107,.35);
}
.btn-want:active { transform: scale(.96) }

/* 已吃按钮 */
.btn-eaten {
  background: #fff;
  color: #67c23a; border-color: #b3e19d;
}
.btn-eaten:hover {
  background: #f0f9eb;
  border-color: #67c23a;
  transform: translateY(-1px);
  box-shadow: 0 2px 10px rgba(103,194,58,.15);
}
.btn-eaten:active { transform: scale(.96) }

/* loading 脉冲 */
.action-btn.loading {
  opacity: .65; pointer-events: none;
  animation: pulse .6s ease infinite;
}
@keyframes pulse { 0%,100% { opacity: .65 } 50% { opacity: 1 } }

/* 已完成状态 — 可点击撤销 */
.btn-uneat {
  background: #f0f9eb;
  color: #67c23a; border-color: #b3e19d;
  font-size: 11px;
  transition: all .22s cubic-bezier(.4,0,.2,1);
}
.btn-uneat:hover {
  background: #fef0f0;
  color: #e74c3c; border-color: #fab6b6;
  transform: translateY(-1px);
  box-shadow: 0 2px 10px rgba(231,76,60,.12);
}
.btn-uneat:active { transform: scale(.96) }

.want-done {
  background: linear-gradient(135deg, #ff9a56aa 0%, #ff6b6baa 100%);
  color: #fff; cursor: default; pointer-events: none;
  opacity: .55; font-size: 11px;
}

/* 加载更多 */
.load-more { text-align: center; padding: 24px 0 }
.load-more button {
  padding: 10px 36px; border: 1px solid #dcdfe6; border-radius: 22px;
  background: #fff; color: #606266; cursor: pointer; font-size: 14px;
  font-family: inherit; transition: all .2s;
}
.load-more button:hover { color: #409eff; border-color: #409eff; background: #ecf5ff }

.empty { grid-column: 1/-1; text-align: center; padding: 80px 0; color: #c0c4cc; font-size: 15px }

/* 骨架 */
.skeleton { pointer-events: none; content-visibility: visible }
.skeleton .card-body { padding: 16px 12px 14px }
.sk { height: 12px; background: #f0f2f5; border-radius: 4px; margin-bottom: 8px }
.sk.w60 { width: 60% } .sk.w30 { width: 30% }
</style>
