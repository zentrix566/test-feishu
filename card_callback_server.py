#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
飞书消息卡片回调服务。

功能：
1. 处理飞书开放平台 URL 验证请求。
2. 处理消息卡片按钮点击事件。
3. 根据按钮 value 中的 record_id、field_name、field_value 更新多维表格记录。

部署前请配置环境变量或 .env：
FEISHU_APP_ID=cli_xxx
FEISHU_APP_SECRET=xxx
BITABLE_APP_TOKEN=xxx
BITABLE_TABLE_ID=tbl_xxx

可选：
FEISHU_VERIFICATION_TOKEN=xxx
CALLBACK_HOST=0.0.0.0
CALLBACK_PORT=5000
"""

import json
import os
from typing import Any, Dict, Optional

import requests
from dotenv import load_dotenv
from flask import Flask, jsonify, request

from issue_card import build_issue_card_response


load_dotenv()


app = Flask(__name__)


class FeishuBitableClient:
    """飞书多维表格 API 客户端"""

    def __init__(self, app_id: str, app_secret: str):
        self.app_id = app_id
        self.app_secret = app_secret
        self.base_url = "https://open.feishu.cn"
        self._tenant_access_token: Optional[str] = None

    def get_tenant_access_token(self) -> str:
        """获取 tenant_access_token"""
        url = f"{self.base_url}/open-apis/auth/v3/tenant_access_token/internal"
        payload = {
            "app_id": self.app_id.strip(),
            "app_secret": self.app_secret.strip(),
        }

        response = requests.post(url, json=payload, timeout=15)
        response.raise_for_status()
        result = response.json()

        if result.get("code") != 0:
            raise Exception(f"获取 token 失败: {result.get('msg')} (code={result.get('code')})")

        self._tenant_access_token = result["tenant_access_token"]
        return self._tenant_access_token

    @property
    def headers(self) -> Dict[str, str]:
        if not self._tenant_access_token:
            self.get_tenant_access_token()
        return {
            "Authorization": f"Bearer {self._tenant_access_token}",
            "Content-Type": "application/json; charset=utf-8",
        }

    def update_record_field(
        self,
        app_token: str,
        table_id: str,
        record_id: str,
        field_name: str,
        field_value: Any,
    ) -> Dict[str, Any]:
        """更新某条记录的单个字段"""
        url = (
            f"{self.base_url}/open-apis/bitable/v1/apps/{app_token.strip()}"
            f"/tables/{table_id.strip()}/records/{record_id.strip()}"
        )
        payload = {
            "fields": {
                field_name: field_value,
            }
        }

        response = requests.put(url, headers=self.headers, json=payload, timeout=15)
        result = parse_response(response)

        if result.get("code") != 0:
            raise Exception(
                f"更新失败: {result.get('msg')} (code={result.get('code')}), "
                f"payload={json.dumps(payload, ensure_ascii=False)}"
            )

        return result

    def get_record(self, app_token: str, table_id: str, record_id: str) -> Dict[str, Any]:
        """获取多维表格中的单条记录"""
        url = (
            f"{self.base_url}/open-apis/bitable/v1/apps/{app_token.strip()}"
            f"/tables/{table_id.strip()}/records/{record_id.strip()}"
        )

        response = requests.get(url, headers=self.headers, timeout=15)
        result = parse_response(response)

        if result.get("code") != 0:
            raise Exception(f"获取记录失败: {result.get('msg')} (code={result.get('code')})")

        return result.get("data", {}).get("record", {})


def parse_response(response: requests.Response) -> Dict[str, Any]:
    try:
        result = response.json()
    except ValueError:
        result = {"code": response.status_code, "msg": response.text}

    if response.status_code >= 400:
        raise Exception(
            f"HTTP {response.status_code}: {result.get('msg')}, "
            f"body={json.dumps(result, ensure_ascii=False)}"
        )

    return result


def get_config(name: str, required: bool = True) -> Optional[str]:
    value = os.getenv(name)
    if required and not value:
        raise RuntimeError(f"缺少配置：{name}")
    return value


def verify_token(payload: Dict[str, Any]) -> bool:
    """校验飞书回调 verification token。未配置时跳过校验。"""
    expected_token = os.getenv("FEISHU_VERIFICATION_TOKEN")
    if not expected_token:
        return True

    incoming_token = payload.get("token")
    header = payload.get("header") or {}
    incoming_token = incoming_token or header.get("token")
    return incoming_token == expected_token


def extract_action_value(payload: Dict[str, Any]) -> Dict[str, Any]:
    """兼容飞书不同版本卡片回调结构，提取按钮 value。"""
    event = payload.get("event") or {}
    action = event.get("action") or payload.get("action") or {}
    value = action.get("value")

    if isinstance(value, dict):
        return value

    if isinstance(value, str):
        try:
            parsed = json.loads(value)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            pass

    return {}


def extract_update_token(payload: Dict[str, Any]) -> Optional[str]:
    """从卡片回调中提取延时更新 token。"""
    event = payload.get("event") or {}
    action = event.get("action") or payload.get("action") or {}
    context = event.get("context") or payload.get("context") or {}

    return (
        event.get("token")
        or action.get("token")
        or context.get("token")
        or event.get("update_token")
        or action.get("update_token")
        or context.get("update_token")
    )


def make_toast_response(title: str) -> Dict[str, Any]:
    """返回最小 toast 响应，避免卡片替换结构不兼容。"""
    return {
        "toast": {
            "type": "info",
            "content": title,
        }
    }


def process_card_action(record_id: str, field_name: str, field_value: Any) -> Optional[Dict[str, Any]]:
    """更新表格并返回新版 raw 卡片。"""
    try:
        print(
            f"[card] start action record_id={record_id}, field={field_name}, value={field_value}",
            flush=True,
        )
        client = FeishuBitableClient(
            get_config("FEISHU_APP_ID"),
            get_config("FEISHU_APP_SECRET"),
        )
        app_token = get_config("BITABLE_APP_TOKEN")
        table_id = get_config("BITABLE_TABLE_ID")

        client.update_record_field(app_token, table_id, record_id, field_name, field_value)
        record = client.get_record(app_token, table_id, record_id)
        fields = record.get("fields", {})
        fields[field_name] = field_value
        print(f"[card] table updated record_id={record_id}", flush=True)
        return build_issue_card_response(record_id, fields)
    except Exception:
        print(f"[card] action failed record_id={record_id}", flush=True)
        app.logger.exception("处理卡片状态流转失败：record_id=%s", record_id)
        return None


@app.get("/health")
def health():
    return jsonify({"ok": True})


@app.post("/feishu/card-callback")
def card_callback():
    payload = request.get_json(silent=True) or {}
    print(f"[card] callback payload={json.dumps(payload, ensure_ascii=False)}", flush=True)
    app.logger.info("收到飞书回调：%s", json.dumps(payload, ensure_ascii=False))

    if not verify_token(payload):
        return jsonify({"error": "invalid token"}), 403

    if payload.get("type") == "url_verification":
        return jsonify({"challenge": payload.get("challenge")})

    value = extract_action_value(payload)
    action_name = value.get("action")
    if action_name not in ("complete_task", "start_processing", "confirm_done", "update_field"):
        return jsonify({"message": "ignored"})

    record_id = value.get("record_id")
    field_name = value.get("field_name", "完成状态")
    field_value = value.get("field_value", "已完成")
    print(
        f"[card] action={action_name}, record_id={record_id}, field={field_name}, value={field_value}",
        flush=True,
    )

    if not record_id:
        return jsonify({"error": "missing record_id"}), 400

    card = process_card_action(record_id, field_name, field_value)
    if not card:
        return jsonify(make_toast_response("状态更新失败")), 500

    return jsonify({"toast": {"type": "success", "content": "处理状态已更新"}, "card": card})


if __name__ == "__main__":
    host = os.getenv("CALLBACK_HOST", "0.0.0.0")
    port = int(os.getenv("CALLBACK_PORT", "5000"))
    app.run(host=host, port=port)
