"""
加密服务 - API Key安全存储
"""
from cryptography.fernet import Fernet
import base64
import os
import hashlib
from config import settings, save_config

class EncryptService:
    _instance = None
    _fernet = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init_key()
        return cls._instance

    def _init_key(self):
        """初始化加密密钥"""
        config = settings.config
        key = config.get('security', 'encryption_key', fallback='')

        if not key or key == 'CHANGE_ME_ON_FIRST_RUN':
            # 生成新密钥
            key = base64.b64encode(os.urandom(32)).decode()
            if 'security' not in config:
                config['security'] = {}
            config['security']['encryption_key'] = key
            save_config(config)

        # 确保密钥是32字节的Fernet密钥
        key_bytes = hashlib.sha256(key.encode()).digest()
        fernet_key = base64.b64encode(key_bytes).decode().rstrip('=')
        import base64 as b64
        fernet_key = b64.urlsafe_b64encode(key_bytes).decode()
        self._fernet = Fernet(fernet_key)

    def encrypt(self, plaintext: str) -> str:
        """加密字符串"""
        if not plaintext:
            return ""
        return self._fernet.encrypt(plaintext.encode()).decode()

    def decrypt(self, ciphertext: str) -> str:
        """解密字符串"""
        if not ciphertext:
            return ""
        try:
            return self._fernet.decrypt(ciphertext.encode()).decode()
        except Exception:
            return ""

encrypt_service = EncryptService()