"""
OCR引擎 - 图片文字识别
"""
import io
from PIL import Image
from typing import Optional
import cv2
import numpy as np

# 尝试导入EasyOCR，如果不可用则使用Pillow
try:
    import easyocr
    EASYOCR_AVAILABLE = True
except ImportError:
    EASYOCR_AVAILABLE = False
    print("EasyOCR未安装，将使用备选方案")

class OCREngine:
    """OCR文字识别引擎"""

    _reader = None

    @classmethod
    def get_reader(cls):
        """获取EasyOCR读取器（懒加载）"""
        if cls._reader is None and EASYOCR_AVAILABLE:
            try:
                cls._reader = easyocr.Reader(['ch_sim', 'en'], gpu=False, verbose=False)
            except Exception as e:
                print(f"EasyOCR初始化失败: {e}")
                cls._reader = False  # 标记为不可用
        return cls._reader if cls._reader else None

    @classmethod
    def process_image(cls, image_data: bytes) -> str:
        """
        从图片提取文字

        Args:
            image_data: 图片字节数据

        Returns:
            提取的文字
        """
        # 尝试EasyOCR
        reader = cls.get_reader()
        if reader:
            try:
                # 转换bytes到numpy数组
                nparr = np.frombuffer(image_data, np.uint8)
                img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

                results = reader.readtext(img)
                text_parts = []

                for (bbox, text, confidence) in results:
                    if confidence > 0.3 and text.strip():
                        text_parts.append(text)

                return "\n".join(text_parts)
            except Exception as e:
                print(f"EasyOCR处理失败: {e}")

        # 备选方案：Pillow + 简单处理
        return cls._fallback_ocr(image_data)

    @classmethod
    def _fallback_ocr(cls, image_data: bytes) -> str:
        """
        备选OCR方案（当EasyOCR不可用时）

        这个简化版本返回提示信息，实际使用时建议安装EasyOCR
        """
        try:
            img = Image.open(io.BytesIO(image_data))

            # 转换为灰度
            if img.mode != 'L':
                img = img.convert('L')

            # 这里可以添加简单的图像处理
            # 但真正的OCR需要模型支持

            return "[OCR需要安装EasyOCR才能提取图片文字]\n请运行: pip install easyocr"

        except Exception as e:
            return f"[图片处理失败: {e}]"

    @classmethod
    def process_image_file(cls, file_path: str) -> str:
        """
        从图片文件提取文字

        Args:
            file_path: 图片文件路径

        Returns:
            提取的文字
        """
        try:
            with open(file_path, 'rb') as f:
                image_data = f.read()
            return cls.process_image(image_data)
        except Exception as e:
            return f"[文件读取失败: {e}]"

ocr_engine = OCREngine()