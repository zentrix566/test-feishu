#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
列出飞书多维表格指定数据表中的记录。

使用前请在 .env 中配置：
FEISHU_APP_ID=cli_xxx
FEISHU_APP_SECRET=xxx
BITABLE_APP_TOKEN=xxx
BITABLE_TABLE_ID=tbl_xxx
"""

import json
import os
from typing import Any, Dict, List

import requests
from dotenv import load_dotenv


load_dotenv()


class FeishuBitableClient:
    """飞书多维表格 API 客户端"""

    def __init__(self, app_id: str, app_secret: str):
        self.app_id = app_id
        self.app_secret = app_secret
        self.base_url = "https://open.feishu.cn"
        self._tenant_access_token = None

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

    def list_records(self, app_token: str, table_id: str) -> List[Dict[str, Any]]:
        """列出指定数据表下的所有记录"""
        app_token = app_token.strip()
        table_id = table_id.strip()
        url = f"{self.base_url}/open-apis/bitable/v1/apps/{app_token}/tables/{table_id}/records"

        records = []
        page_token = None

        while True:
            params = {"page_size": 100}
            if page_token:
                params["page_token"] = page_token

            response = requests.get(url, headers=self.headers, params=params, timeout=15)
            response.raise_for_status()
            result = response.json()

            if result.get("code") != 0:
                raise Exception(f"获取记录失败: {result.get('msg')} (code={result.get('code')})")

            data = result.get("data", {})
            records.extend(data.get("items", []))

            if not data.get("has_more"):
                break
            page_token = data.get("page_token")

        return records


def format_value(value: Any) -> str:
    """把字段值压成适合终端查看的一行"""
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    return str(value)


def main():
    app_id = os.getenv("FEISHU_APP_ID")
    app_secret = os.getenv("FEISHU_APP_SECRET")
    app_token = os.getenv("BITABLE_APP_TOKEN")
    table_id = os.getenv("BITABLE_TABLE_ID")

    if not app_id or not app_secret:
        print("ERROR: 请在 .env 中配置 FEISHU_APP_ID 和 FEISHU_APP_SECRET")
        return

    if not app_token:
        print("ERROR: 请在 .env 中配置 BITABLE_APP_TOKEN")
        return

    if not table_id:
        print("ERROR: 请在 .env 中配置 BITABLE_TABLE_ID")
        return

    print("=" * 60)
    print("Feishu Bitable Records")
    print("=" * 60)
    print(f"App Token: {app_token}")
    print(f"Table ID : {table_id}")

    client = FeishuBitableClient(app_id, app_secret)

    try:
        records = client.list_records(app_token, table_id)

        if not records:
            print("\n没有获取到记录。请检查 app_token、table_id 或应用访问权限。")
            return

        print(f"\n共找到 {len(records)} 条记录：")
        for index, record in enumerate(records, start=1):
            record_id = record.get("record_id", "")
            fields = record.get("fields", {})

            print("\n" + "-" * 60)
            print(f"{index}. record_id: {record_id}")
            for field_name, value in fields.items():
                print(f"   {field_name}: {format_value(value)}")

        print("\n下一步：复制目标行的 record_id，再用它更新指定字段。")

    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    main()
