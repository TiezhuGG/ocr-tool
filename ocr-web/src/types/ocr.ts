// 识别结果类型
export interface OcrResult {
  filename?: string
  pure_text: string
  struct_info: Record<string, string>
  error?: string
}

// 批量识别结果类型
export interface BatchOcrResult {
  batch_result: OcrResult[]
  summary_text: string
}

// 历史记录类型
export interface HistoryRecord {
  id: string // 唯一标识
  time: string // 识别时间
  type: string // 识别类型：single/ batch/ screenshot
  extract_type: string // 提取类型：general/invoice/resume
  result: OcrResult | BatchOcrResult // 识别结果
}