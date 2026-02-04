<template>
  <div class="result-show" v-if="ocrResult">
    <el-card shadow="hover" class="result-card">
      <template #header>
        <div class="card-header">
          <span>识别结果</span>
          <div class="card-actions">
            <el-button
              type="primary"
              icon="CopyDocument"
              size="small"
              @click="copyResult"
            >
              复制全部
            </el-button>
            <el-button
              type="success"
              icon="Download"
              size="small"
              @click="exportTXT"
            >
              导出为TXT
            </el-button>
            <el-button
              type="warning"
              icon="RefreshLeft"
              size="small"
              @click="clearResult"
            >
              清空结果
            </el-button>
          </div>
        </div>
      </template>
      <!-- 结构化信息展示（票据/简历） -->
      <div v-if="Object.keys(structInfo).length" class="struct-info">
        <el-divider content-position="left">结构化提取信息</el-divider>
        <el-descriptions :column="2" border style="margin-bottom: 16px;">
          <el-descriptions-item
            v-for="(value, key) in structInfo"
            :key="key"
            :label="key"
          >
            {{ value || '未识别到' }}
          </el-descriptions-item>
        </el-descriptions>
      </div>
      <!-- 纯文字结果展示（可编辑） -->
      <el-divider content-position="left" v-if="Object.keys(structInfo).length">纯文字结果（可编辑）</el-divider>
      <el-input
        v-model="pureText"
        type="textarea"
        :rows="10"
        placeholder="识别结果将显示在这里..."
        class="result-textarea"
      />
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, defineProps, defineEmits, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { saveAs } from 'file-saver'
import type { OcrResult, BatchOcrResult } from '@/types/ocr'

// 定义props：接收识别结果、提取类型、识别方式
const props = defineProps<{
  ocrResult: OcrResult | BatchOcrResult | null
  extractType: string
  ocrType: 'single' | 'batch' | 'screenshot'
}>()

// 定义事件：清空结果
const emit = defineEmits(['clearResult'])

// 纯文字结果（可编辑）
const pureText = ref('')
// 结构化信息
const structInfo = ref<Record<string, string>>({})

// 监听识别结果变化，更新展示
watch(
  () => props.ocrResult,
  (newVal) => {
    if (!newVal) {
      pureText.value = ''
      structInfo.value = {}
      return
    }
    // 区分单文件/截图 和 批量识别
    if (props.ocrType === 'single' || props.ocrType === 'screenshot') {
      const res = newVal as OcrResult
      pureText.value = res.pure_text || ''
      structInfo.value = res.struct_info || {}
    } else if (props.ocrType === 'batch') {
      const res = newVal as BatchOcrResult
      pureText.value = res.summary_text || ''
      structInfo.value = {}
    }
  },
  { immediate: true, deep: true }
)

// 复制结果
const copyResult = () => {
  if (!pureText.value) {
    ElMessage.warning('无识别结果可复制')
    return
  }
  navigator.clipboard.writeText(pureText.value).then(() => {
    ElMessage.success('复制成功')
  }).catch(() => {
    ElMessage.error('复制失败，请手动复制')
  })
}

// 导出为TXT
const exportTXT = () => {
  if (!pureText.value) {
    ElMessage.warning('无识别结果可导出')
    return
  }
  // 构造TXT文件
  const blob = new Blob([pureText.value], { type: 'text/plain;charset=utf-8' })
  saveAs(blob, `OCR识别结果_${new Date().getTime()}.txt`)
}

// 清空结果
const clearResult = () => {
  pureText.value = ''
  structInfo.value = {}
  emit('clearResult')
}
</script>

<style scoped>
.result-show {
  width: 100%;
  margin-top: 24px;
}
.result-card {
  width: 100%;
}
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.card-actions {
  display: flex;
  gap: 8px;
}
.struct-info {
  margin-bottom: 8px;
}
.result-textarea {
  width: 100%;
  resize: vertical;
}
</style>