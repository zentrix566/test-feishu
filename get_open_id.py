#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
获取飞书用户 Open ID 查询工具
支持通过手机号或邮箱查询用户的 Open ID
"""

import os
import requests
import json
from dotenv import load_dotenv

load_dotenv()


class FeishuUserFinder:
    """飞书用户查询工具"""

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

    def get_id_by_mobile(self, mobile: str) -> dict:
        """通过手机号查询用户 ID

        文档: https://open.feishu.cn/document/server-docs/contact-v3/user/batch_get_id
        需要权限: contact:user.base:read
        """
        url = f"{self.base_url}/open-apis/contact/v3/users/batch_get_id"
        params = {"user_id_type": "open_id"}
        payload = {
            "mobiles": [mobile.strip()],
            "include_resigned": False
        }
        response = requests.post(url, headers=self.headers, params=params, json=payload)
        return response.json()

    def get_id_by_email(self, email: str) -> dict:
        """通过邮箱查询用户 ID

        需要权限: contact:user.base:read
        """
        url = f"{self.base_url}/open-apis/contact/v3/users/batch_get_id"
        params = {"user_id_type": "open_id"}
        payload = {
            "emails": [email.strip()],
            "include_resigned": False
        }
        response = requests.post(url, headers=self.headers, params=params, json=payload)
        return response.json()

    def get_current_user_info(self) -> dict:
        """获取当前访问 Token 对应的用户信息（适用于用户级 Token）

        注意：这个接口需要 user_access_token，tenant_access_token 用不了
        """
        url = f"{self.base_url}/open-apis/authen/v1/user_info"
        response = requests.get(url, headers=self.headers)
        return response.json()


def main():
    APP_ID = os.getenv("FEISHU_APP_ID")
    APP_SECRET = os.getenv("FEISHU_APP_SECRET")

    if not APP_ID or not APP_SECRET:
        print("❌ 错误: 请在 .env 文件中配置 FEISHU_APP_ID 和 FEISHU_APP_SECRET")
        return

    print("=" * 60)
    print("飞书用户 Open ID 查询工具")
    print("=" * 60)

    finder = FeishuUserFinder(APP_ID, APP_SECRET)

    try:
        print("\n[1] 正在获取 tenant_access_token...")
        token = finder.get_tenant_access_token()
        print(f"    ✅ Token 获取成功: {token[:20]}...")

        print("\n" + "-" * 60)
        print("查询方式:")
        print("  1. 通过手机号查询")
        print("  2. 通过邮箱查询")
        print("-" * 60)

        choice = input("\n请选择查询方式 (1 或 2，默认 1): ").strip() or "1"

        if choice == "1":
            mobile = input("请输入手机号: ").strip()
            if not mobile:
                print("❌ 手机号不能为空")
                return

            print(f"\n[2] 正在查询手机号 {mobile}...")
            result = finder.get_id_by_mobile(mobile)
        elif choice == "2":
            email = input("请输入邮箱: ").strip()
            if not email:
                print("❌ 邮箱不能为空")
                return

            print(f"\n[2] 正在查询邮箱 {email}...")
            result = finder.get_id_by_email(email)
        else:
            print("❌ 无效的选择")
            return

        print(f"\n原始响应: {json.dumps(result, ensure_ascii=False, indent=2)}")

        if result.get("code") == 0:
            users = result["data"].get("user_list", [])
            if users:
                print("\n" + "=" * 60)
                print("✅ 查询成功！找到以下用户：")
                print("=" * 60)
                for user in users:
                    print(f"\n  Open ID: {user.get('user_id')}")
                    print(f"  手机号: {user.get('mobile')}")
                    print(f"  邮箱: {user.get('email')}")
            else:
                print("\n⚠️  未找到匹配的用户")
        else:
            print(f"\n❌ 查询失败: {result.get('msg')}")
            print(f"\n💡 可能原因：")
            print("  1. 应用没有开通「contact:user.base:read」权限")
            print("  2. 手机号/邮箱不正确")
            print("  3. 用户已离职")
            print("\n👉 请在飞书开放平台 → 权限管理 中申请权限后重试")

        print("\n" + "=" * 60)

    except Exception as e:
        print(f"\n❌ 发生错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
