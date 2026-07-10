<script setup lang="ts">
import { onMounted, reactive, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { Refresh, Food, Plus, Close } from '@element-plus/icons-vue'
import http from '../../api/http'

const form = reactive<any>({})
const plan = ref<any>(null)
const planLoading = ref(false)

/* ---------- 过敏原 & 口味偏好：标签快速选择 + 自定义输入 ---------- */
const ALLERGY_OPTIONS = ['花生', '海鲜', '牛奶', '鸡蛋', '大豆', '小麦', '坚果', '芒果', '虾', '螃蟹', '无']
const TASTE_OPTIONS   = ['辣', '微辣', '麻辣', '甜', '酸', '咸', '清淡', '鲜', '香', '苦']

const allergyTags = ref<string[]>([])       // 从预设选项中选中的
const allergyCustom = ref<string[]>([])     // 用户自行输入的
const allergyInput = ref('')
const allergyInputVisible = ref(false)

const tasteTags = ref<string[]>([])
const tasteCustom = ref<string[]>([])
const tasteInput = ref('')
const tasteInputVisible = ref(false)

/** 将后端逗号字符串拆分为数组 */
function parseStr(val: string | undefined | null): string[] {
  if (!val) return []
  return val.split(/[,，、\s]+/).map(s => s.trim()).filter(Boolean)
}

/** 加载表单后，把已有值分配到预设标签和自定义标签 */
function syncTagsFromForm() {
  const aAll = parseStr(form.allergy)
  allergyTags.value = aAll.filter(v => ALLERGY_OPTIONS.includes(v))
  allergyCustom.value = aAll.filter(v => !ALLERGY_OPTIONS.includes(v))

  const tAll = parseStr(form.taste_prefer)
  tasteTags.value = tAll.filter(v => TASTE_OPTIONS.includes(v))
  tasteCustom.value = tAll.filter(v => !TASTE_OPTIONS.includes(v))
}

/** 将选中标签 + 自定义标签合并写回 form 字段 */
function syncFormFromTags() {
  const a = [...allergyTags.value, ...allergyCustom.value]
  form.allergy = a.length ? a.join(',') : ''
  const t = [...tasteTags.value, ...tasteCustom.value]
  form.taste_prefer = t.length ? t.join(',') : ''
}

/** 切换预设标签选中状态 */
function toggleTag(list: 'allergy' | 'taste', option: string) {
  const tags = list === 'allergy' ? allergyTags : tasteTags
  const idx = tags.value.indexOf(option)
  if (idx >= 0) {
    tags.value.splice(idx, 1)
  } else {
    // "无" 互斥
    if (option === '无') {
      tags.value = ['无']
    } else {
      tags.value = tags.value.filter(v => v !== '无')
      tags.value.push(option)
    }
  }
  syncFormFromTags()
}

/** 添加自定义标签 */
function addCustom(list: 'allergy' | 'taste') {
  const input = list === 'allergy' ? allergyInput : tasteInput
  const custom = list === 'allergy' ? allergyCustom : tasteCustom
  const val = input.value.trim()
  if (!val) return
  if (!custom.value.includes(val)) {
    custom.value.push(val)
  }
  input.value = ''
  if (list === 'allergy') allergyInputVisible.value = false
  else tasteInputVisible.value = false
  syncFormFromTags()
}

/** 删除自定义标签 */
function removeCustom(list: 'allergy' | 'taste', item: string) {
  const custom = list === 'allergy' ? allergyCustom : tasteCustom
  const idx = custom.value.indexOf(item)
  if (idx >= 0) custom.value.splice(idx, 1)
  syncFormFromTags()
}

onMounted(async () => {
  Object.assign(form, await http.get('/users/profile/'))
  syncTagsFromForm()
  loadPlan()
})

async function save() {
  syncFormFromTags()
  await http.put('/users/profile/', form)
  ElMessage.success('已保存')
  loadPlan()
}

async function loadPlan() {
  planLoading.value = true
  try {
    plan.value = await http.get('/rag/plan/')
  } catch {
    // 错误已由拦截器提示
  } finally {
    planLoading.value = false
  }
}

function bmiColor(bmi: number): string {
  if (bmi < 18.5) return '#e6a23c'
  if (bmi < 25) return '#67c23a'
  if (bmi < 28) return '#e6a23c'
  return '#f56c6c'
}

// 提取BMI数值
function extractBmi(text: string): number | null {
  const m = text?.match(/BMI[\s:：]*(\d+\.?\d*)/)
  return m ? parseFloat(m[1]) : null
}
</script>

<template>
  <div class="profile-page">
    <!-- ========== 个人定制计划卡片 ========== -->
    <div class="plan-section" v-loading="planLoading">
      <template v-if="plan && !planLoading">
        <!-- 顶部横幅 -->
        <div class="plan-banner">
          <div class="banner-bg"></div>
          <div class="banner-content">
            <div class="banner-left">
              <div class="banner-icon">🍽️</div>
              <div>
                <h2 class="banner-title">个人定制计划</h2>
                <p class="banner-sub">{{ plan.summary }}</p>
              </div>
            </div>
            <el-button
              type="primary"
              round
              size="small"
              :loading="planLoading"
              @click="loadPlan"
            >
              <el-icon style="margin-right:4px"><Refresh /></el-icon>
              刷新计划
            </el-button>
          </div>
        </div>

        <!-- 内容卡片网格 -->
        <div class="plan-grid">
          <!-- 人群画像卡 -->
          <div class="plan-card crowd-card">
            <div class="card-header">
              <span class="card-icon">👤</span>
              <span class="card-title">人群画像</span>
            </div>
            <div class="crowd-name">{{ plan.crowd }}</div>
            <div class="crowd-tags">
              <span
                v-for="tag in plan.crowd_tags"
                :key="tag"
                class="crowd-tag"
              >{{ tag }}</span>
            </div>
          </div>

          <!-- 每日营养目标卡 -->
          <div class="plan-card target-card">
            <div class="card-header">
              <span class="card-icon">🎯</span>
              <span class="card-title">每日营养目标</span>
            </div>
            <div class="target-grid">
              <div class="target-item">
                <div class="target-value">{{ plan.daily_targets?.calories || '-' }}</div>
                <div class="target-unit">千卡/天</div>
                <div class="target-label">热量</div>
              </div>
              <div class="target-item">
                <div class="target-value">{{ plan.daily_targets?.protein || '-' }}</div>
                <div class="target-unit">g/天</div>
                <div class="target-label">蛋白质</div>
              </div>
              <div class="target-item">
                <div class="target-value">{{ plan.daily_targets?.carbs || '-' }}</div>
                <div class="target-unit">g/天</div>
                <div class="target-label">碳水</div>
              </div>
              <div class="target-item">
                <div class="target-value">{{ plan.daily_targets?.fat || '-' }}</div>
                <div class="target-unit">g/天</div>
                <div class="target-label">脂肪</div>
              </div>
            </div>
            <div class="lunch-target">
              <el-icon style="color:#f56c6c"><Food /></el-icon>
              午餐建议：<strong>{{ plan.lunch_target }}</strong>
            </div>
          </div>

          <!-- 口味偏好卡 -->
          <div class="plan-card taste-card">
            <div class="card-header">
              <span class="card-icon">👅</span>
              <span class="card-title">口味分析</span>
            </div>
            <p class="card-text">{{ plan.taste_analysis }}</p>
          </div>

          <!-- 健康建议卡 -->
          <div class="plan-card health-card">
            <div class="card-header">
              <span class="card-icon">💪</span>
              <span class="card-title">健康建议</span>
            </div>
            <p class="card-text">{{ plan.health_advice }}</p>
            <div v-if="extractBmi(plan.health_advice)" class="bmi-badge"
              :style="{ background: bmiColor(extractBmi(plan.health_advice)!) }">
              BMI {{ extractBmi(plan.health_advice) }}
            </div>
          </div>

          <!-- 饮食小贴士卡 -->
          <div class="plan-card tips-card">
            <div class="card-header">
              <span class="card-icon">💡</span>
              <span class="card-title">饮食小贴士</span>
            </div>
            <div class="tips-list">
              <div
                v-for="(tip, i) in plan.tips"
                :key="i"
                class="tip-item"
              >
                <span class="tip-dot">{{ i + 1 }}</span>
                <span class="tip-text">{{ tip }}</span>
              </div>
            </div>
          </div>
        </div>
      </template>

      <!-- 骨架屏 -->
      <template v-if="planLoading && !plan">
        <div class="skeleton-banner"></div>
        <div class="skeleton-grid">
          <div class="skeleton-card" v-for="i in 4" :key="i"></div>
        </div>
      </template>
    </div>

    <!-- ========== 个人资料表单 ========== -->
    <el-card class="profile-form-card">
      <template #header>
        <div class="form-header">
          <span>📝 我的资料</span>
          <span class="form-hint">修改后保存将自动刷新定制计划</span>
        </div>
      </template>
      <el-form :model="form" label-width="100px" style="max-width:640px">
        <el-form-item label="昵称"><el-input v-model="form.nickname" /></el-form-item>
        <el-form-item label="性别">
          <el-select v-model="form.gender">
            <el-option label="男" :value="1" /><el-option label="女" :value="2" />
          </el-select>
        </el-form-item>
        <el-form-item label="身高cm"><el-input-number v-model="form.height_cm" /></el-form-item>
        <el-form-item label="体重kg"><el-input-number v-model="form.weight_kg" :precision="1" /></el-form-item>
        <el-form-item label="过敏原">
          <div class="tag-selector">
            <div class="tag-options">
              <span
                v-for="opt in ALLERGY_OPTIONS"
                :key="opt"
                class="tag-chip"
                :class="{ active: allergyTags.includes(opt) }"
                @click="toggleTag('allergy', opt)"
              >{{ opt }}</span>
            </div>
            <div class="custom-tags">
              <span
                v-for="item in allergyCustom"
                :key="item"
                class="custom-chip"
              >
                {{ item }}
                <el-icon class="custom-close" @click="removeCustom('allergy', item)"><Close /></el-icon>
              </span>
              <el-input
                v-if="allergyInputVisible"
                v-model="allergyInput"
                size="small"
                style="width:140px"
                placeholder="输入后回车"
                @keyup.enter="addCustom('allergy')"
                @blur="addCustom('allergy')"
              />
              <el-button
                v-else
                size="small"
                round
                plain
                @click="allergyInputVisible = true"
              >
                <el-icon style="margin-right:4px"><Plus /></el-icon>自定义
              </el-button>
            </div>
          </div>
        </el-form-item>
        <el-form-item label="口味偏好">
          <div class="tag-selector">
            <div class="tag-options">
              <span
                v-for="opt in TASTE_OPTIONS"
                :key="opt"
                class="tag-chip"
                :class="{ active: tasteTags.includes(opt) }"
                @click="toggleTag('taste', opt)"
              >{{ opt }}</span>
            </div>
            <div class="custom-tags">
              <span
                v-for="item in tasteCustom"
                :key="item"
                class="custom-chip"
              >
                {{ item }}
                <el-icon class="custom-close" @click="removeCustom('taste', item)"><Close /></el-icon>
              </span>
              <el-input
                v-if="tasteInputVisible"
                v-model="tasteInput"
                size="small"
                style="width:140px"
                placeholder="输入后回车"
                @keyup.enter="addCustom('taste')"
                @blur="addCustom('taste')"
              />
              <el-button
                v-else
                size="small"
                round
                plain
                @click="tasteInputVisible = true"
              >
                <el-icon style="margin-right:4px"><Plus /></el-icon>自定义
              </el-button>
            </div>
          </div>
        </el-form-item>
        <el-form-item label="健康目标">
          <el-select v-model="form.health_goal">
            <el-option label="减脂" value="减脂" />
            <el-option label="增肌" value="增肌" />
            <el-option label="普通" value="普通" />
          </el-select>
        </el-form-item>
        <el-button type="primary" @click="save">保存并刷新计划</el-button>
      </el-form>
    </el-card>
  </div>
</template>

<style scoped>
.profile-page {
  max-width: 960px;
  margin: 0 auto;
}

/* ========== 计划卡片区域 ========== */
.plan-section {
  margin-bottom: 24px;
}

/* 顶部横幅 */
.plan-banner {
  position: relative;
  border-radius: 16px;
  overflow: hidden;
  margin-bottom: 16px;
}
.banner-bg {
  position: absolute;
  inset: 0;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}
.banner-bg::before {
  content: '';
  position: absolute;
  top: -30%;
  right: -10%;
  width: 300px;
  height: 300px;
  border-radius: 50%;
  background: rgba(255,255,255,0.1);
}
.banner-bg::after {
  content: '';
  position: absolute;
  bottom: -40%;
  left: 20%;
  width: 200px;
  height: 200px;
  border-radius: 50%;
  background: rgba(255,255,255,0.08);
}
.banner-content {
  position: relative;
  z-index: 1;
  padding: 24px 28px;
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.banner-left {
  display: flex;
  align-items: center;
  gap: 16px;
}
.banner-icon {
  font-size: 42px;
  filter: drop-shadow(0 2px 8px rgba(0,0,0,0.2));
}
.banner-title {
  color: #fff;
  font-size: 22px;
  margin: 0 0 4px 0;
  font-weight: 700;
}
.banner-sub {
  color: rgba(255,255,255,0.9);
  font-size: 14px;
  margin: 0;
}

/* 卡片网格 */
.plan-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 16px;
}
.plan-card {
  background: #fff;
  border-radius: 12px;
  padding: 20px;
  box-shadow: 0 2px 12px rgba(0,0,0,0.06);
  transition: transform 0.2s, box-shadow 0.2s;
}
.plan-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 6px 20px rgba(0,0,0,0.1);
}
.card-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 14px;
}
.card-icon {
  font-size: 20px;
}
.card-title {
  font-size: 15px;
  font-weight: 600;
  color: #303133;
}
.card-text {
  font-size: 14px;
  color: #606266;
  line-height: 1.6;
  margin: 0;
}

/* 人群画像卡 */
.crowd-card {
  grid-column: span 1;
}
.crowd-name {
  font-size: 20px;
  font-weight: 700;
  color: #303133;
  margin-bottom: 12px;
}
.crowd-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.crowd-tag {
  display: inline-block;
  padding: 4px 12px;
  border-radius: 20px;
  font-size: 12px;
  font-weight: 500;
  background: linear-gradient(135deg, #667eea20, #764ba220);
  color: #5b46c4;
  border: 1px solid #667eea30;
}

/* 营养目标卡 */
.target-card {
  grid-column: span 2;
}
.target-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
  margin-bottom: 16px;
}
.target-item {
  text-align: center;
  padding: 12px 8px;
  background: #f7f8fc;
  border-radius: 10px;
}
.target-value {
  font-size: 24px;
  font-weight: 800;
  color: #409eff;
  line-height: 1.2;
}
.target-unit {
  font-size: 11px;
  color: #909399;
  margin: 2px 0;
}
.target-label {
  font-size: 13px;
  color: #606266;
  font-weight: 500;
}
.lunch-target {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 10px 14px;
  background: #fef0f0;
  border-radius: 8px;
  font-size: 14px;
  color: #606266;
}
.lunch-target strong {
  color: #f56c6c;
}

/* 口味卡 */
.taste-card {
  grid-column: span 1;
}

/* 健康建议卡 */
.health-card {
  grid-column: span 1;
  position: relative;
}
.bmi-badge {
  display: inline-block;
  margin-top: 10px;
  padding: 4px 14px;
  border-radius: 16px;
  color: #fff;
  font-size: 13px;
  font-weight: 600;
}

/* 小贴士卡 */
.tips-card {
  grid-column: span 1;
}
.tips-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.tip-item {
  display: flex;
  align-items: flex-start;
  gap: 10px;
}
.tip-dot {
  flex-shrink: 0;
  width: 22px;
  height: 22px;
  border-radius: 50%;
  background: linear-gradient(135deg, #667eea, #764ba2);
  color: #fff;
  font-size: 12px;
  font-weight: 600;
  display: flex;
  align-items: center;
  justify-content: center;
}
.tip-text {
  font-size: 13px;
  color: #606266;
  line-height: 1.5;
  padding-top: 2px;
}

/* 骨架屏 */
.skeleton-banner {
  height: 100px;
  border-radius: 16px;
  background: linear-gradient(90deg, #f0f0f0 25%, #e0e0e0 50%, #f0f0f0 75%);
  background-size: 200% 100%;
  animation: shimmer 1.5s infinite;
  margin-bottom: 16px;
}
.skeleton-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 16px;
}
.skeleton-card {
  height: 140px;
  border-radius: 12px;
  background: linear-gradient(90deg, #f0f0f0 25%, #e0e0e0 50%, #f0f0f0 75%);
  background-size: 200% 100%;
  animation: shimmer 1.5s infinite;
}
@keyframes shimmer {
  0% { background-position: 200% 0; }
  100% { background-position: -200% 0; }
}

/* 表单卡片 */
.profile-form-card {
  border-radius: 12px;
}
.form-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.form-hint {
  font-size: 12px;
  color: #909399;
}

/* 标签选择器 */
.tag-selector {
  display: flex;
  flex-direction: column;
  gap: 10px;
  width: 100%;
}
.tag-options {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.tag-chip {
  display: inline-flex;
  align-items: center;
  padding: 5px 14px;
  border-radius: 20px;
  font-size: 13px;
  cursor: pointer;
  user-select: none;
  border: 1px solid #dcdfe6;
  background: #f5f7fa;
  color: #606266;
  transition: all 0.2s;
}
.tag-chip:hover {
  border-color: #409eff;
  color: #409eff;
}
.tag-chip.active {
  background: linear-gradient(135deg, #667eea, #764ba2);
  border-color: transparent;
  color: #fff;
  font-weight: 500;
  box-shadow: 0 2px 8px rgba(102, 126, 234, 0.3);
}
.custom-tags {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}
.custom-chip {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 12px;
  border-radius: 20px;
  font-size: 13px;
  background: #e8f4ff;
  color: #1a73e8;
  border: 1px dashed #409eff60;
}
.custom-close {
  cursor: pointer;
  font-size: 12px;
  border-radius: 50%;
}
.custom-close:hover {
  color: #f56c6c;
}

/* 响应式 */
@media (max-width: 768px) {
  .plan-grid {
    grid-template-columns: 1fr;
  }
  .target-card,
  .crowd-card,
  .taste-card,
  .health-card,
  .tips-card {
    grid-column: span 1;
  }
  .target-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}
</style>
