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
      ref="uploadRef"
      action="#"
      :auto-upload="false"
      :on-change="handleFileChange"
      :on-exceed="handleExceed"
      :limit="1"
      :file-list="fileList"
      accept=".jpg,.jpeg,.png,.bmp,.tiff,.pdf"
    >
      <el-button type="primary">选择文件</el-button>
      <template #tip>
        <div class="el-upload__tip">支持JPG, PNG, PDF等格式的单文件识别</div>
      </template>
    </el-upload>
  </div>
</template>

<script setup lang="ts">
import { ref } from "vue";
import type { UploadInstance, UploadProps, UploadRawFile } from "element-plus";
import { ElMessage } from "element-plus";

const extractType = ref("general");
const fileList = ref<UploadRawFile[]>([]);
const uploadRef = ref<UploadInstance>();

const handleFileChange: UploadProps["onChange"] = (uploadFile, uploadFiles) => {
  if (uploadFiles.length > 1) {
    uploadRef.value!.clearFiles(); // 清空已上传文件
    uploadRef.value!.handleStart(uploadFile.raw!);
  }
  fileList.value = uploadFiles;
};

const handleExceed: UploadProps["onExceed"] = (files) => {
  uploadRef.value!.clearFiles();
  const file = files[0] as UploadRawFile;
  uploadRef.value!.handleStart(file);
};

const getOcrData = () => {
  if (fileList.value.length === 0) {
    ElMessage.warning("请先选择一个图片或PDF文件");
    return null;
  }

  const formData = new FormData();
  const rawFile = fileList.value[0]?.raw;
  if (rawFile) {
    formData.append("file", rawFile as Blob);
    formData.append("extract_type", extractType.value);
  } else {
    ElMessage.warning("文件上传失败，请重新选择");
    return null;
  }

  return { formData };
};

defineExpose({
  getOcrData,
});
</script>

<style scoped>
.single-file-ocr {
  width: 100%;
  max-width: 600px;
}
.extract-type-select {
  display: block;
}
</style>
