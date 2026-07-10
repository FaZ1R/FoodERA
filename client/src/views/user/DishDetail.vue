<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import http from '../../api/http'

const route = useRoute()
const router = useRouter()

interface Dish {
  id: number
  name: string
  category: string | null
  taste: string | null
  ingredients: string | null
  calorie: number | null
  protein_g: number | null
  fat_g: number | null
  carb_g: number | null
  price: number
  spicy_level: number
  is_vegetarian: number
  description: string | null
  image_url: string | null
  is_active: number
}

const dish = ref<Dish | null>(null)
const loading = ref(false)

onMounted(fetchDish)

async function fetchDish() {
  loading.value = true
  try {
    const res: any = await http.get(`/diet/dishes/${route.params.id}/`)
    dish.value = res
  } catch {
    ElMessage.error('菜品不存在')
    router.push('/user/home')
  } finally {
    loading.value = false
  }
}

function goBack() {
  router.push('/user/home')
}

function categoryTag(d: Dish | null) {
  if (!d?.category) return ''
  const map: Record<string, string> = {
    '主食': '', '荤菜': 'danger', '素菜': 'success',
    '汤品': 'warning', '小吃': 'info', '饮品': ''
  }
  return map[d.category] || ''
}
</script>

<template>
  <div class="detail-page" v-loading="loading">
    <el-button text @click="goBack" style="margin-bottom:16px">
      ← 返回推荐
    </el-button>

    <el-card v-if="dish" class="dish-card">
      <!-- 图片区域 -->
      <div class="img-area">
        <img v-if="dish.image_url" :src="dish.image_url" :alt="dish.name" class="dish-img" />
        <div v-else class="img-placeholder">🍽️</div>
      </div>

      <!-- 信息区域 -->
      <div class="info-area">
        <div class="title-row">
          <h2>{{ dish.name }}</h2>
          <el-tag v-if="dish.category" :type="categoryTag(dish)" size="small">
            {{ dish.category }}
          </el-tag>
        </div>

        <p class="desc">{{ dish.description || '暂无描述' }}</p>

        <el-row :gutter="16" class="nutrient-row">
          <el-col :span="6">
            <div class="nutrient-box">
              <div class="n-val">{{ dish.calorie ?? '-' }}</div>
              <div class="n-label">热量 kcal</div>
            </div>
          </el-col>
          <el-col :span="6">
            <div class="nutrient-box">
              <div class="n-val">{{ dish.protein_g ?? '-' }}</div>
              <div class="n-label">蛋白质 g</div>
            </div>
          </el-col>
          <el-col :span="6">
            <div class="nutrient-box">
              <div class="n-val">{{ dish.fat_g ?? '-' }}</div>
              <div class="n-label">脂肪 g</div>
            </div>
          </el-col>
          <el-col :span="6">
            <div class="nutrient-box">
              <div class="n-val">{{ dish.carb_g ?? '-' }}</div>
              <div class="n-label">碳水 g</div>
            </div>
          </el-col>
        </el-row>

        <el-descriptions :column="2" size="small" style="margin-top:16px">
          <el-descriptions-item label="口味" v-if="dish.taste">
            {{ dish.taste }}
          </el-descriptions-item>
          <el-descriptions-item label="食材" v-if="dish.ingredients">
            {{ dish.ingredients }}
          </el-descriptions-item>
          <el-descriptions-item label="辣度">
            <el-rate :model-value="dish.spicy_level" disabled :max="5" />
          </el-descriptions-item>
          <el-descriptions-item label="素食">
            <el-tag :type="dish.is_vegetarian ? 'success' : 'info'" size="small">
              {{ dish.is_vegetarian ? '是' : '否' }}
            </el-tag>
          </el-descriptions-item>
        </el-descriptions>

        <div class="price-row">
          <span class="price">¥{{ dish.price }}</span>
          <el-button type="primary" @click="goBack">再推荐一次</el-button>
        </div>
      </div>
    </el-card>
  </div>
</template>

<style scoped>
.detail-page { padding: 24px; max-width: 900px; margin: 0 auto }
.dish-card   { border-radius: 12px; overflow: hidden }
.img-area    { width: 100%; height: 280px; background: #f5f7fa;
               display: flex; align-items: center; justify-content: center }
.dish-img    { width: 100%; height: 100%; object-fit: cover }
.img-placeholder { font-size: 80px }
.info-area   { padding: 24px }
.title-row   { display: flex; align-items: center; gap: 12px; margin-bottom: 8px }
.desc        { color: #606266; font-size: 14px; line-height: 1.6; margin-bottom: 12px }
.nutrient-row { margin-top: 16px }
.nutrient-box {
  text-align: center; padding: 12px 0;
  background: #f5f7fa; border-radius: 8px;
}
.n-val    { font-size: 20px; font-weight: 600; color: #303133 }
.n-label  { font-size: 12px; color: #909399; margin-top: 2px }
.price-row {
  margin-top: 24px; display: flex; align-items: center;
  justify-content: space-between;
}
.price { font-size: 28px; font-weight: 700; color: #f56c6c }
</style>
