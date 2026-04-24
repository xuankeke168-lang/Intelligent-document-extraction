"""
数据库模型
"""
import sqlite3
from datetime import datetime
from pathlib import Path
from config import settings

DATABASE_PATH = settings.DATABASE_PATH

def get_db_connection():
    """获取数据库连接"""
    conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_database():
    """初始化数据库"""
    conn = get_db_connection()
    cursor = conn.cursor()

    # 文档表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS documents (
            id TEXT PRIMARY KEY,
            original_filename TEXT NOT NULL,
            stored_path TEXT NOT NULL,
            file_size INTEGER,
            mime_type TEXT,
            page_count INTEGER,
            status TEXT DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # 提取任务表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS extraction_tasks (
            id TEXT PRIMARY KEY,
            document_id TEXT NOT NULL,
            document_type TEXT,
            status TEXT DEFAULT 'pending',
            error_message TEXT,
            processing_time_ms INTEGER,
            raw_text TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            completed_at TIMESTAMP,
            FOREIGN KEY (document_id) REFERENCES documents(id)
        )
    """)

    # 提取字段表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS extraction_fields (
            id TEXT PRIMARY KEY,
            task_id TEXT NOT NULL,
            field_name TEXT NOT NULL,
            field_value TEXT,
            confidence REAL,
            source_location TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (task_id) REFERENCES extraction_tasks(id)
        )
    """)

    # AI配置表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS ai_config (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            provider TEXT NOT NULL,
            name TEXT NOT NULL,
            api_url TEXT,
            api_key_enc TEXT,
            model_name TEXT DEFAULT 'deepseek-chat',
            priority INTEGER DEFAULT 0,
            is_enabled INTEGER DEFAULT 1,
            is_default INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # 批量任务表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS batch_jobs (
            id TEXT PRIMARY KEY,
            status TEXT DEFAULT 'pending',
            total_files INTEGER DEFAULT 0,
            processed_files INTEGER DEFAULT 0,
            success_count INTEGER DEFAULT 0,
            failed_count INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            completed_at TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()
    print(f"数据库初始化完成: {DATABASE_PATH}")

if __name__ == "__main__":
    init_database()