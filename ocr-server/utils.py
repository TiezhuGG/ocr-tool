# 工具类：图片预处理、PDF转图片
import os
import re
import cv2
import numpy as np
from PIL import Image
from pdf2image import convert_from_path

# # 强制使用CPU原生实现
os.environ["PADDLE_DISABLE_ONEDNN"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"

# # 禁用Paddlex模型源检查，加快启动+避免网络问题
os.environ["PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK"] = "True"
# # 强制Paddlex使用本地模型，不读取远程配置
os.environ["PADDLEX_OFFLINE"] = "True"

# 设置环境变量，禁用模型源检查，强制使用本地缓存
from paddleocr import PaddleOCR

ocr = PaddleOCR(
    use_angle_cls=True,  # 开启方向检测，解决图片旋转问题
    lang="ch",  # 中英混合识别
)


# 图片预处理：压缩尺寸、灰度化，提升识别速度和准确率
def preprocess_image(image):
    # 转为OpenCV格式
    img_cv = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
    # 压缩图片（宽度固定为800，等比例缩放）
    h, w = img_cv.shape[:2]
    if w > 800:
        scale = 800 / w
        img_cv = cv2.resize(img_cv, (800, int(h * scale)), interpolation=cv2.INTER_AREA)
    # 灰度化
    img_gray = cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY)
    # 转回PIL格式
    return Image.fromarray(cv2.cvtColor(img_gray, cv2.COLOR_GRAY2RGB))


# PDF转图片，返回PIL图片列表
def pdf_to_images(pdf_path, dpi=200):
    try:
        images = convert_from_path(pdf_path, dpi=dpi)
        return images
    except Exception as e:
        print(f"Error converting PDF to images: {e}")
        raise Exception(f"PDF转换图片失败: {str(e)}")


# 通用OCR识别： 输入PIL图片，返回识别结果文本+坐标结果
def general_ocr(image):
    try:
        # 图片预处理
        processed_img = preprocess_image(image)
        print("开始OCR识别...", processed_img)
        # PaddleOCR识别: result是[[[x1,y1,x2,y2,x3,y3,x4,y4], [文字, 置信度]], ...]
        result = ocr.ocr(np.array(processed_img))
        print("OCR识别完成")
        # 提取纯文字
        text_list = [line[1][0] for page in result for line in page]
        pure_text = "\n".join(text_list)
        return pure_text, result
    except Exception as e:
        print(f"OCR识别异常: {str(e)}")
        raise Exception(f"OCR识别失败: {str(e)}")


# 票据（发票）关键信息提取（基于正则，贴合中小厂报销场景）
def extract_invoice_info(pure_text):
    invoice_info = {
        "票据号码": "",
        "票据代码": "",
        "开票日期": "",
        "价税合计": "",
    }
    if not pure_text:  # OCR文本为空，直接返回空结构，避免后续报错
        return invoice_info

    # 通用配置：忽略大小写，适配票据不同打印写法
    REG_FLAGS = re.I
    # 辅助：清理文本中的多余空格/换行，提升匹配率
    clean_text = re.sub(r"\s+", "", pure_text)

    # 1. 提取发票号码（适配：发票号码/票号 + 数字，常见10-12位）
    inv_no_pat = re.compile(r"票据号码[:：]?\s*(\d{8,16})|票号[:：](\d{8,16})", REG_FLAGS)
    inv_no_match = inv_no_pat.search(clean_text)
    if inv_no_match:
        # 匹配两个分组，取非空的那个
        invoice_info["票据号码"] = (
            inv_no_match.group(1) if inv_no_match.group(1) else inv_no_match.group(2)
        )

    # 2. 提取发票代码（适配：发票代码 + 数字）
    inv_code_pat = re.compile(r"票据代码[:：]?\s*(\d{8,16})", REG_FLAGS)
    inv_code_match = inv_code_pat.search(clean_text)
    if inv_code_match:
        invoice_info["票据代码"] = inv_code_match.group(1)

    # 3. 提取开票日期（适配：YYYY-MM-DD/YYYY年MM月DD日/YYYY.MM.DD 三种常见格式）
    date_pat = re.compile(
        r"开票日期[:：]?\s*(\d{4}[-/.年]\d{1,2}[-/.月]\d{1,2}日?)", REG_FLAGS
    )
    date_match = date_pat.search(clean_text)
    if date_match:
        invoice_info["开票日期"] = (
            date_match.group(1)
            .replace("年", "-")
            .replace("月", "-")
            .replace("日", "")
            .replace(".", "-")
        )

    # 4. 提取价税合计（适配：价税合计/合计 + 金额，含¥/元，保留小数）
    total_pat = re.compile(
        r"价税合计[:：]?\s*(¥?\d+(\.\d{1,2})?)|合计[:：]?\s*(¥?\d+(\.\d{1,2})?)", REG_FLAGS
    )
    total_match = total_pat.search(clean_text)
    if total_match:
        invoice_info["价税合计"] = (
            total_match.group(1) if total_match.group(1) else total_match.group(3)
        )

    return invoice_info


# 简历关键信息提取（贴合HR筛选场景）
def extract_resume_info(pure_text):
    print("提取简历信息，文本长度:", pure_text)
    resume_info = {
        "姓名": "",
        "性别": "",
        "年龄": "",
        "电话": "",
        "邮箱": "",
        "学历": "",
        "工作经历": "",
        "项目经历": "",
        "教育背景": "",
        "掌握技能": "",
    }

    REG_FLAGS = (
        re.I
    )  # 忽略大小写，适配「工作经历/Work Experience/项目经历/PROJECT EXPERIENCE」
    MAX_CONTENT_LEN = 300  # 每个模块最大截取长度，避免内容过长

    # 1. 匹配手机号（11位，13-9开头）- 加容错
    phone_pat = re.compile(r"1[3-9]\d{9}")
    phone_match = phone_pat.search(pure_text)
    if phone_match:  # 匹配成功才调用group()
        resume_info["电话"] = phone_match.group()

    # 2. 匹配邮箱 - 加容错
    email_pat = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
    email_match = email_pat.search(pure_text)
    if email_match:
        resume_info["邮箱"] = email_match.group()

    # 3. 匹配学历（本科/硕士/博士/大专/高中）- 加容错
    edu_pat = re.compile(r"大专|本科|硕士|博士|高中|中专")
    edu_match = edu_pat.search(pure_text)
    if edu_match:
        resume_info["学历"] = edu_match.group()

    # 4. 匹配姓名（简单匹配：姓名/求职人/应聘人后接2-4个字，可根据需求修改）- 加容错
    name_pat = re.compile(r"(姓名|求职人|应聘人)[:：]\s*([\u4e00-\u9fa5]{2,4})")
    name_match = name_pat.search(pure_text)
    if name_match:  # 分组匹配，判断后取第2个分组
        resume_info["姓名"] = name_match.group(2)

    # 5. 匹配工作经历（简单匹配：工作经历/工作经验后接内容，可扩展）- 加容错
    work_pat = re.compile(r"工作经历|工作经验", REG_FLAGS)
    work_match = work_pat.search(pure_text)
    if work_match:
        work_start = work_match.end()
        work_temp = pure_text[work_start:].strip()
        # 工作经历的终止词：遇到这些模块立即停止
        work_end_pat = re.compile(
            r"项目经历|项目经验|个人技能|掌握技能|自我评价|求职意向|联系方式", REG_FLAGS
        )
        work_end_match = work_end_pat.search(work_temp)
        resume_info["工作经历"] = (
            work_temp[: work_end_match.start()].strip()[:MAX_CONTENT_LEN]
            if work_end_match
            else work_temp[:MAX_CONTENT_LEN]
        )

    # 6. 新增：提取项目经历（核心：排除技能/自我评价等后续模块，避免包含个人技能）
    project_pat = re.compile(r"项目经历|项目经验", REG_FLAGS)
    project_match = project_pat.search(pure_text)
    if project_match:
        project_start = project_match.end()
        project_temp = pure_text[project_start:].strip()
        # 项目经历的终止词：遇到这些模块立即停止
        project_end_pat = re.compile(
            r"个人技能|掌握技能|教育背景|学历背景|自我评价|求职意向", REG_FLAGS
        )
        project_end_match = project_end_pat.search(project_temp)
        resume_info["项目经历"] = (
            project_temp[: project_end_match.start()].strip()[:MAX_CONTENT_LEN]
            if project_end_match
            else project_temp[:MAX_CONTENT_LEN]
        )

    # 7. 新增：提取教育背景（完整内容，区别于简易学历，核心：排除工作/项目等后续模块）
    education_pat = re.compile(r"教育背景|学历背景|求学经历", REG_FLAGS)
    education_match = education_pat.search(pure_text)
    if education_match:
        edu_start = education_match.end()
        edu_temp = pure_text[edu_start:].strip()
        # 教育背景的终止词：遇到这些模块立即停止（教育背景一般在工作/项目经历前）
        edu_end_pat = re.compile(
            r"工作经历|工作经验|项目经历|项目经验|个人技能|掌握技能", REG_FLAGS
        )
        edu_end_match = edu_end_pat.search(edu_temp)
        resume_info["教育背景"] = (
            edu_temp[: edu_end_match.start()].strip()[:MAX_CONTENT_LEN]
            if edu_end_match
            else edu_temp[:MAX_CONTENT_LEN]
        )

    # 8. 新增：提取个人技能（含掌握技能，核心：提取到自我评价/求职意向即停止）
    skill_pat = re.compile(r"个人技能|掌握技能|专业技能|技能特长", REG_FLAGS)
    skill_match = skill_pat.search(pure_text)
    if skill_match:
        skill_start = skill_match.end()
        skill_temp = pure_text[skill_start:].strip()
        # 个人技能的终止词：遇到这些模块立即停止
        skill_end_pat = re.compile(
            r"自我评价|求职意向|联系方式|证书荣誉|获奖经历", REG_FLAGS
        )
        skill_end_match = skill_end_pat.search(skill_temp)
        resume_info["掌握技能"] = (
            skill_temp[: skill_end_match.start()].strip()[:MAX_CONTENT_LEN]
            if skill_end_match
            else skill_temp[:MAX_CONTENT_LEN]
        )

    # 6. 性别和年龄（可选，简单匹配“男”或“女”，年龄匹配18-60岁范围内数字）
    gender_pat = re.search(r"性别[:：]\s*(男|女)", pure_text)
    if gender_pat:
        resume_info["性别"] = gender_pat.group(1)

    age_pat = re.search(r"年龄[:：]\s*(\d+)岁?", pure_text)
    if age_pat:
        resume_info["年龄"] = age_pat.group(1)

    return resume_info


# 临时文件清理（避免缓存过多）
def clean_temp_files(file_path):
    if os.path.exists(file_path):
        os.remove(file_path)
