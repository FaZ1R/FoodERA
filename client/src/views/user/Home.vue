<script setup lang="ts">
import { ref, reactive } from 'vue'
import { ElMessage } from 'element-plus'
import http from '../../api/http'

// 推荐结果与加载态
const loading = ref(false)
const result  = ref<any>(null)

// 省钱模式
const budget = reactive({ enabled: false, amount: 20 })

// “我饿了”按钮：调用后端 RAG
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
      <h1>👋 中午吃啥？</h1>
      <p>点下面这颗大按钮，交给 AI 帮你决定 🍚</p>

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

    <el-card v-if="result" class="result">
      <h3>今日推荐 🍽️</h3>
      <el-alert :title="result.reason" type="success" show-icon :closable="false" />
      <el-row :gutter="16" style="margin-top:16px">
        <el-col v-for="d in result.dishes" :key="d.id" :span="8">
          <el-card shadow="hover">
            <h4>{{ d.name }}</h4>
            <p>价格：¥{{ d.price }}</p>
            <p>热量：{{ d.calorie }} kcal</p>
            <p class="desc">{{ d.description }}</p>
          </el-card>
        </el-col>
      </el-row>
    </el-card>
  </div>
</template>

<style scoped>
.home     { padding:24px }
.hero     { text-align:center;padding:60px 0 }
.budget-bar { margin-top:16px;display:flex;align-items:center;justify-content:center;gap:4px }
.big-btn  { font-size:32px;height:120px;width:220px;margin-top:20px }
.result   { margin-top:24px }
.desc     { color:#888;font-size:12px;margin-top:6px }
</style>