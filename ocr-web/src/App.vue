<script setup lang="ts">
import { ref, computed } from "vue";
import SingleOcr from "./components/SingleFileOcr.vue";
import BatchOcr from "./components/BatchFileOcr.vue";
import ScreenshotOcr from "./components/ScreenshotOcr.vue";
import { ElMessage } from "element-plus";
import request from "@/utils/request";
import FileSaver from "file-saver";

const activeTab = ref("single");

const singleOcrRef = ref();
const batchOcrRef = ref();
const screenshotOcrRef = ref();

const isScreenshotSupported = computed(() => {
  return !!(navigator.mediaDevices && navigator.mediaDevices.getDisplayMedia);
});


const ocrResultText = ref("");
const loading = ref(false);

const handleConfirm = async () => {
  loading.value = true;
  ocrResultText.value = "";
  try {
    switch (activeTab.value) {
      case "single":
        await handleSingleOcr();
        break;
      case "batch":
        await handleBatchOcr();
        break;
      case "screenshot":
        await handleScreenshotOcr();
        break;
    }
  } catch (error: any) {
    ElMessage.error(error.message || "识别失败，请检查后端服务");
  } finally {
    loading.value = false;
  }
};

const handleSingleOcr = async () => {
  const data = await singleOcrRef.value.getOcrData();
  if (!data) return;

  const res = await request.post("/api/ocr/single", data.formData);
  ocrResultText.value = res.data.pure_text;
  if (Object.keys(res.data.struct_info).length > 0) {
    ocrResultText.value += "\n\n--- 结构化信息 ---\n";
    ocrResultText.value += JSON.stringify(res.data.struct_info, null, 2);
  }
};

const handleBatchOcr = async () => {
  const data = await batchOcrRef.value.getOcrData();
  if (!data) return;

  const res = await request.post("/api/ocr/batch", data.formData);

  ocrResultText.value = JSON.stringify(res.data.batch_result, null, 2);
  ElMessage.success("批量识别完成！结果已显示，可用于导出Excel。");

  if (data.exportNow) {
    ElMessage.info("正在准备导出Excel文件...");
    const formData = new FormData();
    formData.append("batch_result", ocrResultText.value);
    const exportRes = await request.post("/api/ocr/export-excel", formData, {
      responseType: "blob", // 必须指定响应类型为blob
    });

    FileSaver.saveAs(exportRes.data, "OCR批量识别结果.xlsx");
    ElMessage.success("Excel文件已导出！");
  }
};

const handleScreenshotOcr = async () => {
  const data = await screenshotOcrRef.value.getOcrData();
  if (!data) return;

  const res = await request.post("/api/ocr/screenshot", data.jsonData, {
    params: { extract_type: data.extractType },
  });
  ocrResultText.value = res.data.pure_text;
  if (Object.keys(res.data.struct_info).length > 0) {
    ocrResultText.value += "\n\n--- 结构化信息 ---\n";
    ocrResultText.value += JSON.stringify(res.data.struct_info, null, 2);
  }
};
</script>

<template>
  <div id="app">
    <el-container class="main-container">
      <el-header class="main-header">
        <h1>通用OCR识别工具</h1>
        <p class="subtitle">高效、精准，支持单文件、批量及截图识别</p>
      </el-header>
      <el-main class="main-content">
        <div class="content-wrapper">
          <el-row :gutter="20">
            <el-col :xs="24" :sm="24" :md="12" class="control-col">
              <el-card class="box-card">
                <el-tabs v-model="activeTab" stretch>
                  <el-tab-pane label="单张识别" name="single">
                    <SingleOcr ref="singleOcrRef" />
                  </el-tab-pane>
                  <el-tab-pane label="批量识别" name="batch">
                    <BatchOcr ref="batchOcrRef" />
                  </el-tab-pane>
                  <el-tab-pane
                    label="截图识别"
                    name="screenshot"
                    v-if="isScreenshotSupported"
                  >
                    <ScreenshotOcr ref="screenshotOcrRef" />
                  </el-tab-pane>
                </el-tabs>
              </el-card>
            </el-col>

            <el-col :xs="24" :sm="24" :md="12" class="result-col">
              <el-card
                class="box-card result-card"
                v-loading="loading"
                element-loading-text="正在玩命识别中..."
                element-loading-background="rgba(255, 255, 255, 0.7)"
              >
                <template #header>
                  <div class="card-header">
                    <span>识别结果</span>
                  </div>
                </template>
                <pre class="result-text">{{
                  ocrResultText || "识别结果将显示在这里"
                }}</pre>
              </el-card>
            </el-col>
          </el-row>
        </div>
      </el-main>
      <el-footer class="main-footer">
        <el-button
          type="primary"
          size="large"
          @click="handleConfirm"
          :loading="loading"
          round
          class="confirm-btn"
          >确定识别</el-button
        >
      </el-footer>
    </el-container>
  </div>
</template>

<style>
#app {
  font-family: "Helvetica Neue", Helvetica, "PingFang SC", "Hiragino Sans GB",
    "Microsoft YaHei", "微软雅黑", Arial, sans-serif;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
  color: #2c3e50;
  background-color: #f4f5f7;
}

.main-container {
  min-height: 100vh;
}

.main-header {
  text-align: center;
  padding: 40px 20px 20px;
  background: white;
  border-bottom: 1px solid #e4e7ed;
}

.main-header h1 {
  margin: 0;
  font-size: 2.5rem;
  color: #303133;
}

.main-header .subtitle {
  color: #909399;
  margin-top: 8px;
  font-size: 1rem;
}

.main-content {
  padding: 20px;
}

.content-wrapper {
  max-width: 1400px;
  margin: 0 auto;
}

.control-col,
.result-col {
  margin-bottom: 20px;
}

.box-card {
  border-radius: 12px;
  border: 1px solid #e4e7ed;
  transition: box-shadow 0.3s;
  height: 100%;
  min-height: 500px; /* 保证卡片在并排时高度一致 */
}

.box-card:hover {
  box-shadow: 0 6px 18px rgba(0, 0, 0, 0.1);
}

.card-header {
  font-weight: bold;
  font-size: 1.1rem;
}

.result-text {
  white-space: pre-wrap;
  word-break: break-all;
  min-height: 400px;
  font-family: "SFMono-Regular", Consolas, "Liberation Mono", Menlo, Courier,
    monospace;
  background-color: #f9fafb;
  padding: 15px;
  border-radius: 8px;
  color: #5e6d82;
  line-height: 1.6;
}

.main-footer {
  display: flex;
  justify-content: center;
  align-items: center;
  padding: 20px 0 40px;
  background: white;
  border-top: 1px solid #e4e7ed;
}

.confirm-btn {
  min-width: 200px;
  font-size: 1.1rem;
  box-shadow: 0 4px 12px rgba(64, 158, 255, 0.3);
}

/* 响应式调整 */
@media (max-width: 768px) {
  .main-header {
    padding: 20px;
  }
  .main-header h1 {
    font-size: 1.8rem;
  }
  .main-header .subtitle {
    font-size: 0.9rem;
  }
  .box-card {
    min-height: auto; /* 在移动端取消最小高度限制 */
  }
}
</style>