"""
PDF文档解析
"""
import pdfplumber
from pathlib import Path
from typing import Dict, List, Optional, Any
import fitz  # PyMuPDF

class PDFExtractor:
    """PDF文档提取器"""

    @staticmethod
    def extract_text(file_path: str) -> str:
        """
        从PDF提取文本

        Args:
            file_path: PDF文件路径

        Returns:
            提取的文本内容
        """
        text_parts = []

        try:
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text_parts.append(page_text)
        except Exception as e:
            print(f"pdfplumber提取失败: {e}")

        # 如果pdfplumber没提取到，尝试PyMuPDF
        if not text_parts:
            try:
                doc = fitz.open(file_path)
                for page in doc:
                    text_parts.append(page.get_text())
                doc.close()
            except Exception as e:
                print(f"PyMuPDF提取也失败: {e}")

        return "\n\n".join(text_parts)

    @staticmethod
    def extract_tables(file_path: str) -> List[List[List[str]]]:
        """
        从PDF提取表格

        Returns:
            表格列表，每个表格是二维数组
        """
        tables = []

        try:
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    page_tables = page.extract_tables()
                    if page_tables:
                        tables.extend(page_tables)
        except Exception as e:
            print(f"表格提取失败: {e}")

        return tables

    @staticmethod
    def get_page_count(file_path: str) -> int:
        """获取PDF页数"""
        try:
            doc = fitz.open(file_path)
            count = len(doc)
            doc.close()
            return count
        except:
            return 0

    @staticmethod
    def render_page_to_image(file_path: str, page_num: int = 0, dpi: int = 150) -> Optional[bytes]:
        """
        将PDF页面渲染为图片（用于OCR）

        Args:
            file_path: PDF文件路径
            page_num: 页码（从0开始）
            dpi: 分辨率

        Returns:
            PNG格式的图片字节数据
        """
        try:
            doc = fitz.open(file_path)
            if page_num >= len(doc):
                return None

            page = doc[page_num]
            # 计算缩放因子
            zoom = dpi / 72
            mat = fitz.Matrix(zoom, zoom)
            pix = page.get_pixmap(matrix=mat)

            img_data = pix.tobytes("png")
            doc.close()

            return img_data
        except Exception as e:
            print(f"PDF渲染失败: {e}")
            return None

    @staticmethod
    def extract_info(file_path: str) -> Dict[str, Any]:
        """
        提取PDF基本信息

        Returns:
            包含文本、表格、页数等信息的字典
        """
        info = {
            "text": "",
            "tables": [],
            "page_count": 0
        }

        try:
            info["page_count"] = PDFExtractor.get_page_count(file_path)
            info["text"] = PDFExtractor.extract_text(file_path)
            info["tables"] = PDFExtractor.extract_tables(file_path)
        except Exception as e:
            print(f"PDF信息提取失败: {e}")

        return info

pdf_extractor = PDFExtractor()