<script setup lang="ts">
import { ref, onMounted } from 'vue'
import http from '../../api/http'

interface EvalItem {
  id: number; user_id: number; username: string; nickname: string
  rating: number | null; feedback: string | null
  is_survey: number; credits: number; created_at: string
}

const evaluations = ref<EvalItem[]>([])
const loading = ref(true)
const expanded = ref<Record<number, boolean>>({})

function toggleExpand(id: number) {
  expanded.value[id] = !expanded.value[id]
}

function parseFeedback(feedback: string | null): Record<string, any> | null {
  if (!feedback) return null
  try { return JSON.parse(feedback) } catch { return null }
}

const qLabels: Record<string, string> = {
  q1_match: '推荐菜品是否符合口味',
  q2_variety: '菜品种类是否丰富',
  q3_ui: '界面体验是否良好',
  q4_speed: '响应速度是否满意',
  q5_willing: '是否愿意推荐给同学',
  suggestion: '意见建议',
}

function starIcons(score: number): string {
  const n = Math.round(score || 0)
  return '⭐'.repeat(n) + '☆'.repeat(5 - n)
}

onMounted(async () => {
  try {
    const res = await http.get<{ results: EvalItem[] }>('/eval/admin/')
    evaluations.value = res.results || []
  } finally { loading.value = false }
})
</script>

<template>
  <div class="eval-page">
    <h2 class="page-title">用户评价管理</h2>

    <el-table v-loading="loading" :data="evaluations" stripe border style="width:100%">
      <el-table-column prop="id" label="ID" width="70" />
      <el-table-column prop="nickname" label="用户" width="120" />
      <el-table-column label="评分" width="150">
        <template #default="{ row }">
          <span class="stars">{{ starIcons(row.rating) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="类型" width="100">
        <template #default="{ row }">
          <el-tag :type="row.is_survey ? 'warning' : 'info'" size="small">
            {{ row.is_survey ? '详细问卷' : '快速评分' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="credits" label="积分" width="80" />
      <el-table-column prop="created_at" label="提交时间" width="170" />
      <el-table-column label="反馈" min-width="300">
        <template #default="{ row }">
          <template v-if="row.feedback">
            <!-- 快速评分：纯文本直接显示 -->
            <span v-if="!row.is_survey" class="feedback-text">{{ row.feedback }}</span>
            <!-- 详细问卷：显示摘要 + 展开按钮 -->
            <template v-else>
              <span class="feedback-summary">
                {{ parseFeedback(row.feedback)?.suggestion?.slice(0, 30) || '查看问卷详情' }}
              </span>
              <el-button size="small" text type="primary" @click="toggleExpand(row.id)" style="margin-left:8px">
                {{ expanded[row.id] ? '收起' : '展开' }}
              </el-button>
              <div v-if="expanded[row.id] && parseFeedback(row.feedback)" class="survey-detail">
                <div
                  v-for="([key, val]) in Object.entries(parseFeedback(row.feedback)!)"
                  :key="key"
                  class="survey-row"
                >
                  <span class="survey-label">{{ qLabels[key] || key }}</span>
                  <span v-if="typeof val === 'number'" class="stars">{{ starIcons(val) }}</span>
                  <span v-else class="survey-value">{{ val }}</span>
                </div>
              </div>
            </template>
          </template>
          <span v-else style="color:#c0c4cc">无文字反馈</span>
        </template>
      </el-table-column>
    </el-table>

    <el-empty v-if="!loading && evaluations.length === 0" description="暂无评价记录" />
  </div>
</template>

<style scoped>
.eval-page { padding: 4px }
.page-title { font-size: 18px; color: #303133; margin: 0 0 16px }

.stars { font-size: 14px; letter-spacing: 1px; white-space: nowrap }
.feedback-text { color: #606266; font-size: 13px }
.feedback-summary { color: #909399; font-size: 13px }

.survey-detail {
  margin-top: 10px; padding: 12px 16px;
  background: #f5f7fa; border-radius: 8px;
  display: flex; flex-direction: column; gap: 8px;
}
.survey-row { display: flex; align-items: center; gap: 12px; font-size: 13px }
.survey-label { color: #909399; min-width: 140px; flex-shrink: 0 }
.survey-value { color: #303133 }
</style>
