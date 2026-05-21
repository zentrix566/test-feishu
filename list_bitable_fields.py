#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
列出飞书多维表格指定数据表中的所有字段。

使用前请在 .env 中配置：
FEISHU_APP_ID=cli_xxx
FEISHU_APP_SECRET=xxx
BITABLE_APP_TOKEN=xxx
BITABLE_TABLE_ID=tbl_xxx
"""

import os
from typing import Any, Dict, List

import requests
from dotenv import load_dotenv


load_dotenv()


FIELD_TYPE_NAMES = {
    1: "多行文本",
    2: "数字",
    3: "单选",
    4: "多选",
    5: "日期",
    7: "复选框",
    11: "人员",
    13: "电话号码",
    15: "超链接",
    17: "附件",
    18: "单向关联",
    19: "查找引用",
    20: "公式",
    21: "双向关联",
    22: "地理位置",
    23: "群组",
    1001: "创建时间",
    1002: "最后更新时间",
    1003: "创建人",
    1004: "修改人",
    1005: "自动编号",
}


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

    def list_fields(self, app_token: str, table_id: str) -> List[Dict[str, Any]]:
        """列出指定数据表下的所有字段"""
        app_token = app_token.strip()
        table_id = table_id.strip()
        url = f"{self.base_url}/open-apis/bitable/v1/apps/{app_token}/tables/{table_id}/fields"

        fields = []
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
            fields.extend(data.get("items", []))

            if not data.get("has_more"):
                break
            page_token = data.get("page_token")

        return fields


def format_field_property(field: Dict[str, Any]) -> str:
    """把常见字段属性格式化成一行，方便扫一眼看懂"""
    property_data = field.get("property") or {}
    if not property_data:
        return ""

    linked_table_id = property_data.get("table_id")
    multiple = property_data.get("multiple")

    parts = []
    if linked_table_id:
        parts.append(f"关联表 table_id={linked_table_id}")
    if multiple is not None:
        parts.append(f"是否多选/多关联={multiple}")

    return "；".join(parts)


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
    print("Feishu Bitable Fields")
    print("=" * 60)
    print(f"App Token: {app_token}")
    print(f"Table ID : {table_id}")

    client = FeishuBitableClient(app_id, app_secret)

    try:
        fields = client.list_fields(app_token, table_id)

        if not fields:
            print("\n没有获取到字段。请检查 app_token、table_id 或应用访问权限。")
            return

        print(f"\n共找到 {len(fields)} 个字段：\n")
        for index, field in enumerate(fields, start=1):
            field_id = field.get("field_id", "")
            field_name = field.get("field_name", "")
            field_type = field.get("type")
            type_name = FIELD_TYPE_NAMES.get(field_type, f"未知类型({field_type})")
            property_text = format_field_property(field)

            print(f"{index}. {field_name}")
            print(f"   field_id: {field_id}")
            print(f"   type    : {field_type} ({type_name})")
            if property_text:
                print(f"   property: {property_text}")

        print("\n提示：更新关联字段时，可以优先用字段名；字段类型 18/21 通常是关联字段，19 通常是查找引用。")

    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    main()
