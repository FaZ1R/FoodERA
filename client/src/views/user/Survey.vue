<script setup lang="ts">
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Star, StarFilled } from '@element-plus/icons-vue'
import http from '../../api/http'

const router = useRouter()

const rating = ref(0)
const hoverRating = ref(0)
const submitting = ref(false)
const finished = ref(false)

const form = reactive({
  q1_match: 0,
  q2_variety: 0,
  q3_ui: 0,
  q4_speed: 0,
  q5_willing: 0,
  suggestion: ''
})

const questions = [
  { key: 'q1_match',   label: '推荐的菜品符合你的口味吗？' },
  { key: 'q2_variety', label: '菜品种类是否丰富？' },
  { key: 'q3_ui',      label: '界面操作体验如何？' },
  { key: 'q4_speed',   label: '系统响应速度满意吗？' },
  { key: 'q5_willing', label: '你愿意把本平台推荐给同学吗？' },
]

const scoreLabels = ['-', '很差', '较差', '一般', '较好', '很好']

async function submit() {
  if (rating.value === 0) {
    ElMessage.warning('请先给个综合评分')
    return
  }
  submitting.value = true
  try {
    const res: any = await http.post('/eval/survey/', {
      rating: rating.value,
      ...form
    })
    ElMessage.success({ message: `问卷提交成功！+${res.credits_earned}积分已到账`, duration: 4000 })
    finished.value = true
  } catch {
    // 拦截器已处理
  } finally {
    submitting.value = false
  }
}

function goBack() {
  router.push('/user/home')
}
</script>

<template>
  <div class="survey-page">
    <template v-if="!finished">
      <div class="survey-card">
        <h2 class="survey-title">📋 满意度调研</h2>
        <p class="survey-sub">你的意见能让推荐更懂你，完成问卷可获 <strong style="color:#f56c6c">30积分</strong></p>

        <!-- 综合评分 -->
        <div class="survey-section">
          <div class="q-label">综合评分</div>
          <div class="star-row">
            <span
              v-for="i in 5"
              :key="i"
              class="star-item"
              @click="rating = i"
              @mouseenter="hoverRating = i"
              @mouseleave="hoverRating = 0"
            >
              <el-icon :size="32">
                <StarFilled v-if="(hoverRating || rating) >= i" style="color: #ffc107" />
                <Star v-else style="color: #dcdfe6" />
              </el-icon>
            </span>
            <span class="rating-text">{{ scoreLabels[rating] }}</span>
          </div>
        </div>

        <!-- 问卷题目 -->
        <div
          v-for="q in questions"
          :key="q.key"
          class="survey-section"
        >
          <div class="q-label">{{ q.label }}</div>
          <div class="score-row">
            <span
              v-for="s in 5"
              :key="s"
              class="score-chip"
              :class="{ active: (form as any)[q.key] === s }"
              @click="(form as any)[q.key] = s"
            >{{ s }}</span>
          </div>
        </div>

        <!-- 建议 -->
        <div class="survey-section">
          <div class="q-label">还有什么想对我们说的？（选填）</div>
          <el-input
            v-model="form.suggestion"
            type="textarea"
            :rows="3"
            placeholder="你的建议是我们进步的动力…"
            maxlength="500"
            show-word-limit
          />
        </div>

        <!-- 提交 -->
        <div class="survey-footer">
          <el-button type="primary" size="large" round :loading="submitting" @click="submit">
            🎁 提交问卷，领取积分
          </el-button>
          <el-button size="large" round plain @click="goBack">稍后再说</el-button>
        </div>
      </div>
    </template>

    <template v-else>
      <div class="survey-card result-card">
        <div class="result-icon">🎉</div>
        <h2>问卷提交完成！</h2>
        <div class="reward-display">
          <div class="reward-badge">+30</div>
          <div class="reward-text">积分已到账</div>
        </div>
        <p class="reward-hint">累计积分可在后续兑换优惠券等福利</p>
        <el-button type="primary" size="large" round @click="goBack">
          返回首页
        </el-button>
      </div>
    </template>
  </div>
</template>

<style scoped>
.survey-page {
  max-width: 640px;
  margin: 0 auto;
  padding: 24px 0;
}

.survey-card {
  background: #fff;
  border-radius: 16px;
  padding: 32px;
  box-shadow: 0 4px 24px rgba(0,0,0,0.06);
}
.survey-title {
  margin: 0 0 4px 0;
  font-size: 22px;
  color: #303133;
}
.survey-sub {
  margin: 0 0 28px 0;
  font-size: 14px;
  color: #909399;
}

.survey-section {
  margin-bottom: 24px;
}
.q-label {
  font-size: 14px;
  font-weight: 500;
  color: #303133;
  margin-bottom: 10px;
}

/* 星级 */
.star-row {
  display: flex;
  align-items: center;
  gap: 6px;
}
.star-item {
  cursor: pointer;
  transition: transform 0.15s;
}
.star-item:hover {
  transform: scale(1.2);
}
.rating-text {
  font-size: 14px;
  color: #b0b0b0;
  margin-left: 12px;
}

/* 五档评分按钮 */
.score-row {
  display: flex;
  gap: 10px;
}
.score-chip {
  width: 42px;
  height: 42px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  border: 2px solid #dcdfe6;
  font-size: 16px;
  font-weight: 600;
  color: #909399;
  cursor: pointer;
  transition: all 0.2s;
  user-select: none;
}
.score-chip:hover {
  border-color: #409eff;
  color: #409eff;
}
.score-chip.active {
  border-color: transparent;
  background: linear-gradient(135deg, #667eea, #764ba2);
  color: #fff;
  box-shadow: 0 2px 8px rgba(102,126,234,0.3);
}

/* 提交按钮 */
.survey-footer {
  display: flex;
  flex-direction: column;
  gap: 10px;
  align-items: center;
  margin-top: 8px;
}

/* 结果页 */
.result-card {
  text-align: center;
}
.result-icon {
  font-size: 64px;
  margin-bottom: 12px;
}
.result-card h2 {
  margin: 0 0 20px 0;
  color: #303133;
}
.reward-display {
  display: flex;
  align-items: baseline;
  justify-content: center;
  gap: 8px;
  margin-bottom: 8px;
}
.reward-badge {
  font-size: 36px;
  font-weight: 800;
  background: linear-gradient(135deg, #ffc107, #ff9800);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}
.reward-text {
  font-size: 18px;
  color: #303133;
  font-weight: 500;
}
.reward-hint {
  font-size: 13px;
  color: #909399;
  margin: 0 0 24px 0;
}

@media (max-width: 640px) {
  .survey-card {
    padding: 20px;
    border-radius: 12px;
  }
}
</style>
