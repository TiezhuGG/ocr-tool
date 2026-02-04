from fastapi import FastAPI, UploadFile, File, Form, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from PIL import Image
import uvicorn
import tempfile
import pandas as pd

from utils import (
    pdf_to_images,
    general_ocr,
    extract_invoice_info,
    extract_resume_info,
    clean_temp_files,
)

# 初始化FastAPI应用
app = FastAPI(title="智能OCR工具", version="1.0")

# 解决跨域问题
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 开发阶段允许所有域名，生产环境可指定前端域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# 定义截图识别的请求体模型
class ScreenshotRequest(BaseModel):
    base64_str: str  # 前端传的截图Base64字符串


@app.post("/api/ocr/single", summary="单张(图片/PDF)OCR识别")
async def single_ocr(
    file: UploadFile = File(..., description="上传的图片或PDF文件"),
    extract_type: str = Form(
        "general", description="提取类型：general-通用，invoice-发票，resume-简历"
    ),
):
    print("收到文件:", file.filename, file)
    try:
        # 保存临时文件（FastAPI接受的文件是流式，需临时保存）
        with tempfile.NamedTemporaryFile(
            delete=False, suffix=f".{file.filename.split('.')[-1]}"
        ) as temp_file:
            temp_file.write(await file.read())
            temp_file_path = temp_file.name
            print("tempfile", temp_file_path)

        print("tempfile", file.filename.lower())
        # 区分图片/PDF处理
        if file.filename.lower().endswith(("png", "jpg", "jpeg")):
            with Image.open(temp_file_path) as img:
                pure_text, _ = general_ocr(img)
        elif file.filename.lower().endswith("pdf"):
            images = pdf_to_images(temp_file_path)
            pure_text_list = []
            for img in images:
                text, _ = general_ocr(img)
                pure_text_list.append(text)
            pure_text = "\n\n--- 第N页分割线 ---\n\n".join(pure_text_list)
        else:
            raise HTTPException(
                status_code=400, detail="不支持的文件格式，仅支持图片和PDF"
            )

        # 结构化提取（根据extract_type）
        struct_info = {}
        if extract_type == "invoice":
            struct_info = extract_invoice_info(pure_text)
        elif extract_type == "resume":
            struct_info = extract_resume_info(pure_text)

        # 清理临时文件
        clean_temp_files(temp_file_path)

        return {
            "code": 200,
            "message": "OCR识别成功",
            "data": {
                "filename": file.filename,
                "pure_text": pure_text,
                "struct_info": struct_info,  # 结构化信息（票据/简历才有，通用为空）
            },
        }
    except Exception as e:
        # 清理临时文件（如果存在）
        try:
            clean_temp_files(temp_file_path)
        except:
            pass
        raise HTTPException(status_code=500, detail=f"OCR识别失败: {str(e)}")


# 接口2：批量文件OCR识别（支持多张图片/多个PDF）
@app.post("/api/ocr/batch", summary="批量文件识别")
async def batch_ocr(
    files: list[UploadFile] = File(..., description="批量上传文件"),
    extract_type: str = Form(
        "general", description="提取类型：general(通用)/invoice(票据)/resume(简历)"
    ),
):
    try:
        batch_result = []
        for file in files:
            # 调用单文件识别逻辑（复用代码）
            single_result = await single_ocr(file=file, extract_type=extract_type)
            print("single_result", single_result)
            if single_result["code"] == 200:
                batch_result.append(single_result["data"])
            else:
                batch_result.append(
                    {
                        "filename": file.filename,
                        "pure_text": "",
                        "struct_info": {},
                        "error": single_result["msg"],
                    }
                )
        # 生成批量汇总纯文字
        summary_text = "\n\n===== 【{}】识别结果汇总 =====\n\n".format(
            extract_type
        ) + "\n\n".join(
            [
                f"--- {item['filename']} ---\n{item['pure_text']}"
                for item in batch_result
                if "error" not in item
            ]
        )
        return {
            "code": 200,
            "msg": "批量识别完成（部分失败见详情）",
            "data": {"batch_result": batch_result, "summary_text": summary_text},
        }
    except Exception as e:
        return {"code": 500, "msg": str(e), "data": None}


# 接口3：截图识别（接收Base64字符串，转图片后识别）
@app.post("/api/ocr/screenshot", summary="截图识别")
async def screenshot_ocr(
    req: ScreenshotRequest,
    extract_type: str = Query(
        "general", description="提取类型：general(通用)/invoice(票据)/resume(简历)"
    ),
):
    try:
        import base64
        from io import BytesIO

        # 解析Base64字符串（去除前缀data:image/png;base64,）
        base64_data = req.base64_str.split(",")[-1]
        img_bytes = base64.b64decode(base64_data)
        # 转PIL图片
        with Image.open(BytesIO(img_bytes)) as img:
            pure_text, _ = general_ocr(img)
        # 结构化提取
        struct_info = {}
        if extract_type == "invoice":
            struct_info = extract_invoice_info(pure_text)
        elif extract_type == "resume":
            struct_info = extract_resume_info(pure_text)
        return {
            "code": 200,
            "msg": "截图识别成功",
            "data": {"pure_text": pure_text, "struct_info": struct_info},
        }
    except Exception as e:
        return {"code": 500, "msg": f"截图识别失败：{str(e)}", "data": None}


# 接口4：批量结果导出Excel（接收批量识别结果，返回Excel文件流）
@app.post("/api/ocr/export-excel", summary="批量结果导出Excel")
async def export_excel(
    batch_result: str = Form(..., description="批量识别结果的JSON字符串")
):
    try:
        import json
        from fastapi.responses import StreamingResponse
        from io import BytesIO

        # 防护1：校验入参是否为空
        if not batch_result or batch_result.strip() == "":
            raise HTTPException(
                status_code=400, detail="导出失败：无批量识别结果可导出"
            )

        # 防护2：解析JSON时捕获异常，避免空输入/非法格式报错
        try:
            batch_data = json.loads(batch_result)
        except json.JSONDecodeError as e:
            raise HTTPException(
                status_code=400, detail=f"导出失败：JSON格式错误 - {str(e)}"
            )

        # 防护3：校验解析后的数据是否为有效数组
        if not isinstance(batch_data, list) or len(batch_data) == 0:
            raise HTTPException(
                status_code=400, detail="导出失败：无有效的批量识别结果"
            )

        # 构造Excel数据（原有逻辑不变）
        excel_data = []
        for item in batch_data:
            if "error" in item:
                excel_data.append(
                    {
                        "文件名": item.get("filename", "未知文件"),
                        "识别结果": "识别失败：" + item["error"],
                        "结构化信息": "",
                    }
                )
            else:
                # 结构化信息转字符串，处理空值
                struct_str = json.dumps(
                    item.get("struct_info", {}), ensure_ascii=False, indent=2
                )
                excel_data.append(
                    {
                        "文件名": item.get("filename", "未知文件"),
                        "识别结果": item.get("pure_text", "无识别结果"),
                        "结构化信息": struct_str,
                    }
                )
        # 生成Excel（原有逻辑不变）
        df = pd.DataFrame(excel_data)
        output = BytesIO()
        with pd.ExcelWriter(output, engine="openpyxl") as writer:
            df.to_excel(writer, sheet_name="OCR识别结果", index=False)
        output.seek(0)
        # 返回Excel文件流，并对中文文件名进行URL编码以兼容非ASCII字符
        from urllib.parse import quote
        filename = "OCR批量识别结果.xlsx"
        return StreamingResponse(
            output,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={
                "Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename)}"
            },
        )
    # 统一捕获所有异常，返回友好提示
    except HTTPException as e:
        return {"code": e.status_code, "msg": e.detail, "data": None}
    except Exception as e:
        return {"code": 500, "msg": f"导出Excel失败：{str(e)}", "data": None}


if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8001, reload=True, workers=1)
