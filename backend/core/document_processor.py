"""
文档处理引擎 - 核心处理流程
"""
import time
from pathlib import Path
from typing import Dict, Any, Optional
from models.database import get_db_connection
from core.pdf_extractor import pdf_extractor
from core.ocr_engine import ocr_engine
from core.field_inferrer import field_inferrer
from services.file_manager import file_manager
from services.ai_service import ai_service

class DocumentProcessor:
    """文档处理引擎"""

    def __init__(self):
        self.supported_image_types = {'.png', '.jpg', '.jpeg', '.tiff', '.tif'}

    def process(self, task_id: str, document_id: str, file_path: str, mime_type: str) -> Dict[str, Any]:
        """
        处理文档的主流程

        Args:
            task_id: 任务ID
            document_id: 文档ID
            file_path: 文件路径
            mime_type: MIME类型

        Returns:
            处理结果字典
        """
        start_time = time.time()
        result = {
            "success": False,
            "document_type": "unknown",
            "fields": [],
            "raw_text": "",
            "error": None
        }

        try:
            # 1. 提取文本内容
            if mime_type == "application/pdf":
                text = self._process_pdf(file_path)
            else:
                text = self._process_image(file_path)

            result["raw_text"] = text

            if not text or len(text.strip()) < 10:
                result["error"] = "未能提取到足够的文本内容"
                return result

            # 2. 推断文档类型
            doc_type, type_confidence = field_inferrer.classify(text)
            result["document_type"] = doc_type

            # 3. 调用AI提取字段
            ai_result = ai_service.call_llm(text, doc_type)

            if "error" in ai_result:
                result["error"] = ai_result["error"]
                return result

            # 4. 处理AI返回结果
            fields = ai_result.get("fields", [])
            result["fields"] = fields

            # 5. 计算整体置信度
            if fields:
                confidences = [f.get("confidence", 0) for f in fields]
                avg_confidence = sum(confidences) / len(confidences)
                result["confidence"] = round(avg_confidence, 2)
            else:
                result["confidence"] = 0.0

            result["success"] = True

            # 更新处理时间
            result["processing_time_ms"] = int((time.time() - start_time) * 1000)

        except Exception as e:
            result["error"] = str(e)
            result["processing_time_ms"] = int((time.time() - start_time) * 1000)

        return result

    def _process_pdf(self, file_path: str) -> str:
        """处理PDF文件"""
        # 提取文本
        text = pdf_extractor.extract_text(file_path)

        # 如果文本太少，尝试渲染页面进行OCR
        if len(text.strip()) < 50:
            page_count = pdf_extractor.get_page_count(file_path)
            ocr_texts = []

            for page_num in range(min(page_count, 5)):  # 最多处理5页
                img_data = pdf_extractor.render_page_to_image(file_path, page_num)
                if img_data:
                    ocr_text = ocr_engine.process_image(img_data)
                    if ocr_text and not ocr_text.startswith("[OCR需要"):
                        ocr_texts.append(ocr_text)

            if ocr_texts:
                text = text + "\n\n--- OCR补充 ---\n" + "\n".join(ocr_texts)

        return text

    def _process_image(self, file_path: str) -> str:
        """处理图片文件"""
        return ocr_engine.process_image_file(file_path)

    def save_result(self, task_id: str, result: Dict[str, Any]):
        """保存处理结果到数据库"""
        conn = get_db_connection()
        cursor = conn.cursor()

        try:
            # 更新任务状态
            status = "completed" if result["success"] else "failed"
            completed_at = "CURRENT_TIMESTAMP" if result["success"] else "NULL"
            error_msg = result.get("error") or ""

            cursor.execute(f"""
                UPDATE extraction_tasks SET
                    status = ?,
                    document_type = ?,
                    error_message = ?,
                    processing_time_ms = ?,
                    raw_text = ?,
                    completed_at = {completed_at}
                WHERE id = ?
            """, (
                status,
                result["document_type"],
                error_msg,
                result.get("processing_time_ms", 0),
                result.get("raw_text", "")[:10000],  # 限制原始文本长度
                task_id
            ))

            # 插入提取的字段
            if result["success"] and result.get("fields"):
                for field in result["fields"]:
                    cursor.execute("""
                        INSERT INTO extraction_fields (id, task_id, field_name, field_value, confidence)
                        VALUES (?, ?, ?, ?, ?)
                    """, (
                        file_manager.generate_id(),
                        task_id,
                        field.get("field_name", ""),
                        field.get("field_value"),
                        field.get("confidence", 0)
                    ))

            conn.commit()

        except Exception as e:
            conn.rollback()
            print(f"保存结果失败: {e}")
        finally:
            conn.close()

document_processor = DocumentProcessor()