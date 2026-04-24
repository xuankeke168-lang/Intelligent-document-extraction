"""
文档智能抽取系统 - 配置管理
"""
import os
import sys
import configparser
from pathlib import Path
from cryptography.fernet import Fernet
import hashlib

# 项目根目录 (backend/config.py → app)
# config.ini 位于 app 文件夹下
BASE_DIR = Path(__file__).parent.parent
CONFIG_FILE = BASE_DIR / "config.ini"

def load_config():
    """加载配置文件"""
    config = configparser.ConfigParser()
    if CONFIG_FILE.exists():
        config.read(CONFIG_FILE, encoding='utf-8')
    return config

def save_config(config):
    """保存配置文件"""
    with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
        config.write(f)

def get_encryption_key():
    """获取或生成加密密钥"""
    config = load_config()
    key = config.get('security', 'encryption_key', fallback='')

    if not key or key == 'CHANGE_ME_ON_FIRST_RUN':
        # 生成新密钥
        key = Fernet.generate_key().decode()
        if 'security' not in config:
            config['security'] = {}
        config['security']['encryption_key'] = key
        save_config(config)

    # 确保密钥是32字节并转换为urlsafe base64
    key_bytes = hashlib.sha256(key.encode()).digest()
    return Fernet.generate_key()[:32]  # 使用前32字节

class Settings:
    """应用设置单例"""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init()
        return cls._instance

    def _init(self):
        self.config = load_config()

# 服务器配置
        host = self.config.get('server', 'host', fallback='0.0.0.0')
        # Windows 上 0.0.0.0 会导致 accept() WinError 10014
        if sys.platform == 'win32' and host == '0.0.0.0':
            host = '127.0.0.1'
        self.HOST = host
        self.PORT = self.config.getint('server', 'port', fallback=3000)
        self.DEBUG = self.config.getboolean('server', 'debug', fallback=False)

        # 存储配置
        self.UPLOAD_DIR = BASE_DIR / self.config.get('storage', 'upload_dir', fallback='data/uploads')
        self.EXPORT_DIR = BASE_DIR / self.config.get('storage', 'export_dir', fallback='data/exports')
        self.MAX_FILE_SIZE = self.config.getint('storage', 'max_file_size_mb', fallback=50) * 1024 * 1024

        # AI配置
        self.DEFAULT_PROVIDER = self.config.get('ai', 'default_provider', fallback='deepseek')
        self.OLLAMA_URL = self.config.get('ai', 'ollama_url', fallback='http://localhost:11434')
        self.OLLAMA_MODEL = self.config.get('ai', 'ollama_model', fallback='qwen2.5:7b')

        # 确保目录存在
        self.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        self.EXPORT_DIR.mkdir(parents=True, exist_ok=True)

        # 数据目录
        self.DATA_DIR = BASE_DIR / "data"
        self.DATABASE_PATH = self.DATA_DIR / "database.db"

        # 确保data目录存在
        self.DATA_DIR.mkdir(parents=True, exist_ok=True)

    def update_config(self, section, key, value):
        """更新配置"""
        if section not in self.config:
            self.config[section] = {}
        self.config[section][key] = value
        save_config(self.config)
        # 重新加载
        self._init()

settings = Settings()