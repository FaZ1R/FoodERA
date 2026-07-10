<script setup lang="ts">
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import http from '../../api/http'

const router = useRouter()

const loading = ref(false)
const result  = ref<any>(null)
const swapping = ref<Record<number, boolean>>({})  // 正在换菜的 dish_id

// 省钱模式
const budget = reactive({ enabled: false, amount: 20 })

// "选择"按钮：写入用餐历史 → 跳转详情页
async function selectDish(dish: any) {
  try {
    await http.post('/diet/history/', { dish_id: dish.id })
    ElMessage.success(`已记录「${dish.name}」到用餐历史`)
  } catch {
    // 重复记录或失败，仍允许跳转
  }
  router.push(`/user/dish/${dish.id}`)
}

// "换一个"：替换当前菜品
async function swapDish(dish: any) {
  if (!result.value?.rec_id) { ElMessage.warning('无法获取推荐记录'); return }
  swapping.value[dish.id] = true
  try {
    const res = await http.post('/rag/swap/', {
      rec_id: result.value.rec_id,
      old_dish_id: dish.id,
    })
    // 替换 dishes 数组中对应的菜品
    const idx = result.value.dishes.findIndex((d: any) => d.id === dish.id)
    if (idx !== -1) {
      result.value.dishes[idx] = res.dish
    }
    ElMessage.success('已换一道菜')
  } catch (e: any) {
    ElMessage.warning(e?.msg || '换菜失败，请重试')
  } finally {
    swapping.value[dish.id] = false
  }
}

// "我饿了"按钮：调用后端 RAG
async function hungry() {
  loading.value = true
  try {
    const body: any = {}
    if (budget.enabled && budget.amount > 0) {
      body.budget_mode = true
      body.max_price = budget.amount
    }
    result.value = await http.post('/rag/hungry/', body)
  } finally { loading.value = false }
}
</script>

<template>
  <div class="home">
    <div class="hero">
      <h1>中午吃啥？</h1>
      <p>点下面这颗大按钮，交给 AI 帮你决定</p>

      <!-- 省钱模式 -->
      <div class="budget-bar">
        <el-switch v-model="budget.enabled" active-text="省钱模式" />
        <template v-if="budget.enabled">
          <span style="margin:0 8px;color:#606266">预算上限</span>
          <el-input-number
            v-model="budget.amount"
            :min="5" :max="200" :step="5"
            size="small"
            style="width:120px"
          />
          <span style="margin-left:4px;color:#909399">元</span>
        </template>
      </div>

      <el-button size="large" round type="danger" class="big-btn"
                 :loading="loading" @click="hungry">
        我 饿 了
      </el-button>
    </div>

    <!-- 商家入驻横幅 -->
    <a href="/merchant-register" class="merchant-banner" style="text-decoration:none">
      <div class="banner-inner">
        <span class="banner-icon">🏪</span>
        <div class="banner-body">
          <strong>我是校园商家，我要入驻</strong>
          <small>加入平台，让 AI 把你的美味推荐给全校同学</small>
        </div>
        <span class="banner-arrow">立即入驻 →</span>
      </div>
    </a>

    <el-card v-if="result" class="result">
      <h3>今日推荐</h3>
      <el-alert :title="result.reason" type="success" show-icon :closable="false" />
      <el-row :gutter="16" style="margin-top:16px">
        <el-col v-for="d in result.dishes" :key="d.id" :span="8">
          <el-card shadow="hover" class="dish-card" :class="{ swapping: swapping[d.id] }">
            <h4>{{ d.name }}</h4>
            <p>价格：¥{{ d.price }}</p>
            <p>热量：{{ d.calorie }} kcal</p>
            <p class="desc">{{ d.description }}</p>
            <div class="card-actions">
              <el-button type="primary" size="small" @click="selectDish(d)">
                选择
              </el-button>
              <el-button
                size="small"
                :loading="swapping[d.id]"
                @click="swapDish(d)"
              >
                换一个
              </el-button>
            </div>
          </el-card>
        </el-col>
      </el-row>
    </el-card>
  </div>
</template>

<style scoped>
.home       { padding:24px }
.hero       { text-align:center;padding:60px 0 }
.budget-bar { margin-top:16px;display:flex;align-items:center;justify-content:center;gap:4px }
.big-btn    { font-size:32px;height:120px;width:220px;margin-top:20px }
.result     { margin-top:24px }
.desc       { color:#888;font-size:12px;margin-top:6px }
.dish-card  { text-align:center; transition: opacity .3s }
.dish-card .el-card__body { display:flex;flex-direction:column;align-items:center }
.dish-card.swapping { opacity: .5; pointer-events: none }

.card-actions { display: flex; gap: 8px; margin-top: 10px }

/* 商家入驻横幅 */
.merchant-banner {
  display:block;max-width:640px;margin:0 auto 24px
}
.banner-inner {
  display:flex;align-items:center;gap:14px;
  background:linear-gradient(135deg,#fff7e6 0%,#fffbe6 50%,#f6ffed 100%);
  border:1.5px solid #ffe58f;border-radius:12px;padding:16px 20px;
  transition:all .25s;cursor:pointer
}
.banner-inner:hover {
  border-color:#ffa940;
  box-shadow:0 4px 20px rgba(250,173,20,.18);
  transform:translateY(-2px)
}
.banner-icon { font-size:32px;flex-shrink:0 }
.banner-body { flex:1;display:flex;flex-direction:column }
.banner-body strong { font-size:15px;color:#303133 }
.banner-body small { font-size:12px;color:#909399;margin-top:3px }
.banner-arrow {
  font-size:14px;color:#faad14;font-weight:600;white-space:nowrap;
  transition:transform .2s
}
.banner-inner:hover .banner-arrow { transform:translateX(4px) }
</style>
