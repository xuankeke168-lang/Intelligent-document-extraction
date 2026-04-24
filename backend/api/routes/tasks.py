"""
任务管理API
"""
from fastapi import APIRouter, HTTPException, BackgroundTasks
from models.schemas import Task, ExtractionResult, ExtractionField
from models.database import get_db_connection
from services.file_manager import file_manager
from services.ai_service import ai_service
from core.document_processor import document_processor
from datetime import datetime
import threading

router = APIRouter(prefix="/api/v1", tags=["任务"])

def process_document_async(task_id: str, document_id: str, file_path: str, mime_type: str):
    """异步处理文档"""
    # 更新状态为处理中
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE extraction_tasks SET status = 'processing' WHERE id = ?
    """, (task_id,))
    cursor.execute("""
        UPDATE documents SET status = 'processing' WHERE id = ?
    """, (document_id,))
    conn.commit()
    conn.close()

    # 处理文档
    result = document_processor.process(task_id, document_id, file_path, mime_type)

    # 保存结果
    document_processor.save_result(task_id, result)

@router.get("/tasks")
async def get_tasks(status: str = None, page: int = 1, limit: int = 20):
    """获取任务列表"""
    conn = get_db_connection()
    cursor = conn.cursor()

    # 构建查询
    query = """
        SELECT t.id as task_id, t.document_id, t.document_type, t.status,
               t.created_at, t.completed_at, t.processing_time_ms,
               d.original_filename
        FROM extraction_tasks t
        JOIN documents d ON t.document_id = d.id
    """
    count_query = "SELECT COUNT(*) FROM extraction_tasks t JOIN documents d ON t.document_id = d.id"

    params = []

    if status:
        query += " WHERE t.status = ?"
        count_query += " WHERE t.status = ?"
        params.append(status)

    query += " ORDER BY t.created_at DESC LIMIT ? OFFSET ?"
    params.extend([limit, (page - 1) * limit])

    # 获取总数
    cursor.execute(count_query, params[:1] if status else [])
    total = cursor.fetchone()[0]

    # 获取任务
    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()

    tasks = []
    for row in rows:
        tasks.append({
            "task_id": row['task_id'],
            "document_id": row['document_id'],
            "filename": row['original_filename'],
            "status": row['status'],
            "document_type": row['document_type'],
            "created_at": row['created_at'],
            "completed_at": row['completed_at'],
            "processing_time_ms": row['processing_time_ms']
        })

    return {
        "success": True,
        "data": {
            "tasks": tasks,
            "pagination": {
                "total": total,
                "page": page,
                "limit": limit,
                "total_pages": (total + limit - 1) // limit
            }
        }
    }

# 重要：具体路由必须放在通用路由 {task_id} 之前
@router.delete("/tasks/clear-all")
async def clear_all_tasks():
    """清空所有任务"""
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        # 获取所有文件路径并删除
        cursor.execute("""
            SELECT stored_path FROM documents
        """)
        rows = cursor.fetchall()
        for row in rows:
            if row['stored_path']:
                file_manager.delete_file(row['stored_path'])

        # 删除所有字段
        cursor.execute("DELETE FROM extraction_fields")
        # 删除所有任务
        cursor.execute("DELETE FROM extraction_tasks")
        # 删除所有文档
        cursor.execute("DELETE FROM documents")

        conn.commit()

        return {"success": True, "message": "所有任务已清空"}

    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

@router.post("/tasks/export-all")
async def export_all_completed():
    """导出所有已完成任务"""
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        # 获取所有已完成任务的ID
        cursor.execute("""
            SELECT id FROM extraction_tasks WHERE status = 'completed'
        """)
        task_ids = [row['id'] for row in cursor.fetchall()]
        conn.close()

        if not task_ids:
            raise HTTPException(status_code=400, detail="没有已完成的任务可导出")

        # 返回任务IDs，让前端调用导出接口
        return {
            "success": True,
            "data": {
                "task_ids": task_ids,
                "count": len(task_ids)
            }
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/tasks/{task_id}")
async def get_task(task_id: str):
    """获取单个任务详情"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT t.id as task_id, t.document_id, t.document_type, t.status,
               t.created_at, t.completed_at, t.processing_time_ms, t.error_message,
               d.original_filename, d.stored_path, d.mime_type
        FROM extraction_tasks t
        JOIN documents d ON t.document_id = d.id
        WHERE t.id = ?
    """, (task_id,))

    row = cursor.fetchone()
    conn.close()

    if not row:
        raise HTTPException(status_code=404, detail="任务不存在")

    return {
        "success": True,
        "data": {
            "task_id": row['task_id'],
            "document_id": row['document_id'],
            "filename": row['original_filename'],
            "status": row['status'],
            "document_type": row['document_type'],
            "error_message": row['error_message'],
            "created_at": row['created_at'],
            "completed_at": row['completed_at'],
            "processing_time_ms": row['processing_time_ms']
        }
    }

@router.get("/tasks/{task_id}/result")
async def get_task_result(task_id: str):
    """获取任务提取结果"""
    conn = get_db_connection()
    cursor = conn.cursor()

    # 获取任务信息
    cursor.execute("""
        SELECT t.*, d.original_filename
        FROM extraction_tasks t
        JOIN documents d ON t.document_id = d.id
        WHERE t.id = ?
    """, (task_id,))

    task = cursor.fetchone()

    if not task:
        conn.close()
        raise HTTPException(status_code=404, detail="任务不存在")

    # 获取字段
    cursor.execute("""
        SELECT field_name, field_value, confidence, source_location
        FROM extraction_fields
        WHERE task_id = ?
    """, (task_id,))

    fields = []
    total_confidence = 0

    for row in cursor.fetchall():
        fields.append({
            "field_name": row['field_name'],
            "field_value": row['field_value'],
            "confidence": row['confidence'],
            "source_location": row['source_location']
        })
        total_confidence += row['confidence'] or 0

    avg_confidence = total_confidence / len(fields) if fields else 0

    conn.close()

    return {
        "success": True,
        "data": {
            "task_id": task['id'],
            "document_type": task['document_type'] or "unknown",
            "fields": fields,
            "raw_text": task['raw_text'] or "",
            "confidence_score": round(avg_confidence, 2),
            "extracted_at": task['completed_at'],
            "error": task['error_message']
        }
    }

@router.post("/tasks/{task_id}/process")
async def start_processing(task_id: str, background_tasks: BackgroundTasks):
    """开始处理任务"""
    conn = get_db_connection()
    cursor = conn.cursor()

    # 获取任务信息
    cursor.execute("""
        SELECT t.*, d.stored_path, d.mime_type, d.original_filename
        FROM extraction_tasks t
        JOIN documents d ON t.document_id = d.id
        WHERE t.id = ?
    """, (task_id,))

    task = cursor.fetchone()
    conn.close()

    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    if task['status'] not in ['pending', 'failed']:
        raise HTTPException(status_code=400, detail="任务已在处理中或已完成")

    # 获取文件路径
    file_path = file_manager.get_full_path(task['stored_path'])

    if not file_path.exists():
        raise HTTPException(status_code=400, detail="文件不存在")

    # 后台处理
    background_tasks.add_task(
        process_document_async,
        task_id,
        task['document_id'],
        str(file_path),
        task['mime_type']
    )

    return {
        "success": True,
        "message": "任务已开始处理"
    }

@router.delete("/tasks/{task_id}")
async def delete_task(task_id: str):
    """删除任务"""
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        # 获取文件路径
        cursor.execute("""
            SELECT stored_path FROM documents WHERE id = (
                SELECT document_id FROM extraction_tasks WHERE id = ?
            )
        """, (task_id,))

        row = cursor.fetchone()
        if row:
            file_manager.delete_file(row['stored_path'])

        # 删除字段
        cursor.execute("DELETE FROM extraction_fields WHERE task_id = ?", (task_id,))

        # 删除任务
        cursor.execute("DELETE FROM extraction_tasks WHERE id = ?", (task_id,))

        # 删除文档
        cursor.execute("""
            DELETE FROM documents WHERE id = (
                SELECT document_id FROM extraction_tasks WHERE id = ?
            )
        """, (task_id,))

        conn.commit()

    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

    return {"success": True, "message": "任务已删除"}
