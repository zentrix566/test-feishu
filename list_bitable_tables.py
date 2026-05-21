#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
列出飞书多维表格中的所有数据表。

使用前请在 .env 中配置：
FEISHU_APP_ID=cli_xxx
FEISHU_APP_SECRET=xxx
BITABLE_APP_TOKEN=xxx
"""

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

    def list_tables(self, app_token: str) -> List[Dict[str, Any]]:
        """列出指定多维表格下的所有数据表"""
        app_token = app_token.strip()
        url = f"{self.base_url}/open-apis/bitable/v1/apps/{app_token}/tables"

        tables = []
        page_token = None

        while True:
            params = {"page_size": 100}
            if page_token:
                params["page_token"] = page_token

            response = requests.get(url, headers=self.headers, params=params, timeout=15)
            response.raise_for_status()
            result = response.json()

            if result.get("code") != 0:
                raise Exception(f"获取数据表失败: {result.get('msg')} (code={result.get('code')})")

            data = result.get("data", {})
            tables.extend(data.get("items", []))

            if not data.get("has_more"):
                break
            page_token = data.get("page_token")

        return tables


def main():
    app_id = os.getenv("FEISHU_APP_ID")
    app_secret = os.getenv("FEISHU_APP_SECRET")
    app_token = os.getenv("BITABLE_APP_TOKEN")

    if not app_id or not app_secret:
        print("ERROR: 请在 .env 中配置 FEISHU_APP_ID 和 FEISHU_APP_SECRET")
        return

    if not app_token:
        print("ERROR: 请在 .env 中配置 BITABLE_APP_TOKEN")
        print("提示：打开多维表格页面，URL 中 /base/ 后面的那段通常就是 app_token。")
        return

    print("=" * 60)
    print("Feishu Bitable Tables")
    print("=" * 60)
    print(f"App Token: {app_token}")

    client = FeishuBitableClient(app_id, app_secret)

    try:
        tables = client.list_tables(app_token)

        if not tables:
            print("\n没有获取到数据表。请检查应用是否有该多维表格的访问权限。")
            return

        print(f"\n共找到 {len(tables)} 个数据表：\n")
        for index, table in enumerate(tables, start=1):
            table_id = table.get("table_id", "")
            name = table.get("name", "")
            revision = table.get("revision", "")
            print(f"{index}. {name}")
            print(f"   table_id: {table_id}")
            if revision:
                print(f"   revision: {revision}")

        print("\n下一步：把目标 table_id 复制到 .env，后续可以继续列字段和记录。")

    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    main()
