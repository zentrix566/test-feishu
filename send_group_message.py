#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
飞书群消息发送工具
专门用于向指定群聊发送消息
"""

import os
import requests
import json
from dotenv import load_dotenv

load_dotenv()


class FeishuGroupMessenger:
    """飞书群消息发送器"""

    def __init__(self, app_id: str, app_secret: str):
        self.app_id = app_id
        self.app_secret = app_secret
        self.base_url = "https://open.feishu.cn"
        self._tenant_access_token = None

    def get_tenant_access_token(self) -> str:
        """获取 tenant_access_token"""
        url = f"{self.base_url}/open-apis/auth/v3/tenant_access_token/internal"
        payload = {"app_id": self.app_id, "app_secret": self.app_secret}
        response = requests.post(url, json=payload)
        result = response.json()

        if result.get("code") != 0:
            raise Exception(f"获取 token 失败: {result.get('msg')}")

        self._tenant_access_token = result["tenant_access_token"]
        return self._tenant_access_token

    @property
    def headers(self) -> dict:
        if not self._tenant_access_token:
            self.get_tenant_access_token()
        return {
            "Authorization": f"Bearer {self._tenant_access_token}",
            "Content-Type": "application/json",
        }

    def send_text(self, chat_id: str, content: str) -> dict:
        """发送纯文本消息

        Args:
            chat_id: 群聊 ID（oc_ 开头）
            content: 消息内容
        """
        url = f"{self.base_url}/open-apis/im/v1/messages"
        params = {"receive_id_type": "chat_id"}
        payload = {
            "receive_id": chat_id,
            "msg_type": "text",
            "content": json.dumps({"text": content}),
        }
        response = requests.post(url, headers=self.headers, params=params, json=payload)
        return response.json()

    def send_rich_text(self, chat_id: str, title: str, content: str) -> dict:
        """发送富文本消息（带标题）

        Args:
            chat_id: 群聊 ID
            title: 消息标题
            content: 消息内容
        """
        url = f"{self.base_url}/open-apis/im/v1/messages"
        params = {"receive_id_type": "chat_id"}

        post_content = {
            "zh_cn": {
                "title": title,
                "content": [
                    [{"tag": "text", "text": content}]
                ]
            }
        }

        payload = {
            "receive_id": chat_id,
            "msg_type": "post",
            "content": json.dumps(post_content),
        }
        response = requests.post(url, headers=self.headers, params=params, json=payload)
        return response.json()


def main():
    # Load config from environment variables
    APP_ID = os.getenv("FEISHU_APP_ID")
    APP_SECRET = os.getenv("FEISHU_APP_SECRET")
    GROUP_CHAT_ID = os.getenv("TEST_GROUP_CHAT_ID")

    if not APP_ID or not APP_SECRET:
        print("ERROR: Please configure FEISHU_APP_ID and FEISHU_APP_SECRET in .env")
        return

    if not GROUP_CHAT_ID:
        print("ERROR: Please configure TEST_GROUP_CHAT_ID in .env")
        return

    print("=" * 50)
    print("Feishu Group Message Sender")
    print("=" * 50)

    messenger = FeishuGroupMessenger(APP_ID, APP_SECRET)

    try:
        print(f"\nTarget chat: {GROUP_CHAT_ID}")

        # Example 1: Send plain text message
        print("\n[1] Sending plain text message...")
        result = messenger.send_text(
            GROUP_CHAT_ID,
            "大家好！这是来自 Python 脚本的测试消息。\n\n"
            "自动发送测试\n"
            "发送时间：测试"
        )
        if result.get("code") == 0:
            print("    OK Text message sent!")
        else:
            print(f"    ERROR Failed: {result.get('msg')}")

        # Example 2: Send rich text message
        print("\n[2] Sending rich text message...")
        result = messenger.send_rich_text(
            GROUP_CHAT_ID,
            "系统通知",
            "这是一条富文本格式的消息，支持标题和内容分离。"
        )
        if result.get("code") == 0:
            print("    OK Rich text message sent!")
        else:
            print(f"    ERROR Failed: {result.get('msg')}")

        print("\n" + "=" * 50)
        print("Done!")
        print("=" * 50)

    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
