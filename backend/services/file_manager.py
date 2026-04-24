"""
文件管理服务
"""
import uuid
import shutil
from pathlib import Path
from datetime import datetime
from config import settings

class FileManager:
    """文件管理器"""

    @staticmethod
    def generate_id():
        """生成唯一ID"""
        return str(uuid.uuid4())

    @staticmethod
    def get_date_path():
        """获取按日期组织的路径"""
        now = datetime.now()
        return f"{now.year}/{now.month:02d}/{now.day:02d}"

    @staticmethod
    def save_upload(file, original_filename: str) -> tuple[str, str, int]:
        """
        保存上传的文件

        Returns:
            (file_id, stored_path, file_size)
        """
        file_id = FileManager.generate_id()
        date_path = FileManager.get_date_path()

        # 获取文件扩展名
        ext = Path(original_filename).suffix.lower()

        # 新的文件名
        new_filename = f"{file_id}{ext}"

        # 构建存储路径
        storage_root = settings.UPLOAD_DIR
        full_date_dir = storage_root / date_path
        full_date_dir.mkdir(parents=True, exist_ok=True)

        file_path = full_date_dir / new_filename

        # 保存文件（处理SpooledTemporaryFile）
        try:
            # 尝试直接保存
            file.save(str(file_path))
        except AttributeError:
            # SpooledTemporaryFile需要先读取内容
            content = file.read()
            with open(str(file_path), 'wb') as f:
                f.write(content)

        # 获取文件大小
        file_size = file_path.stat().st_size

        # 返回相对路径
        relative_path = f"{date_path}/{new_filename}"

        return file_id, relative_path, file_size

    @staticmethod
    def get_full_path(relative_path: str) -> Path:
        """获取完整路径"""
        return settings.UPLOAD_DIR / relative_path

    @staticmethod
    def delete_file(relative_path: str) -> bool:
        """删除文件"""
        try:
            full_path = FileManager.get_full_path(relative_path)
            if full_path.exists():
                full_path.unlink()
            return True
        except Exception as e:
            print(f"删除文件失败: {e}")
            return False

    @staticmethod
    def get_mime_type(filename: str) -> str:
        """获取MIME类型"""
        ext = Path(filename).suffix.lower()
        mime_types = {
            '.pdf': 'application/pdf',
            '.png': 'image/png',
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.tiff': 'image/tiff',
            '.tif': 'image/tiff'
        }
        return mime_types.get(ext, 'application/octet-stream')

file_manager = FileManager()