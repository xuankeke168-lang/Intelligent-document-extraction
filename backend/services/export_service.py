"""
导出服务 - 生成Excel/JSON/CSV
"""
import json
import csv
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from models.database import get_db_connection
from config import settings

class ExportService:
    """导出服务"""

    @staticmethod
    def get_task_fields(task_id: str) -> List[Dict]:
        """获取任务的字段"""
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT field_name, field_value, confidence
            FROM extraction_fields
            WHERE task_id = ?
            ORDER BY field_name
        """, (task_id,))

        fields = [dict(row) for row in cursor.fetchall()]
        conn.close()

        return fields

    @staticmethod
    def get_tasks_info(task_ids: List[str]) -> List[Dict]:
        """获取多个任务的信息"""
        conn = get_db_connection()
        cursor = conn.cursor()

        placeholders = ','.join('?' * len(task_ids))
        cursor.execute(f"""
            SELECT t.id, t.document_id, t.document_type, t.status,
                   d.original_filename, d.created_at
            FROM extraction_tasks t
            JOIN documents d ON t.document_id = d.id
            WHERE t.id IN ({placeholders})
        """, task_ids)

        tasks = [dict(row) for row in cursor.fetchall()]
        conn.close()

        return tasks

    @staticmethod
    def export_to_excel(task_ids: List[str], include_raw_text: bool = False) -> str:
        """导出为Excel，每个文档类型一个Sheet"""

        # 获取所有任务信息
        tasks_info = {t['id']: t for t in ExportService.get_tasks_info(task_ids)}

        # 按文档类型分组
        type_names = {
            'invoice': '发票',
            'contract': '合同',
            'receipt': '收据',
            'unknown': '未知类型'
        }

        # 样式
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        header_font = Font(color="FFFFFF", bold=True)
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )

        wb = Workbook()
        # 移除默认sheet
        wb.remove(wb.active)

        # 按文档类型分组任务
        tasks_by_type = {}
        for task_id in task_ids:
            task_info = tasks_info.get(task_id, {})
            doc_type = task_info.get('document_type') or 'unknown'
            if doc_type not in tasks_by_type:
                tasks_by_type[doc_type] = []
            tasks_by_type[doc_type].append(task_id)

        # 为每个文档类型创建sheet
        for doc_type, type_task_ids in tasks_by_type.items():
            sheet_name = type_names.get(doc_type, doc_type)
            ws = wb.create_sheet(title=sheet_name)

            # 收集该类型的所有字段名
            all_field_names = set()
            tasks_data = []

            for task_id in type_task_ids:
                fields = ExportService.get_task_fields(task_id)
                for f in fields:
                    all_field_names.add(f['field_name'])
                tasks_data.append({"task_id": task_id, "fields": fields, "info": tasks_info.get(task_id, {})})

            # 表头
            headers = ["文件名", "状态"] + sorted(list(all_field_names))
            if include_raw_text:
                headers.append("原始文本")

            for col, header in enumerate(headers, 1):
                cell = ws.cell(row=1, column=col, value=header)
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal='center')
                cell.border = thin_border

            # 填充数据
            for row_idx, task_data in enumerate(tasks_data, 2):
                task_id = task_data['task_id']
                task_info = task_data['info']
                fields_map = {f['field_name']: f for f in task_data['fields']}

                # 基本信息
                ws.cell(row=row_idx, column=1, value=task_info.get('original_filename', ''))
                ws.cell(row=row_idx, column=2, value=task_info.get('status', ''))

                # 字段数据
                for col, field_name in enumerate(sorted(list(all_field_names)), 3):
                    field = fields_map.get(field_name)
                    ws.cell(row=row_idx, column=col, value=field['field_value'] if field else '')

                # 原始文本
                if include_raw_text:
                    raw_text_col = len(headers)
                    cursor = get_db_connection().cursor()
                    cursor.execute("SELECT raw_text FROM extraction_tasks WHERE id = ?", (task_id,))
                    row_result = cursor.fetchone()
                    if row_result:
                        ws.cell(row=row_idx, column=raw_text_col, value=row_result['raw_text'][:5000] if row_result['raw_text'] else '')

            # 调整列宽
            for col in range(1, len(headers) + 1):
                ws.column_dimensions[ws.cell(row=1, column=col).column_letter].width = 22

        # 保存文件
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"extraction_results_{timestamp}.xlsx"
        export_dir = settings.EXPORT_DIR
        file_path = export_dir / filename
        file_path.parent.mkdir(parents=True, exist_ok=True)

        wb.save(str(file_path))

        return str(file_path)

    @staticmethod
    def export_to_json(task_ids: List[str], include_raw_text: bool = False) -> str:
        """导出为JSON"""
        tasks_info = {t['id']: t for t in ExportService.get_tasks_info(task_ids)}
        results = []

        for task_id in task_ids:
            fields = ExportService.get_task_fields(task_id)
            task_info = tasks_info.get(task_id, {})

            item = {
                "task_id": task_id,
                "filename": task_info.get('original_filename', ''),
                "document_type": task_info.get('document_type', ''),
                "status": task_info.get('status', ''),
                "fields": {f['field_name']: f['field_value'] for f in fields}
            }

            if include_raw_text:
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute("SELECT raw_text FROM extraction_tasks WHERE id = ?", (task_id,))
                row = cursor.fetchone()
                if row:
                    item['raw_text'] = row['raw_text']
                conn.close()

            results.append(item)

        # 保存文件
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"extraction_results_{timestamp}.json"
        export_dir = settings.EXPORT_DIR
        file_path = export_dir / filename
        file_path.parent.mkdir(parents=True, exist_ok=True)

        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2)

        return str(file_path)

    @staticmethod
    def export_to_csv(task_ids: List[str], include_raw_text: bool = False) -> str:
        """导出为CSV"""
        tasks_info = {t['id']: t for t in ExportService.get_tasks_info(task_ids)}

        # 收集所有字段名
        all_field_names = set()
        tasks_data = []

        for task_id in task_ids:
            fields = ExportService.get_task_fields(task_id)
            for f in fields:
                all_field_names.add(f['field_name'])
            tasks_data.append({"task_id": task_id, "fields": fields, "info": tasks_info.get(task_id, {})})

        # 保存文件
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"extraction_results_{timestamp}.csv"
        export_dir = settings.EXPORT_DIR
        file_path = export_dir / filename
        file_path.parent.mkdir(parents=True, exist_ok=True)

        with open(file_path, 'w', encoding='utf-8-sig', newline='') as f:
            writer = csv.writer(f)

            # 表头
            headers = ["文件名", "文档类型", "状态"] + sorted(list(all_field_names))
            if include_raw_text:
                headers.append("原始文本")
            writer.writerow(headers)

            # 数据行
            for i, task_id in enumerate(task_ids):
                task = tasks_data[i]
                fields_map = {f['field_name']: f['field_value'] for f in task['fields']}

                row = [
                    task['info'].get('original_filename', ''),
                    task['info'].get('document_type', ''),
                    task['info'].get('status', '')
                ]

                for field_name in sorted(list(all_field_names)):
                    row.append(fields_map.get(field_name, ''))

                if include_raw_text:
                    conn = get_db_connection()
                    cursor = conn.cursor()
                    cursor.execute("SELECT raw_text FROM extraction_tasks WHERE id = ?", (task_id,))
                    row_result = cursor.fetchone()
                    row.append(row_result['raw_text'][:5000] if row_result and row_result['raw_text'] else '')
                    conn.close()

                writer.writerow(row)

        return str(file_path)

export_service = ExportService()