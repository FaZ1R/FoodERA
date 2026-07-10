<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, ChatDotRound, Star, Delete, Back } from '@element-plus/icons-vue'
import http from '../../api/http'

/* ---------- 类型 ---------- */
interface Author { id: number; nickname: string }
interface Post {
  id: number
  author: Author
  title: string
  content: string
  image: string
  like_count: number
  comment_count: number
  is_liked: boolean
  created_at: string
}
interface Comment {
  id: number
  author: Author
  content: string
  created_at: string
}

// 后端 media 地址
const MEDIA_BASE = 'http://localhost:8000/media/'

/* ---------- 状态 ---------- */
const posts = ref<Post[]>([])
const loading = ref(false)
const showPostDialog = ref(false)
const postForm = ref({ title: '', content: '' })
const posting = ref(false)
const uploadFile = ref<File | null>(null)
const previewUrl = ref('')
const fileInput = ref<HTMLInputElement | null>(null)

// 详情视图
const detailPost = ref<Post | null>(null)
const comments = ref<Comment[]>([])
const commentText = ref('')
const loadingComments = ref(false)
const sendingComment = ref(false)

const currentUserId = Number(localStorage.getItem('uid') || 0)

/* ---------- 列表 ---------- */
onMounted(fetchPosts)

async function fetchPosts() {
  loading.value = true
  try {
    const res: any = await http.get('/community/posts/', { params: { page_size: 100 } })
    posts.value = Array.isArray(res) ? res : res.results || []
  } finally { loading.value = false }
}

/* ---------- 发帖 ---------- */
function openPostDialog() {
  postForm.value = { title: '', content: '' }
  uploadFile.value = null
  previewUrl.value = ''
  showPostDialog.value = true
}

function handleFileChange(file: any) {
  uploadFile.value = file.raw
  previewUrl.value = URL.createObjectURL(file.raw)
}

function triggerUpload() {
  fileInput.value?.click()
}

function onFileInputChange(e: Event) {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  if (file) {
    handleFileChange({ raw: file })
  }
  input.value = ''
}

function removeFile() {
  uploadFile.value = null
  if (previewUrl.value) {
    URL.revokeObjectURL(previewUrl.value)
    previewUrl.value = ''
  }
}

async function submitPost() {
  if (!postForm.value.title.trim()) { ElMessage.warning('请输入标题'); return }
  if (!postForm.value.content.trim()) { ElMessage.warning('请输入内容'); return }
  posting.value = true
  try {
    const fd = new FormData()
    fd.append('title', postForm.value.title.trim())
    fd.append('content', postForm.value.content.trim())
    if (uploadFile.value) {
      fd.append('image_file', uploadFile.value)
    }
    await http.post('/community/posts/', fd, {
      headers: { 'Content-Type': 'multipart/form-data' },
    } as any)
    ElMessage.success('发布成功！')
    showPostDialog.value = false
    removeFile()
    await fetchPosts()
  } catch { /* interceptor handles */ }
  finally { posting.value = false }
}

function imageUrl(post: Post): string {
  return post.image ? MEDIA_BASE + post.image : ''
}

/* ---------- 删除帖子 ---------- */
async function deletePost(post: Post) {
  try {
    await ElMessageBox.confirm(`确定删除「${post.title}」？`, '提示', { type: 'warning' })
    await http.delete(`/community/posts/${post.id}/`)
    ElMessage.success('已删除')
    if (detailPost.value?.id === post.id) detailPost.value = null
    await fetchPosts()
  } catch { /* cancelled */ }
}

/* ---------- 点赞 ---------- */
async function toggleLike(post: Post) {
  try {
    const res: any = await http.post(`/community/posts/${post.id}/like/`)
    post.is_liked = res.liked
    post.like_count = res.like_count
  } catch { /* */ }
}

/* ---------- 帖子详情 + 评论 ---------- */
async function openDetail(post: Post) {
  detailPost.value = post
  comments.value = []
  commentText.value = ''
  await fetchComments(post.id)
}

function backToList() {
  detailPost.value = null
}

async function fetchComments(postId: number) {
  loadingComments.value = true
  try {
    const res: any = await http.get(`/community/posts/${postId}/comments/`)
    comments.value = Array.isArray(res) ? res : res.results || []
  } finally { loadingComments.value = false }
}

async function submitComment() {
  if (!commentText.value.trim()) return
  if (!detailPost.value) return
  sendingComment.value = true
  try {
    await http.post(
      `/community/posts/${detailPost.value.id}/comments/`,
      { content: commentText.value.trim() }
    )
    commentText.value = ''
    await fetchComments(detailPost.value.id)
    detailPost.value.comment_count++
  } catch { /* */ }
  finally { sendingComment.value = false }
}

/* ---------- 时间格式化 ---------- */
function fmtTime(ts: string): string {
  if (!ts) return ''
  const d = new Date(ts)
  const now = new Date()
  const diff = (now.getTime() - d.getTime()) / 1000
  if (diff < 60) return '刚刚'
  if (diff < 3600) return `${Math.floor(diff / 60)}分钟前`
  if (diff < 86400) return `${Math.floor(diff / 3600)}小时前`
  if (diff < 604800) return `${Math.floor(diff / 86400)}天前`
  return d.toLocaleDateString('zh-CN')
}
</script>

<template>
  <div class="community-page">
    <!-- 列表视图 -->
    <template v-if="!detailPost">
      <div class="page-header">
        <h2>💬 校园社区</h2>
        <el-button type="primary" :icon="Plus" @click="openPostDialog">发布帖子</el-button>
      </div>

      <div v-loading="loading" class="post-list">
        <el-empty v-if="!loading && posts.length === 0" description="还没有帖子，快来发布第一条吧！" />

        <div v-for="post in posts" :key="post.id" class="post-card" @click="openDetail(post)">
          <div class="post-header">
            <div class="post-avatar">{{ post.author.nickname?.charAt(0) || '?' }}</div>
            <div class="post-meta">
              <span class="post-author">{{ post.author.nickname }}</span>
              <span class="post-time">{{ fmtTime(post.created_at) }}</span>
            </div>
            <el-button
              v-if="post.author.id === currentUserId"
              text type="danger" size="small" :icon="Delete"
              @click.stop="deletePost(post)"
              style="margin-left:auto"
            >删除</el-button>
          </div>

          <h3 class="post-title">{{ post.title }}</h3>
          <p class="post-content-preview">{{ post.content }}</p>
          <img v-if="post.image" :src="imageUrl(post)" class="post-thumb" />

          <div class="post-footer">
            <span
              class="footer-btn"
              :class="{ liked: post.is_liked }"
              @click.stop="toggleLike(post)"
            >
              <el-icon><Star /></el-icon>
              {{ post.like_count }}
            </span>
            <span class="footer-btn">
              <el-icon><ChatDotRound /></el-icon>
              {{ post.comment_count }}
            </span>
          </div>
        </div>
      </div>
    </template>

    <!-- 帖子详情视图 -->
    <template v-else>
      <div class="detail-view">
        <el-button :icon="Back" text @click="backToList" style="margin-bottom:16px">返回社区</el-button>

        <el-card class="detail-card" shadow="never">
          <div class="post-header">
            <div class="post-avatar">{{ detailPost.author.nickname?.charAt(0) || '?' }}</div>
            <div class="post-meta">
              <span class="post-author">{{ detailPost.author.nickname }}</span>
              <span class="post-time">{{ fmtTime(detailPost.created_at) }}</span>
            </div>
            <el-button
              v-if="detailPost.author.id === currentUserId"
              text type="danger" size="small" :icon="Delete"
              @click="deletePost(detailPost)"
              style="margin-left:auto"
            >删除</el-button>
          </div>

          <h2 class="detail-title">{{ detailPost.title }}</h2>
          <img v-if="detailPost.image" :src="imageUrl(detailPost)" class="detail-image" />
          <div class="detail-content">{{ detailPost.content }}</div>

          <div class="detail-footer">
            <el-button
              :type="detailPost.is_liked ? 'warning' : 'default'"
              round
              @click="toggleLike(detailPost)"
            >
              <el-icon style="margin-right:4px"><Star /></el-icon>
              {{ detailPost.is_liked ? '已赞' : '点赞' }} ({{ detailPost.like_count }})
            </el-button>
          </div>
        </el-card>

        <!-- 评论区 -->
        <div class="comment-section">
          <h3>💬 评论 ({{ comments.length }})</h3>

          <div class="comment-input">
            <el-input
              v-model="commentText"
              type="textarea"
              :rows="2"
              placeholder="写下你的评论..."
              maxlength="500"
            />
            <el-button
              type="primary"
              :loading="sendingComment"
              :disabled="!commentText.trim()"
              @click="submitComment"
              style="margin-top:8px"
            >发表评论</el-button>
          </div>

          <div v-loading="loadingComments" class="comment-list">
            <el-empty v-if="!loadingComments && comments.length === 0" description="还没有评论，来说点什么吧" :image-size="60" />
            <div v-for="c in comments" :key="c.id" class="comment-item">
              <div class="comment-avatar">{{ c.author.nickname?.charAt(0) || '?' }}</div>
              <div class="comment-body">
                <div class="comment-top">
                  <span class="comment-author">{{ c.author.nickname }}</span>
                  <span class="comment-time">{{ fmtTime(c.created_at) }}</span>
                </div>
                <p class="comment-text">{{ c.content }}</p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </template>

    <!-- 发帖弹窗 -->
    <el-dialog v-model="showPostDialog" title="发布帖子" width="560px" destroy-on-close @closed="removeFile">
      <el-form :model="postForm" label-width="0">
        <el-input
          v-model="postForm.title"
          placeholder="帖子标题"
          maxlength="100"
          show-word-limit
          style="margin-bottom:16px"
        />
        <el-input
          v-model="postForm.content"
          type="textarea"
          :rows="6"
          placeholder="分享你的想法、美食推荐、校园生活..."
          maxlength="2000"
          show-word-limit
          style="margin-bottom:16px"
        />
        <!-- 图片上传 -->
        <div class="upload-section">
          <div v-if="!previewUrl" class="upload-trigger" @click="triggerUpload">
            <el-icon :size="28" style="color:#c0c4cc"><Plus /></el-icon>
            <span>上传图片</span>
          </div>
          <div v-else class="upload-preview">
            <img :src="previewUrl" />
            <el-button class="remove-img" circle size="small" type="danger" :icon="Delete" @click="removeFile" />
          </div>
          <input
            ref="fileInput"
            type="file"
            accept="image/*"
            style="display:none"
            @change="onFileInputChange"
          />
        </div>
      </el-form>
      <template #footer>
        <el-button @click="showPostDialog = false">取消</el-button>
        <el-button type="primary" :loading="posting" @click="submitPost">发布</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.community-page { padding: 24px; max-width: 840px; margin: 0 auto }

/* 头部 */
.page-header {
  display: flex; align-items: center; margin-bottom: 20px
}
.page-header h2 {
  margin: 0; font-size: 22px; color: #303133; flex: 1
}

/* 帖子卡片 */
.post-card {
  background: #fff; border-radius: 12px; padding: 20px 24px;
  margin-bottom: 16px; cursor: pointer;
  box-shadow: 0 1px 4px rgba(0,0,0,0.06);
  transition: all .2s
}
.post-card:hover {
  box-shadow: 0 4px 16px rgba(0,0,0,0.1);
  transform: translateY(-2px)
}

.post-header {
  display: flex; align-items: center; gap: 10px; margin-bottom: 12px
}
.post-avatar {
  width: 36px; height: 36px; border-radius: 50%;
  background: linear-gradient(135deg, #409eff, #66b1ff);
  color: #fff; display: flex; align-items: center; justify-content: center;
  font-size: 16px; font-weight: 600; flex-shrink: 0
}
.post-meta { display: flex; flex-direction: column }
.post-author { font-size: 14px; color: #303133; font-weight: 500 }
.post-time { font-size: 12px; color: #c0c4cc }

.post-title {
  font-size: 17px; color: #303133; margin: 0 0 8px;
  font-weight: 600; line-height: 1.5
}
.post-content-preview {
  font-size: 14px; color: #606266; margin: 0;
  line-height: 1.6;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden
}

.post-footer {
  display: flex; gap: 24px; margin-top: 14px;
  padding-top: 12px; border-top: 1px solid #f5f5f5
}
.footer-btn {
  display: flex; align-items: center; gap: 4px;
  font-size: 14px; color: #909399; cursor: pointer;
  transition: color .2s
}
.footer-btn:hover { color: #409eff }
.footer-btn.liked { color: #e6a23c }

/* 详情视图 */
.detail-card {
  border-radius: 12px; margin-bottom: 24px
}
.detail-title {
  font-size: 22px; color: #303133; margin: 12px 0 16px; font-weight: 700
}
.detail-content {
  font-size: 15px; color: #303133; line-height: 1.8;
  white-space: pre-wrap; word-break: break-word
}
.detail-footer {
  margin-top: 20px; padding-top: 16px; border-top: 1px solid #f0f0f0
}

/* 评论区 */
.comment-section h3 {
  font-size: 16px; color: #303133; margin: 0 0 16px
}
.comment-input {
  background: #fff; border-radius: 10px; padding: 16px;
  margin-bottom: 20px; box-shadow: 0 1px 4px rgba(0,0,0,0.04)
}
.comment-input .el-button {
  width: 100%
}

.comment-list { min-height: 100px }
.comment-item {
  display: flex; gap: 12px; padding: 14px 0;
  border-bottom: 1px solid #f5f5f5
}
.comment-item:last-child { border-bottom: none }
.comment-avatar {
  width: 32px; height: 32px; border-radius: 50%;
  background: linear-gradient(135deg, #67c23a, #85ce61);
  color: #fff; display: flex; align-items: center; justify-content: center;
  font-size: 14px; font-weight: 600; flex-shrink: 0
}
.comment-body { flex: 1 }
.comment-top { display: flex; align-items: center; gap: 8px; margin-bottom: 4px }
.comment-author { font-size: 13px; color: #303133; font-weight: 500 }
.comment-time { font-size: 12px; color: #c0c4cc }
.comment-text {
  font-size: 14px; color: #606266; margin: 0; line-height: 1.6;
  white-space: pre-wrap; word-break: break-word
}

/* 帖子缩略图 */
.post-thumb {
  width: 100%; max-height: 180px; object-fit: cover;
  border-radius: 8px; margin-top: 10px
}

/* 详情图片 */
.detail-image {
  width: 100%; max-height: 360px; object-fit: cover;
  border-radius: 10px; margin-bottom: 16px
}

/* 图片上传区域 */
.upload-section { margin-bottom: 8px }
.upload-trigger {
  width: 100px; height: 100px; border: 2px dashed #dcdfe6;
  border-radius: 8px; display: flex; flex-direction: column;
  align-items: center; justify-content: center;
  gap: 4px; cursor: pointer; transition: all .2s;
  color: #c0c4cc; font-size: 12px
}
.upload-trigger:hover { border-color: #409eff; color: #409eff }
.upload-preview {
  position: relative; display: inline-block;
  width: 120px; height: 120px
}
.upload-preview img {
  width: 100%; height: 100%; object-fit: cover;
  border-radius: 8px
}
.remove-img {
  position: absolute; top: -8px; right: -8px
}
</style>
