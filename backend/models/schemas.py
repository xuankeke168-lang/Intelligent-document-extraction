"""
Pydantic 模型 / API 请求响应模型
"""
from pydantic import BaseModel, Field
from typing import Optional, List, Literal
from datetime import datetime
from enum import Enum

class DocumentType(str, Enum):
    INVOICE = "invoice"
    CONTRACT = "contract"
    RECEIPT = "receipt"
    UNKNOWN = "unknown"

class TaskStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"

# ============ 提取相关 ============

class ExtractionField(BaseModel):
    """单个提取字段"""
    field_name: str
    field_value: Optional[str] = None
    confidence: float = Field(ge=0.0, le=1.0)
    source_location: Optional[str] = None

class ExtractionResult(BaseModel):
    """完整的提取结果"""
    task_id: str
    document_type: DocumentType
    fields: List[ExtractionField]
    raw_text: str = ""
    confidence_score: float = 0.0
    extracted_at: datetime

# ============ 文档/任务 ============

class Document(BaseModel):
    """文档元数据"""
    id: str
    original_filename: str
    stored_path: str
    file_size: int
    mime_type: str
    page_count: Optional[int] = None
    status: TaskStatus
    created_at: datetime

class Task(BaseModel):
    """任务信息"""
    id: str
    document_id: str
    filename: str
    status: TaskStatus
    document_type: Optional[DocumentType] = None
    created_at: datetime
    completed_at: Optional[datetime] = None
    processing_time_ms: Optional[int] = None

# ============ 上传相关 ============

class UploadResponse(BaseModel):
    document_id: str
    task_id: str
    filename: str
    status: TaskStatus
    message: str = "文件上传成功"

class BatchUploadResponse(BaseModel):
    batch_id: str
    total_files: int
    tasks: List[UploadResponse]

# ============ AI配置相关 ============

class AIProvider(str, Enum):
    DEEPSEEK = "deepseek"
    OLLAMA = "ollama"

class AIConfigRequest(BaseModel):
    """AI配置请求"""
    provider: AIProvider
    name: str
    api_url: Optional[str] = None
    api_key: Optional[str] = None
    model_name: str = "deepseek-chat"
    priority: int = 0
    is_enabled: bool = True
    is_default: bool = False

class AIConfigResponse(BaseModel):
    """AI配置响应"""
    id: int
    provider: str
    name: str
    api_url: Optional[str] = None
    model_name: str
    priority: int
    is_enabled: bool
    is_default: bool
    has_api_key: bool
    created_at: datetime

class AIConfigTestRequest(BaseModel):
    """测试连接请求"""
    provider: AIProvider
    api_url: Optional[str] = None
    api_key: Optional[str] = None
    model_name: str = "deepseek-chat"

class AIConfigTestResponse(BaseModel):
    """测试连接响应"""
    connected: bool
    response_time_ms: Optional[int] = None
    model: Optional[str] = None
    message: str

# ============ 导出相关 ============

class ExportRequest(BaseModel):
    """导出请求"""
    task_ids: List[str]
    format: Literal["excel", "json", "csv"] = "excel"
    include_raw_text: bool = False

# ============ 通用响应 ============

class ApiResponse(BaseModel):
    success: bool
    data: Optional[dict] = None
    error: Optional[str] = None
    message: Optional[str] = None