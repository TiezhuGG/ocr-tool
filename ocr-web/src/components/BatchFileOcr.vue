<script setup lang="ts">
import { ref } from "vue";
import type { UploadFile } from "element-plus";
import { ElMessage } from "element-plus";

const fileList = ref<UploadFile[]>([]);
const extractType = ref("general");
const exportNow = ref(false); 

const getOcrData = () => {
  if (fileList.value.length === 0) {
    ElMessage.warning("请至少选择一个文件");
    return null;
  }

  const formData = new FormData();
  formData.append("extract_type", extractType.value);
  fileList.value.forEach((file) => {
    formData.append("files", file.raw as Blob);
  });

  return {
    formData,
    extractType: extractType.value,
    exportNow: exportNow.value,
  };
};

defineExpose({
  getOcrData,
});
</script>

<template>
  <div>
    <el-form-item label="提取类型">
      <el-radio-group v-model="extractType">
        <el-radio label="general">通用文字</el-radio>
        <el-radio label="invoice">发票</el-radio>
        <el-radio label="resume">简历</el-radio>
      </el-radio-group>
    </el-form-item>
    <el-upload
      v-model:file-list="fileList"
      action="#"
      multiple
      :auto-upload="false"
      accept=".jpg,.jpeg,.png,.bmp,.tiff,.pdf"
    >
      <el-button type="primary">选择文件</el-button>
      <template #tip>
        <div class="el-upload__tip">可同时选择多个文件进行批量识别</div>
      </template>
    </el-upload>
    <el-form-item label="完成后操作" class="export-option">
      <el-checkbox v-model="exportNow" label="立即导出为Excel" />
    </el-form-item>
  </div>
</template>

<style scoped>
.export-option {
  margin-top: 20px;
}
</style>
