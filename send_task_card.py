#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
读取飞书多维表格最近一条值班问题单，并发送消息卡片。
"""

import json
import os
from typing import Any, Dict, List, Optional, Tuple

import requests
from dotenv import load_dotenv

from issue_card import FIELD_RECORD_NO, FIELD_SUBMIT_TIME, build_issue_card, text_value, timestamp_value


load_dotenv()


class FeishuClient:
    """飞书 API 客户端"""

    def __init__(self, app_id: str, app_secret: str):
        self.app_id = app_id
        self.app_secret = app_secret
        self.base_url = "https://open.feishu.cn"
        self._tenant_access_token: Optional[str] = None

    def get_tenant_access_token(self) -> str:
        url = f"{self.base_url}/open-apis/auth/v3/tenant_access_token/internal"
        payload = {"app_id": self.app_id.strip(), "app_secret": self.app_secret.strip()}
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

    def list_records(self, app_token: str, table_id: str) -> List[Dict[str, Any]]:
        url = (
            f"{self.base_url}/open-apis/bitable/v1/apps/{app_token.strip()}"
            f"/tables/{table_id.strip()}/records"
        )
        records = []
        page_token = None

        while True:
            params = {"page_size": 100}
            if page_token:
                params["page_token"] = page_token

            response = requests.get(url, headers=self.headers, params=params, timeout=15)
            result = self._parse_response(response)

            if result.get("code") != 0:
                raise Exception(f"获取记录失败: {result.get('msg')} (code={result.get('code')})")

            data = result.get("data", {})
            records.extend(data.get("items", []))

            if not data.get("has_more"):
                break
            page_token = data.get("page_token")

        return records

    def send_interactive_card(self, chat_id: str, card: Dict[str, Any]) -> Dict[str, Any]:
        url = f"{self.base_url}/open-apis/im/v1/messages"
        params = {"receive_id_type": "chat_id"}
        payload = {
            "receive_id": chat_id.strip(),
            "msg_type": "interactive",
            "content": json.dumps(card, ensure_ascii=False),
        }

        response = requests.post(url, headers=self.headers, params=params, json=payload, timeout=15)
        result = self._parse_response(response)

        if result.get("code") != 0:
            raise Exception(f"发送卡片失败: {result.get('msg')} (code={result.get('code')})")

        return result

    @staticmethod
    def _parse_response(response: requests.Response) -> Dict[str, Any]:
        try:
            result = response.json()
        except ValueError:
            result = {"code": response.status_code, "msg": response.text}

        if response.status_code >= 400:
            raise Exception(
                f"HTTP {response.status_code}: {result.get('msg')}\n"
                f"飞书返回: {json.dumps(result, ensure_ascii=False)}"
            )

        return result


def latest_record(records: List[Dict[str, Any]]) -> Tuple[str, Dict[str, Any]]:
    if not records:
        raise Exception("数据表中没有记录")

    record = sorted(
        records,
        key=lambda item: timestamp_value(item.get("fields", {}).get(FIELD_SUBMIT_TIME)),
        reverse=True,
    )[0]
    return record.get("record_id", ""), record.get("fields", {})


def main():
    app_id = os.getenv("FEISHU_APP_ID")
    app_secret = os.getenv("FEISHU_APP_SECRET")
    app_token = os.getenv("BITABLE_APP_TOKEN")
    table_id = os.getenv("BITABLE_TABLE_ID")
    chat_id = os.getenv("TEST_GROUP_CHAT_ID")

    if not app_id or not app_secret:
        print("ERROR: 请在 .env 中配置 FEISHU_APP_ID 和 FEISHU_APP_SECRET")
        return
    if not app_token or not table_id:
        print("ERROR: 请在 .env 中配置 BITABLE_APP_TOKEN 和 BITABLE_TABLE_ID")
        return
    if not chat_id:
        print("ERROR: 请在 .env 中配置 TEST_GROUP_CHAT_ID")
        return

    client = FeishuClient(app_id, app_secret)

    try:
        records = client.list_records(app_token, table_id)
        record_id, fields = latest_record(records)
        card = build_issue_card(record_id, fields)
        result = client.send_interactive_card(chat_id, card)

        print("=" * 60)
        print("Feishu Duty Issue Card Sender")
        print("=" * 60)
        print(f"Record ID: {record_id}")
        print(f"Record No: {text_value(fields.get(FIELD_RECORD_NO))}")
        print(f"Chat ID  : {chat_id}")
        print("\nOK: 值班问题单卡片已发送")
        print(json.dumps(result.get("data", {}), ensure_ascii=False, indent=2))

    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    main()
