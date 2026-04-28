#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
飞书接口调用简单 Demo
使用前请先配置：
1. 在飞书开放平台创建应用：https://open.feishu.cn/
2. 获取 App ID 和 App Secret
3. 启用应用需要的权限
4. 将配置写入 .env 文件
"""

import os
import requests
import json
from typing import Optional, Dict, Any
from dotenv import load_dotenv

# 从 .env 文件加载环境变量
load_dotenv()


class FeishuClient:
    """飞书 API 客户端"""

    def __init__(self, app_id: str, app_secret: str):
        self.app_id = app_id
        self.app_secret = app_secret
        self.base_url = "https://open.feishu.cn"
        self._tenant_access_token: Optional[str] = None

    def get_tenant_access_token(self) -> str:
        """获取 tenant_access_token

        文档: https://open.feishu.cn/document/server-docs/authentication/access-token/tenant-access-token
        """
        url = f"{self.base_url}/open-apis/auth/v3/tenant_access_token/internal"
        payload = {"app_id": self.app_id, "app_secret": self.app_secret}

        response = requests.post(url, json=payload)
        result = response.json()

        if result.get("code") != 0:
            raise Exception(f"获取 token 失败: {result.get('msg')}")

        self._tenant_access_token = result["tenant_access_token"]
        return self._tenant_access_token

    @property
    def headers(self) -> Dict[str, str]:
        """请求头"""
        if not self._tenant_access_token:
            self.get_tenant_access_token()
        return {
            "Authorization": f"Bearer {self._tenant_access_token}",
            "Content-Type": "application/json",
        }

    def get_application_info(self) -> Dict[str, Any]:
        """获取应用信息

        文档: https://open.feishu.cn/document/server-docs/application-v6/application/get
        """
        url = f"{self.base_url}/open-apis/application/v6/applications/{self.app_id}"
        params = {"lang": "zh_cn"}
        response = requests.get(url, headers=self.headers, params=params)
        return response.json()

    def send_text_message(self, receive_id: str, content: str, receive_id_type: str = "open_id") -> Dict[str, Any]:
        """发送文本消息

        文档: https://open.feishu.cn/document/server-docs/im-v1/message/create
        receive_id_type 可选: open_id, user_id, email, chat_id
        """
        url = f"{self.base_url}/open-apis/im/v1/messages"
        params = {"receive_id_type": receive_id_type}
        payload = {
            "receive_id": receive_id,
            "msg_type": "text",
            "content": json.dumps({"text": content}),
        }

        response = requests.post(url, headers=self.headers, params=params, json=payload)
        return response.json()

    def get_tenant_access_token_info(self) -> Dict[str, Any]:
        """检查 token 状态

        文档: https://open.feishu.cn/document/server-docs/authentication/access-token/get-tenant-access-token-info
        """
        url = f"{self.base_url}/open-apis/auth/v3/tenant_access_token/"
        response = requests.get(url, headers=self.headers)
        return response.json()

    def get_bot_info(self) -> Dict[str, Any]:
        """获取机器人信息

        文档: https://open.feishu.cn/document/server-docs/im-v1/bot/info
        """
        url = f"{self.base_url}/open-apis/im/v1/bot/info"
        response = requests.get(url, headers=self.headers)
        try:
            return response.json()
        except:
            return {"code": -1, "msg": f"Response not JSON: {response.text[:200]}"}


def main():
    # ========== Configuration ==========
    # 从环境变量读取敏感信息
    APP_ID = os.getenv("FEISHU_APP_ID")
    APP_SECRET = os.getenv("FEISHU_APP_SECRET")
    MY_OPEN_ID = os.getenv("MY_OPEN_ID")
    WU_OPEN_ID = os.getenv("WU_OPEN_ID")

    # 检查配置是否完整
    if not APP_ID or not APP_SECRET:
        print("ERROR: 请在 .env 文件中配置 FEISHU_APP_ID 和 FEISHU_APP_SECRET")
        return
    # ===================================

    print("=" * 50)
    print("Feishu API Demo")
    print("=" * 50)

    client = FeishuClient(APP_ID, APP_SECRET)

    try:
        print("\n[1] Getting tenant_access_token...")
        token = client.get_tenant_access_token()
        print(f"    OK: {token[:20]}...")

        print("\n[2] Getting application info...")
        app_info = client.get_application_info()
        print(f"    Raw response: {app_info}")
        if app_info.get("code") == 0:
            app_name = app_info["data"]["app"]["app_name"]
            print(f"    OK App Name: {app_name}")
        else:
            print(f"    ERROR: {app_info.get('msg')}")

        print("\n[3] Token acquired successfully!")
        print("    Now you can call other Feishu APIs with this token.")
        print("    Note: Other APIs require specific permissions to be enabled")
        print("    in the Feishu Open Platform.")

        # 发送测试消息给配置的接收者
        recipients = []
        if MY_OPEN_ID:
            recipients.append(("我", MY_OPEN_ID))
        if WU_OPEN_ID:
            recipients.append(("吴", WU_OPEN_ID))

        if recipients:
            print(f"\n[4] Sending test messages to {len(recipients)} recipients...")
            for name, open_id in recipients:
                result = client.send_text_message(
                    open_id,
                    f"Hello {name}! This is a test message from Feishu Demo."
                )
                if result.get("code") == 0:
                    print(f"    OK Message sent to {name}!")
                else:
                    print(f"    ERROR Failed to send to {name}: {result.get('msg')}")
        else:
            print("\n[4] Skipping message (no recipient IDs configured)")

        print("\n" + "=" * 50)
        print("Demo completed!")
        print("=" * 50)

    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
