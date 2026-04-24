"""
上传相关API
"""
import os
from fastapi import APIRouter, UploadFile, File, HTTPException
from models.schemas import UploadResponse, BatchUploadResponse
from models.database import get_db_connection
from services.file_manager import file_manager
import asyncio

router = APIRouter(prefix="/api/v1", tags=["上传"])

@router.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    """上传单个文件"""
    # 验证文件类型
    allowed_types = {'.pdf', '.png', '.jpg', '.jpeg', '.tiff', '.tif'}
    ext = os.path.splitext(file.filename)[1].lower()

    if ext not in allowed_types:
        raise HTTPException(status_code=400, detail=f"不支持的文件类型: {ext}")

    # 保存文件
    file_id, stored_path, file_size = file_manager.save_upload(file.file, file.filename)

    # 创建文档记录
    doc_id = file_id
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO documents (id, original_filename, stored_path, file_size, mime_type, status)
        VALUES (?, ?, ?, ?, ?, 'pending')
    """, (doc_id, file.filename, stored_path, file_size, file.content_type))

    # 创建任务记录
    task_id = file_id  # 使用相同的ID
    cursor.execute("""
        INSERT INTO extraction_tasks (id, document_id, status)
        VALUES (?, ?, 'pending')
    """, (task_id, doc_id))

    conn.commit()
    conn.close()

    return {
        "success": True,
        "data": {
            "document_id": doc_id,
            "task_id": task_id,
            "filename": file.filename,
            "status": "pending"
        },
        "message": "文件上传成功"
    }

@router.post("/upload/batch")
async def upload_batch(files: list[UploadFile] = File(...)):
    """批量上传文件"""
    if len(files) > 20:
        raise HTTPException(status_code=400, detail="批量上传最多20个文件")

    tasks = []
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        for file in files:
            # 验证文件类型
            allowed_types = {'.pdf', '.png', '.jpg', '.jpeg', '.tiff', '.tif'}
            ext = os.path.splitext(file.filename)[1].lower()

            if ext not in allowed_types:
                continue  # 跳过不支持的文件

            # 保存文件
            file_id, stored_path, file_size = file_manager.save_upload(file.file, file.filename)

            # 创建文档记录
            cursor.execute("""
                INSERT INTO documents (id, original_filename, stored_path, file_size, mime_type, status)
                VALUES (?, ?, ?, ?, ?, 'pending')
            """, (file_id, file.filename, stored_path, file_size, file.content_type))

            # 创建任务记录
            cursor.execute("""
                INSERT INTO extraction_tasks (id, document_id, status)
                VALUES (?, ?, 'pending')
            """, (file_id, file_id))

            tasks.append({
                "document_id": file_id,
                "task_id": file_id,
                "filename": file.filename,
                "status": "pending"
            })

        conn.commit()

    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

    batch_id = file_manager.generate_id()

    return {
        "success": True,
        "data": {
            "batch_id": batch_id,
            "total_files": len(tasks),
            "tasks": tasks
        }
    }