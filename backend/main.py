"""
文档智能抽取系统 - FastAPI主入口
"""
import sys
import asyncio
from pathlib import Path

# 添加app目录到路径
sys.path.insert(0, str(Path(__file__).parent))

# Windows 兼容：使用 SelectorEventLoop 替代 ProactorEventLoop，避免 accept() WinError 10014
if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from models.database import init_database
from api.routes import upload, tasks, export, ai_config
from config import settings

# 初始化数据库
init_database()

# 创建FastAPI应用
app = FastAPI(
    title="文档智能抽取系统",
    description="从发票、合同等文档中自动提取结构化数据",
    version="1.0.0"
)

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(upload.router)
app.include_router(tasks.router)
app.include_router(export.router)
app.include_router(ai_config.router)

# 获取前端目录
FRONTEND_DIR = Path(__file__).parent.parent / "frontend"

# 挂载静态文件
app.mount("/css", StaticFiles(directory=str(FRONTEND_DIR / "css")), name="css")
app.mount("/js", StaticFiles(directory=str(FRONTEND_DIR / "js")), name="js")

@app.get("/")
async def root():
    """返回前端页面"""
    return FileResponse(str(FRONTEND_DIR / "index.html"))

@app.get("/settings")
async def settings_page():
    """返回设置页面"""
    return FileResponse(str(FRONTEND_DIR / "settings.html"))

@app.get("/api/health")
async def health_check():
    """健康检查"""
    return {
        "status": "ok",
        "version": "1.0.0",
        "server": f"http://{settings.HOST}:{settings.PORT}"
    }

@app.get("/api/info")
async def get_info():
    """获取系统信息"""
    return {
        "success": True,
        "data": {
            "upload_dir": str(settings.UPLOAD_DIR),
            "export_dir": str(settings.EXPORT_DIR),
            "max_file_size_mb": settings.MAX_FILE_SIZE // (1024 * 1024),
            "ollama_url": settings.OLLAMA_URL,
            "ollama_model": settings.OLLAMA_MODEL
        }
    }

if __name__ == "__main__":
    print("""
========================================
   Document Extractor v1.0.0
========================================
   Server: http://localhost:3000

   First time: Visit /settings to configure AI
========================================
    """)

    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
    )