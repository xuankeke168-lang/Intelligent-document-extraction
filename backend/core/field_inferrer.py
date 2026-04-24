"""
文档类型推断
"""
import re
from typing import Tuple

class DocumentClassifier:
    """文档类型分类器"""

    # 发票关键词
    INVOICE_KEYWORDS = [
        "发票", "增值税", "价税合计", "税额", "销售方", "购买方",
        "发票代码", "发票号码", "开票日期", "税号", "收款单位",
        "FP", "fp", "invoice"
    ]

    # 合同关键词
    CONTRACT_KEYWORDS = [
        "合同", "协议", "甲方", "乙方", "签订", "生效", "到期",
        "权利义务", "违约金", "contract", "agreement"
    ]

    # 收据关键词
    RECEIPT_KEYWORDS = [
        "收据", "收款", "付款人", "收款人", "事由", "receipt"
    ]

    @classmethod
    def classify(cls, text: str) -> Tuple[str, float]:
        """
        分类文档类型

        Args:
            text: 文档文本内容

        Returns:
            (文档类型, 置信度)
        """
        text_lower = text.lower()
        text_no_space = re.sub(r'\s+', '', text)

        scores = {
            "invoice": 0,
            "contract": 0,
            "receipt": 0
        }

        # 计算每个类型的得分
        for keyword in cls.INVOICE_KEYWORDS:
            if keyword.lower() in text_lower or keyword in text_no_space:
                scores["invoice"] += 1

        for keyword in cls.CONTRACT_KEYWORDS:
            if keyword.lower() in text_lower or keyword in text_no_space:
                scores["contract"] += 1

        for keyword in cls.RECEIPT_KEYWORDS:
            if keyword.lower() in text_lower or keyword in text_no_space:
                scores["receipt"] += 1

        # 找出最高分
        max_type = max(scores, key=scores.get)
        max_score = scores[max_type]

        # 计算置信度
        if max_score == 0:
            confidence = 0.3
            max_type = "unknown"
        else:
            # 归一化置信度
            confidence = min(0.95, 0.5 + max_score * 0.1)

        return max_type, confidence

    @classmethod
    def is_invoice(cls, text: str) -> bool:
        """快速判断是否是发票"""
        type_, conf = cls.classify(text)
        return type_ == "invoice" and conf > 0.5

    @classmethod
    def is_contract(cls, text: str) -> bool:
        """快速判断是否是合同"""
        type_, conf = cls.classify(text)
        return type_ == "contract" and conf > 0.5

field_inferrer = DocumentClassifier()