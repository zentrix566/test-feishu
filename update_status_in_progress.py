#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
将指定记录的「完成状态」更新为「进行中」。

使用前请在 .env 中配置：
FEISHU_APP_ID=cli_xxx
FEISHU_APP_SECRET=xxx
BITABLE_APP_TOKEN=xxx
BITABLE_TABLE_ID=tbl_xxx
"""

import json
import os
from typing import Any, Dict, Optional

import requests
from dotenv import load_dotenv


load_dotenv()


TARGET_RECORD_ID = "recunMbLt6"
TARGET_FIELD_NAME = "完成状态"
TARGET_FIELD_VALUE = "未完成"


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

    def get_field(self, app_token: str, table_id: str, field_name: str) -> Optional[Dict[str, Any]]:
        """按字段名查找字段元信息"""
        app_token = app_token.strip()
        table_id = table_id.strip()
        url = f"{self.base_url}/open-apis/bitable/v1/apps/{app_token}/tables/{table_id}/fields"
        page_token = None

        while True:
            params = {"page_size": 100}
            if page_token:
                params["page_token"] = page_token

            response = requests.get(url, headers=self.headers, params=params, timeout=15)
            response.raise_for_status()
            result = response.json()

            if result.get("code") != 0:
                raise Exception(f"获取字段失败: {result.get('msg')} (code={result.get('code')})")

            data = result.get("data", {})
            for field in data.get("items", []):
                if field.get("field_name") == field_name:
                    return field

            if not data.get("has_more"):
                break
            page_token = data.get("page_token")

        return None

    def update_record_field(
        self,
        app_token: str,
        table_id: str,
        record_id: str,
        field_name: str,
        field_value: Any,
    ) -> Dict[str, Any]:
        """更新某条记录的单个字段"""
        app_token = app_token.strip()
        table_id = table_id.strip()
        record_id = record_id.strip()
        url = f"{self.base_url}/open-apis/bitable/v1/apps/{app_token}/tables/{table_id}/records/{record_id}"
        payload = {
            "fields": {
                field_name: field_value,
            }
        }

        response = requests.put(url, headers=self.headers, json=payload, timeout=15)
        try:
            result = response.json()
        except ValueError:
            result = {
                "code": response.status_code,
                "msg": response.text,
            }

        if response.status_code >= 400:
            raise Exception(
                f"HTTP {response.status_code}: {result.get('msg')}\n"
                f"飞书返回: {json.dumps(result, ensure_ascii=False)}\n"
                f"请求内容: {json.dumps(payload, ensure_ascii=False)}"
            )

        if result.get("code") != 0:
            raise Exception(
                f"更新失败: {result.get('msg')} (code={result.get('code')})\n"
                f"请求内容: {json.dumps(payload, ensure_ascii=False)}"
            )

        return result


def main():
    app_id = os.getenv("FEISHU_APP_ID")
    app_secret = os.getenv("FEISHU_APP_SECRET")
    app_token = os.getenv("BITABLE_APP_TOKEN")
    table_id = os.getenv("BITABLE_TABLE_ID")

    if not app_id or not app_secret:
        print("ERROR: 请在 .env 中配置 FEISHU_APP_ID 和 FEISHU_APP_SECRET")
        return

    if not app_token or not table_id:
        print("ERROR: 请在 .env 中配置 BITABLE_APP_TOKEN 和 BITABLE_TABLE_ID")
        return

    client = FeishuBitableClient(app_id, app_secret)

    try:
        field = client.get_field(app_token, table_id, TARGET_FIELD_NAME)
        if not field:
            print(f"ERROR: 找不到字段：{TARGET_FIELD_NAME}")
            return

        print("=" * 60)
        print("Feishu Bitable Status Updater")
        print("=" * 60)
        print(f"Record ID: {TARGET_RECORD_ID}")
        print(f"Field    : {TARGET_FIELD_NAME}")
        print(f"Field ID : {field.get('field_id')}")
        print(f"Type     : {field.get('type')}")
        print(f"New Value: {TARGET_FIELD_VALUE}")

        result = client.update_record_field(
            app_token,
            table_id,
            TARGET_RECORD_ID,
            TARGET_FIELD_NAME,
            TARGET_FIELD_VALUE,
        )

        print("\nOK: 更新成功")
        print(json.dumps(result.get("data", {}), ensure_ascii=False, indent=2))

    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    main()
