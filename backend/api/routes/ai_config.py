"""
AI配置API
"""
from fastapi import APIRouter, HTTPException
from models.schemas import (
    AIConfigRequest, AIConfigResponse, AIConfigTestRequest, AIConfigTestResponse
)
from services.ai_service import ai_service
from typing import List

router = APIRouter(prefix="/api/v1/config", tags=["AI配置"])

@router.get("/ai", response_model=List[AIConfigResponse])
async def get_ai_configs():
    """获取所有AI配置"""
    configs = ai_service.get_all_configs()

    # 转换格式
    result = []
    for cfg in configs:
        result.append(AIConfigResponse(
            id=cfg['id'],
            provider=cfg['provider'],
            name=cfg['name'],
            api_url=cfg.get('api_url'),
            model_name=cfg.get('model_name', 'deepseek-chat'),
            priority=cfg.get('priority', 0),
            is_enabled=bool(cfg.get('is_enabled', True)),
            is_default=bool(cfg.get('is_default', False)),
            has_api_key=cfg.get('has_api_key', False),
            created_at=cfg.get('created_at', '')
        ))

    return result

@router.post("/ai")
async def save_ai_config(request: AIConfigRequest):
    """保存AI配置"""
    if not request.name:
        raise HTTPException(status_code=400, detail="配置名称不能为空")

    if request.provider == "deepseek" and not request.api_key:
        raise HTTPException(status_code=400, detail="DeepSeek API Key不能为空")

    config_id = ai_service.save_config(
        provider=request.provider,
        name=request.name,
        api_url=request.api_url or "",
        api_key=request.api_key or "",
        model_name=request.model_name,
        priority=request.priority,
        is_enabled=request.is_enabled,
        is_default=request.is_default
    )

    return {
        "success": True,
        "data": {"id": config_id},
        "message": "配置保存成功"
    }

@router.delete("/ai/{config_id}")
async def delete_ai_config(config_id: int):
    """删除AI配置"""
    success = ai_service.delete_config(config_id)

    if not success:
        raise HTTPException(status_code=404, detail="配置不存在")

    return {"success": True, "message": "配置已删除"}

@router.post("/ai/test", response_model=AIConfigTestResponse)
async def test_ai_connection(request: AIConfigTestRequest):
    """测试AI连接"""
    if request.provider == "deepseek" and not request.api_key:
        raise HTTPException(status_code=400, detail="API Key不能为空")

    result = ai_service.test_connection(
        provider=request.provider,
        api_url=request.api_url or "",
        api_key=request.api_key or "",
        model_name=request.model_name
    )

    return AIConfigTestResponse(**result)

@router.get("/ai/providers")
async def get_providers():
    """获取支持的AI提供商"""
    return {
        "success": True,
        "data": [
            {
                "id": "deepseek",
                "name": "DeepSeek",
                "description": "国产优秀模型，性价比高",
                "default_model": "deepseek-chat",
                "api_url": "https://api.deepseek.com/v1",
                "icon": "🔵"
            },
            {
                "id": "minimax",
                "name": "MiniMax",
                "description": "国产大模型，MoE架构",
                "default_model": "abab6.5s-chat",
                "api_url": "https://api.minimax.chat/v1",
                "icon": "🟣"
            },
            {
                "id": "zhipu",
                "name": "智谱AI",
                "description": "清华系大模型，中文能力强",
                "default_model": "glm-4-flash",
                "api_url": "https://open.bigmodel.cn/api/paas/v4",
                "icon": "🟢"
            },
            {
                "id": "kimi",
                "name": "Kimi",
                "description": "Moonshot AI，长文本能力强",
                "default_model": "moonshot-v1-8k",
                "api_url": "https://api.moonshot.cn/v1",
                "icon": "🌙"
            },
            {
                "id": "qwen",
                "name": "通义千问",
                "description": "阿里云大模型，商用首选",
                "default_model": "qwen-plus",
                "api_url": "https://dashscope.aliyuncs.com/api/v1",
                "icon": "🟠"
            },
            {
                "id": "ollama",
                "name": "Ollama",
                "description": "本地运行，无需API Key",
                "default_model": "qwen2.5:7b",
                "api_url": "http://localhost:11434",
                "icon": "💻"
            }
        ]
    }