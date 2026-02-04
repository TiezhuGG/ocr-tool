# OCR 工具 - 后端服务

本项目是一个基于 Python、FastAPI 和 PaddleOCR 构建的高性能 OCR (光学字符识别) 后端服务。它为前端应用提供了一系列强大的 API 接口，用于处理图像和 PDF 文件中的文字提取任务。

## ✨ 功能特性

- **高性能 API**: 基于 FastAPI 构建，拥有异步处理能力，性能卓越。
- **强大的 OCR 引擎**: 集成 [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR) 作为核心识别引擎，支持中英文及多语言识别。
- **多种识别模式**:
  - `/ocr/single`: 处理单文件上传。
  - `/ocr/batch`: 处理多文件批量上传。
  - `/ocr/screenshot`: 处理 Base64 编码的截图数据。
- **结构化数据提取**: 针对特定文档类型（如发票、简历）进行关键信息提取。
- **Excel 报表生成**: 能够将批量识别的结果动态生成为 `.xlsx` 格式的 Excel 文件供用户下载。

## 🛠️ 技术栈

- **Python 3.8+**
- **FastAPI**: 高性能的现代 Python Web 框架。
- **Uvicorn**: ASGI 服务器，用于运行 FastAPI 应用。
- **PaddleOCR**: 核心 OCR 识别引擎。
- **python-multipart**: 用于处理表单数据 (文件上传)。
- **openpyxl**: 用于创建和操作 Excel 文件。

## 🚀 项目设置与运行

### 环境准备

- **Python**: 请确保已安装 Python 3.8 或更高版本。
- **PaddlePaddle**: PaddleOCR 依赖于 PaddlePaddle 深度学习框架。请根据你的环境（CPU/GPU）参考 [官方文档](https://www.paddlepaddle.org.cn/install/quick) 进行安装。
  - **CPU 版本 (通用):**
    ```bash
    pip install paddlepaddle -i https://mirror.baidu.com/pypi/simple
    ```
  - **GPU 版本 (需要 CUDA/cuDNN):**
    请访问官网获取对应你 CUDA 版本的安装命令。

### 安装依赖

1.  **创建并激活虚拟环境 (推荐)**:

    ```bash
    # 创建虚拟环境
    python -m venv venv

    # 激活虚拟环境
    # Windows
    .\venv\Scripts\activate
    # macOS / Linux
    source venv/bin/activate
    ```

2.  **安装依赖包**:
    创建一个 `requirements.txt` 文件，并填入以下内容：
    ```txt
    fastapi
    uvicorn[standard]
    python-multipart
    paddleocr
    openpyxl
    ```
    然后执行安装命令：
    ```bash
    pip install -r requirements.txt
    ```

### 运行服务

在项目根目录下，假设你的主应用文件名为 `main.py`，应用实例为 `app`，执行以下命令启动服务：

```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

- `--host 0.0.0.0`: 使服务在局域网内可访问。
- `--port 8000`: 指定服务运行在 8000 端口，与前端代理配置一致。
- `--reload`: 开发模式，当代码文件发生变化时自动重启服务。

服务启动后，你可以访问 `http://127.0.0.1:8000/docs` 查看由 FastAPI 自动生成的 API 文档。

## 📝 API 接口

- `POST /ocr/single`: 单文件识别。
  - **请求**: `FormData` 包含 `file` (文件) 和 `extract_type` (字符串)。
  - **响应**: JSON 包含 `pure_text` 和 `struct_info`。

- `POST /ocr/batch`: 批量文件识别。
  - **请求**: `FormData` 包含 `files` (多个文件) 和 `extract_type` (字符串)。
  - **响应**: JSON 包含 `batch_result` 数组。

- `POST /ocr/screenshot`: 截图识别。
  - **请求**: JSON Body 包含 `image_base64` (图像的 Base64 编码) 和 `extract_type` (字符串)。
  - **响应**: JSON 包含 `pure_text` 和 `struct_info`。

- `POST /ocr/export-excel`: 导出 Excel。
  - **请求**: `FormData` 包含 `batch_result` (JSON 字符串)。
  - **响应**: Excel 文件 (`.xlsx`)。
