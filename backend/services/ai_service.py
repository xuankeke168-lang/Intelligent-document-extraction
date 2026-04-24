"""
AI服务 - DeepSeek / Ollama
"""
import json
import time
import requests
from typing import Optional, Dict, Any, List
from models.database import get_db_connection
from services.encrypt_service import encrypt_service

class AIService:
    """AI服务 - 支持DeepSeek API和Ollama"""

    @staticmethod
    def get_default_config() -> Optional[Dict]:
        """获取默认的AI配置"""
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT * FROM ai_config
            WHERE is_enabled = 1
            ORDER BY priority DESC, is_default DESC
            LIMIT 1
        """)

        row = cursor.fetchone()
        conn.close()

        if not row:
            return None

        config = dict(row)
        # 解密API Key
        if config.get('api_key_enc'):
            config['api_key'] = encrypt_service.decrypt(config['api_key_enc'])
        else:
            config['api_key'] = None

        return config

    @staticmethod
    def get_all_configs() -> List[Dict]:
        """获取所有AI配置"""
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM ai_config ORDER BY priority DESC, created_at DESC")
        rows = cursor.fetchall()
        conn.close()

        configs = []
        for row in rows:
            config = dict(row)
            config['has_api_key'] = bool(config.get('api_key_enc'))
            # 不返回加密的API Key
            config.pop('api_key_enc', None)
            configs.append(config)

        return configs

    @staticmethod
    def save_config(provider: str, name: str, api_url: str, api_key: str,
                    model_name: str, priority: int, is_enabled: bool, is_default: bool,
                    config_id: Optional[int] = None) -> int:
        """保存AI配置"""
        conn = get_db_connection()
        cursor = conn.cursor()

        # 加密API Key
        api_key_enc = encrypt_service.encrypt(api_key) if api_key else ""

        if config_id:
            # 更新
            cursor.execute("""
                UPDATE ai_config SET
                    provider = ?, name = ?, api_url = ?, api_key_enc = ?,
                    model_name = ?, priority = ?, is_enabled = ?, is_default = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (provider, name, api_url, api_key_enc, model_name, priority,
                  1 if is_enabled else 0, 1 if is_default else 0, config_id))
            result_id = config_id
        else:
            # 插入
            cursor.execute("""
                INSERT INTO ai_config (provider, name, api_url, api_key_enc, model_name,
                                       priority, is_enabled, is_default)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (provider, name, api_url, api_key_enc, model_name, priority,
                  1 if is_enabled else 0, 1 if is_default else 0))
            result_id = cursor.lastrowid

        # 如果设为默认，取消其他默认
        if is_default:
            cursor.execute("""
                UPDATE ai_config SET is_default = 0 WHERE id != ?
            """, (result_id,))

        conn.commit()
        conn.close()

        return result_id

    @staticmethod
    def delete_config(config_id: int) -> bool:
        """删除AI配置"""
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("DELETE FROM ai_config WHERE id = ?", (config_id,))
        affected = cursor.rowcount
        conn.commit()
        conn.close()

        return affected > 0

    @staticmethod
    def test_connection(provider: str, api_url: str, api_key: str, model_name: str) -> Dict[str, Any]:
        """测试AI连接"""
        start_time = time.time()

        try:
            if provider == 'deepseek':
                return AIService._test_deepseek(api_url, api_key, model_name, start_time)
            elif provider == 'ollama':
                return AIService._test_ollama(api_url, model_name, start_time)
            elif provider == 'minimax':
                return AIService._test_minimax(api_url, api_key, model_name, start_time)
            elif provider == 'zhipu':
                return AIService._test_zhipu(api_url, api_key, model_name, start_time)
            elif provider == 'kimi':
                return AIService._test_kimi(api_url, api_key, model_name, start_time)
            elif provider == 'qwen':
                return AIService._test_qwen(api_url, api_key, model_name, start_time)
            else:
                return {"connected": False, "message": f"未知提供商: {provider}"}
        except Exception as e:
            return {"connected": False, "message": str(e)}

    @staticmethod
    def _test_deepseek(api_url: str, api_key: str, model_name: str, start_time: float) -> Dict:
        """测试DeepSeek连接"""
        if not api_key:
            return {"connected": False, "message": "API Key不能为空"}

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": model_name or "deepseek-chat",
            "messages": [{"role": "user", "content": "Hi"}],
            "max_tokens": 10
        }

        response = requests.post(
            f"{api_url}/chat/completions",
            headers=headers,
            json=payload,
            timeout=30
        )

        elapsed = int((time.time() - start_time) * 1000)

        if response.status_code == 200:
            data = response.json()
            model = data.get("model", model_name)
            return {
                "connected": True,
                "response_time_ms": elapsed,
                "model": model,
                "message": "连接成功"
            }
        else:
            error = response.json().get("error", {})
            message = error.get("message", f"错误码: {response.status_code}")
            return {"connected": False, "message": message}

    @staticmethod
    def _test_ollama(api_url: str, model_name: str, start_time: float) -> Dict:
        """测试Ollama连接"""
        try:
            response = requests.get(
                f"{api_url}/api/tags",
                timeout=10
            )

            elapsed = int((time.time() - start_time) * 1000)

            if response.status_code == 200:
                models = response.json().get("models", [])
                model_names = [m.get("name") for m in models]

                if model_name in model_names:
                    return {
                        "connected": True,
                        "response_time_ms": elapsed,
                        "model": model_name,
                        "message": f"连接成功，可用的模型: {', '.join(model_names)}"
                    }
                else:
                    return {
                        "connected": True,
                        "response_time_ms": elapsed,
                        "model": model_name,
                        "message": f"连接成功，但指定模型 {model_name} 未找到。可用模型: {', '.join(model_names)}"
                    }
            else:
                return {"connected": False, "message": f"错误码: {response.status_code}"}
        except Exception as e:
            return {"connected": False, "message": f"连接失败: {str(e)}"}

    @staticmethod
    def _test_minimax(api_url: str, api_key: str, model_name: str, start_time: float) -> Dict:
        """测试MiniMax连接"""
        if not api_key:
            return {"connected": False, "message": "API Key不能为空"}

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": model_name or "abab6.5s-chat",
            "messages": [{"role": "user", "content": "Hi"}],
            "max_tokens": 10
        }

        response = requests.post(
            f"{api_url}/v1/text/chatcompletion_v2",
            headers=headers,
            json=payload,
            timeout=30
        )

        elapsed = int((time.time() - start_time) * 1000)

        if response.status_code == 200:
            data = response.json()
            model = data.get("model", model_name)
            return {
                "connected": True,
                "response_time_ms": elapsed,
                "model": model,
                "message": "连接成功"
            }
        else:
            error = response.json().get("error", {})
            message = error.get("message", f"错误码: {response.status_code}")
            return {"connected": False, "message": message}

    @staticmethod
    def _test_zhipu(api_url: str, api_key: str, model_name: str, start_time: float) -> Dict:
        """测试智谱AI连接"""
        if not api_key:
            return {"connected": False, "message": "API Key不能为空"}

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": model_name or "glm-4-flash",
            "messages": [{"role": "user", "content": "Hi"}],
            "max_tokens": 10
        }

        response = requests.post(
            f"{api_url}/chat/completions",
            headers=headers,
            json=payload,
            timeout=30
        )

        elapsed = int((time.time() - start_time) * 1000)

        if response.status_code == 200:
            data = response.json()
            model = data.get("model", model_name)
            return {
                "connected": True,
                "response_time_ms": elapsed,
                "model": model,
                "message": "连接成功"
            }
        else:
            error = response.json().get("error", {})
            message = error.get("message", f"错误码: {response.status_code}")
            return {"connected": False, "message": message}

    @staticmethod
    def _test_kimi(api_url: str, api_key: str, model_name: str, start_time: float) -> Dict:
        """测试Kimi(Moonshot)连接"""
        if not api_key:
            return {"connected": False, "message": "API Key不能为空"}

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": model_name or "moonshot-v1-8k",
            "messages": [{"role": "user", "content": "Hi"}],
            "max_tokens": 10
        }

        response = requests.post(
            f"{api_url}/v1/chat/completions",
            headers=headers,
            json=payload,
            timeout=30
        )

        elapsed = int((time.time() - start_time) * 1000)

        if response.status_code == 200:
            data = response.json()
            model = data.get("model", model_name)
            return {
                "connected": True,
                "response_time_ms": elapsed,
                "model": model,
                "message": "连接成功"
            }
        else:
            error = response.json().get("error", {})
            message = error.get("message", f"错误码: {response.status_code}")
            return {"connected": False, "message": message}

    @staticmethod
    def _test_qwen(api_url: str, api_key: str, model_name: str, start_time: float) -> Dict:
        """测试阿里云通义千问连接"""
        if not api_key:
            return {"connected": False, "message": "API Key不能为空"}

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": model_name or "qwen-plus",
            "messages": [{"role": "user", "content": "Hi"}],
            "max_tokens": 10
        }

        response = requests.post(
            f"{api_url}/dashscope/v1/services/aigc/text-generation/generation",
            headers=headers,
            json=payload,
            timeout=30
        )

        elapsed = int((time.time() - start_time) * 1000)

        if response.status_code == 200:
            data = response.json()
            model = data.get("model", model_name)
            return {
                "connected": True,
                "response_time_ms": elapsed,
                "model": model,
                "message": "连接成功"
            }
        else:
            error = response.json().get("error", {})
            message = error.get("message", f"错误码: {response.status_code}")
            return {"connected": False, "message": message}

    @staticmethod
    def call_llm(text: str, doc_type: str = "unknown") -> Dict[str, Any]:
        """调用LLM提取字段"""
        config = AIService.get_default_config()
        if not config:
            return {"error": "未配置AI，请先在设置页面配置API Key"}

        provider = config.get('provider', 'deepseek')
        api_key = config.get('api_key')
        api_url = config.get('api_url', 'https://api.deepseek.com/v1')
        model_name = config.get('model_name', 'deepseek-chat')

        if provider == 'deepseek':
            return AIService._call_deepseek(text, doc_type, api_url, api_key, model_name)
        elif provider == 'ollama':
            return AIService._call_ollama(text, doc_type, api_url, model_name)
        elif provider == 'minimax':
            return AIService._call_minimax(text, doc_type, api_url, api_key, model_name)
        elif provider == 'zhipu':
            return AIService._call_zhipu(text, doc_type, api_url, api_key, model_name)
        elif provider == 'kimi':
            return AIService._call_kimi(text, doc_type, api_url, api_key, model_name)
        elif provider == 'qwen':
            return AIService._call_qwen(text, doc_type, api_url, api_key, model_name)
        else:
            return {"error": f"不支持的提供商: {provider}"}

    @staticmethod
    def _call_deepseek(text: str, doc_type: str, api_url: str, api_key: str, model_name: str) -> Dict:
        """调用DeepSeek API"""
        # 构建prompt
        prompt = AIService._build_extraction_prompt(text, doc_type)

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": model_name,
            "messages": [
                {"role": "system", "content": "你是一个专业的文档信息提取专家。请从文本中提取结构化信息。"},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.1,
            "max_tokens": 2000
        }

        response = requests.post(
            f"{api_url}/chat/completions",
            headers=headers,
            json=payload,
            timeout=60
        )

        if response.status_code == 200:
            data = response.json()
            content = data["choices"][0]["message"]["content"]
            return AIService._parse_llm_response(content)
        else:
            error = response.json().get("error", {})
            return {"error": error.get("message", "API调用失败")}

    @staticmethod
    def _call_ollama(text: str, doc_type: str, api_url: str, model_name: str) -> Dict:
        """调用Ollama API"""
        prompt = AIService._build_extraction_prompt(text, doc_type)

        payload = {
            "model": model_name,
            "prompt": prompt,
            "stream": False
        }

        response = requests.post(
            f"{api_url}/api/generate",
            json=payload,
            timeout=120
        )

        if response.status_code == 200:
            data = response.json()
            content = data.get("response", "")
            return AIService._parse_llm_response(content)
        else:
            return {"error": f"Ollama调用失败: {response.status_code}"}

    @staticmethod
    def _call_minimax(text: str, doc_type: str, api_url: str, api_key: str, model_name: str) -> Dict:
        """调用MiniMax API"""
        prompt = AIService._build_extraction_prompt(text, doc_type)

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": model_name or "abab6.5s-chat",
            "messages": [
                {"role": "system", "content": "你是一个专业的文档信息提取专家。请从文本中提取结构化信息。"},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.1,
            "max_tokens": 2000
        }

        response = requests.post(
            f"{api_url}/v1/text/chatcompletion_v2",
            headers=headers,
            json=payload,
            timeout=60
        )

        if response.status_code == 200:
            data = response.json()
            content = data["choices"][0]["message"]["content"]
            return AIService._parse_llm_response(content)
        else:
            error = response.json().get("error", {})
            return {"error": error.get("message", "MiniMax API调用失败")}

    @staticmethod
    def _call_zhipu(text: str, doc_type: str, api_url: str, api_key: str, model_name: str) -> Dict:
        """调用智谱AI API"""
        prompt = AIService._build_extraction_prompt(text, doc_type)

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": model_name or "glm-4-flash",
            "messages": [
                {"role": "system", "content": "你是一个专业的文档信息提取专家。请从文本中提取结构化信息。"},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.1,
            "max_tokens": 2000
        }

        response = requests.post(
            f"{api_url}/chat/completions",
            headers=headers,
            json=payload,
            timeout=60
        )

        if response.status_code == 200:
            data = response.json()
            content = data["choices"][0]["message"]["content"]
            return AIService._parse_llm_response(content)
        else:
            error = response.json().get("error", {})
            return {"error": error.get("message", "智谱AI API调用失败")}

    @staticmethod
    def _call_kimi(text: str, doc_type: str, api_url: str, api_key: str, model_name: str) -> Dict:
        """调用Kimi(Moonshot) API"""
        prompt = AIService._build_extraction_prompt(text, doc_type)

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": model_name or "moonshot-v1-8k",
            "messages": [
                {"role": "system", "content": "你是一个专业的文档信息提取专家。请从文本中提取结构化信息。"},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.1,
            "max_tokens": 2000
        }

        response = requests.post(
            f"{api_url}/v1/chat/completions",
            headers=headers,
            json=payload,
            timeout=60
        )

        if response.status_code == 200:
            data = response.json()
            content = data["choices"][0]["message"]["content"]
            return AIService._parse_llm_response(content)
        else:
            error = response.json().get("error", {})
            return {"error": error.get("message", "Kimi API调用失败")}

    @staticmethod
    def _call_qwen(text: str, doc_type: str, api_url: str, api_key: str, model_name: str) -> Dict:
        """调用阿里云通义千问API"""
        prompt = AIService._build_extraction_prompt(text, doc_type)

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": model_name or "qwen-plus",
            "input": {
                "messages": [
                    {"role": "system", "content": "你是一个专业的文档信息提取专家。请从文本中提取结构化信息。"},
                    {"role": "user", "content": prompt}
                ]
            },
            "parameters": {
                "temperature": 0.1,
                "max_tokens": 2000
            }
        }

        response = requests.post(
            f"{api_url}/dashscope/v1/services/aigc/text-generation/generation",
            headers=headers,
            json=payload,
            timeout=60
        )

        if response.status_code == 200:
            data = response.json()
            content = data["output"]["text"]
            return AIService._parse_llm_response(content)
        else:
            error = response.json().get("error", {})
            return {"error": error.get("message", "通义千问API调用失败")}

    @staticmethod
    def _build_extraction_prompt(text: str, doc_type: str) -> str:
        """构建提取prompt"""
        # 标准字段定义
        field_defs = {
            "invoice": [
                ("invoice_number", "发票号码"),
                ("invoice_code", "发票代码"),
                ("issue_date", "开票日期"),
                ("seller_name", "销售方名称"),
                ("seller_tax_id", "销售方税号"),
                ("buyer_name", "购买方名称"),
                ("buyer_tax_id", "购买方税号"),
                ("total_amount", "价税合计金额"),
                ("tax_amount", "税额"),
                ("currency", "币种")
            ],
            "contract": [
                ("contract_number", "合同编号"),
                ("party_a", "甲方"),
                ("party_b", "乙方"),
                ("signing_date", "签订日期"),
                ("effective_date", "生效日期"),
                ("expiration_date", "到期日期"),
                ("total_value", "合同金额")
            ],
            "receipt": [
                ("receipt_number", "收据编号"),
                ("receipt_date", "日期"),
                ("payer", "付款人"),
                ("payee", "收款人"),
                ("amount", "金额"),
                ("reason", "收款事由")
            ]
        }

        fields = field_defs.get(doc_type, field_defs["invoice"])
        field_list = "\n".join([f"- {name}: {desc}" for name, desc in fields])

        prompt = f"""请从以下{doc_type}类型的文档中提取关键信息。

需要提取的字段:
{field_list}

文档内容:
---
{text[:4000]}
---

请以JSON格式返回提取结果，只返回JSON，不要其他内容:
{{
  "document_type": "{doc_type}",
  "fields": [
    {{"field_name": "字段名", "field_value": "字段值", "confidence": 0.95}},
    ...
  ]
}}

注意:
- confidence表示置信度(0-1)
- 如果字段未找到，field_value为null
- 只返回JSON格式"""

        return prompt

    @staticmethod
    def _parse_llm_response(content: str) -> Dict:
        """解析LLM响应"""
        try:
            # 尝试提取JSON
            content = content.strip()

            # 处理可能的markdown代码块
            if content.startswith("```"):
                lines = content.split("\n")
                content = "".join(lines[1:-1])

            # 查找JSON开始和结束
            json_start = content.find("{")
            json_end = content.rfind("}")

            if json_start != -1 and json_end != -1:
                json_str = content[json_start:json_end+1]
                result = json.loads(json_str)
                return result
            else:
                return {"error": "无法解析响应内容", "raw": content[:500]}

        except json.JSONDecodeError as e:
            return {"error": f"JSON解析失败: {e}", "raw": content[:500]}

ai_service = AIService()