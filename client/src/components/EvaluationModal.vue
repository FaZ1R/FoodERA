<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Star, StarFilled } from '@element-plus/icons-vue'
import http from '../api/http'

const router = useRouter()
const visible = ref(false)
const rating = ref(0)
const hoverRating = ref(0)
const feedback = ref('')
const submitting = ref(false)
const success = ref(false)

onMounted(async () => {
  // 检查是否今天已弹过
  const lastPopup = localStorage.getItem('eval_popup_date')
  const today = new Date().toDateString()
  if (lastPopup === today) return

  try {
    const res: any = await http.get('/eval/popup/')
    if (res.need_popup) {
      localStorage.setItem('eval_popup_date', today)
      visible.value = true
    }
  } catch {
    // 接口失败不弹窗
  }
})

async function submitRating() {
  if (rating.value === 0) {
    ElMessage.warning('请先打分哦～')
    return
  }
  submitting.value = true
  try {
    const res: any = await http.post('/eval/rating/', {
      rating: rating.value,
      feedback: feedback.value
    })
    ElMessage.success({ message: `感谢评价！+${res.credits_earned}积分`, duration: 3000 })
    success.value = true
    setTimeout(() => { visible.value = false }, 2000)
  } catch {
    // 错误已由拦截器处理
  } finally {
    submitting.value = false
  }
}

function goToSurvey() {
  visible.value = false
  router.push('/user/survey')
}

function handleClose() {
  // 不强制，可以关闭
}
</script>

<template>
  <el-dialog
    v-model="visible"
    title=""
    width="420px"
    :close-on-click-modal="false"
    :show-close="!success"
    center
    @close="handleClose"
  >
    <template v-if="!success">
      <div class="eval-dialog">
        <div class="eval-header">
          <div class="eval-emoji">🤔</div>
          <h3 class="eval-title">使用体验怎么样？</h3>
          <p class="eval-sub">你的反馈能帮助我们做得更好</p>
        </div>

        <!-- 星级评分 -->
        <div class="star-row">
          <span
            v-for="i in 5"
            :key="i"
            class="star-item"
            @click="rating = i"
            @mouseenter="hoverRating = i"
            @mouseleave="hoverRating = 0"
          >
            <el-icon :size="36">
              <StarFilled v-if="(hoverRating || rating) >= i" style="color: #ffc107" />
              <Star v-else style="color: #dcdfe6" />
            </el-icon>
          </span>
        </div>
        <div class="rating-label">{{ ['','不太好','还可以','不错','很好','太棒了'][rating] }}</div>

        <!-- 快速反馈 -->
        <el-input
          v-model="feedback"
          type="textarea"
          :rows="2"
          placeholder="说说你的感受吧（选填）"
          maxlength="200"
          show-word-limit
          class="eval-input"
        />

        <!-- 操作按钮 -->
        <div class="eval-actions">
          <el-button
            type="primary"
            size="large"
            round
            :loading="submitting"
            @click="submitRating"
          >
            提交评价
          </el-button>
          <el-button
            size="large"
            round
            plain
            @click="goToSurvey"
          >
            详细评价 ✍️
          </el-button>
        </div>

        <p class="eval-hint">完成问卷可获得<strong> 30积分 </strong>奖励哦～</p>
      </div>
    </template>

    <template v-else>
      <div class="eval-success">
        <div class="success-icon">🎉</div>
        <h3>评价提交成功！</h3>
        <p>感谢你的反馈，+5 积分已到账</p>
      </div>
    </template>
  </el-dialog>
</template>

<style scoped>
.eval-dialog {
  text-align: center;
  padding: 10px 0;
}
.eval-header {
  margin-bottom: 20px;
}
.eval-emoji {
  font-size: 48px;
  margin-bottom: 8px;
}
.eval-title {
  margin: 0;
  font-size: 20px;
  color: #303133;
}
.eval-sub {
  margin: 6px 0 0 0;
  font-size: 13px;
  color: #909399;
}

.star-row {
  display: flex;
  justify-content: center;
  gap: 8px;
  margin-bottom: 6px;
}
.star-item {
  cursor: pointer;
  transition: transform 0.15s;
}
.star-item:hover {
  transform: scale(1.2);
}
.rating-label {
  font-size: 14px;
  color: #b0b0b0;
  height: 22px;
  margin-bottom: 16px;
}

.eval-input {
  margin-bottom: 20px;
}

.eval-actions {
  display: flex;
  flex-direction: column;
  gap: 10px;
  align-items: center;
}
.eval-actions .el-button {
  width: 220px;
}
.eval-hint {
  margin: 14px 0 0 0;
  font-size: 12px;
  color: #c0c4cc;
}
.eval-hint strong {
  color: #f56c6c;
}

.eval-success {
  text-align: center;
  padding: 30px 0;
}
.success-icon {
  font-size: 56px;
  margin-bottom: 12px;
}
.eval-success h3 {
  margin: 0 0 8px 0;
  color: #303133;
}
.eval-success p {
  color: #909399;
  font-size: 14px;
}
</style>
