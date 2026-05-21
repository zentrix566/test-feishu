#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
诊断飞书多维表格 91403 权限问题
"""
import json
import os
import sys
import requests
from dotenv import load_dotenv

# 修复 Windows GBK 编码问题
sys.stdout.reconfigure(encoding='utf-8')

load_dotenv()

def get_config(name: str, required: bool = True):
    value = os.getenv(name)
    if required and not value:
        raise RuntimeError(f"缺少配置：{name}")
    return value

def main():
    app_id = get_config("FEISHU_APP_ID")
    app_secret = get_config("FEISHU_APP_SECRET")
    app_token = get_config("BITABLE_APP_TOKEN")
    table_id = get_config("BITABLE_TABLE_ID")
    record_id = "recunMbLt6"  # 你报错的 record_id

    print("=" * 60)
    print("飞书多维表格 91403 权限诊断工具")
    print("=" * 60)
    print()

    # 1. 获取 tenant_access_token
    print("[步骤 1] 获取 tenant_access_token...")
    url = "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal"
    payload = {"app_id": app_id.strip(), "app_secret": app_secret.strip()}
    response = requests.post(url, json=payload, timeout=15)
    result = response.json()

    if result.get("code") != 0:
        print(f"[错误] 获取 token 失败: {result}")
        return
    else:
        print(f"[成功] 获取 token 成功")
        token = result["tenant_access_token"]
        print()

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json; charset=utf-8",
    }

    # 2. 尝试列出表格（验证应用是否有基础权限）
    print("[步骤 2] 验证应用是否能访问多维表格...")
    url = f"https://open.feishu.cn/open-apis/bitable/v1/apps/{app_token.strip()}/tables"
    response = requests.get(url, headers=headers, timeout=15)
    result = response.json()

    if result.get("code") == 91403:
        print("[错误] 错误码 91403 - 最常见原因：")
        print()
        print("  原因 1: 应用没有被添加到多维表格的协作者中")
        print("  解决方法:")
        print(f"    1. 打开你的多维表格: https://xxx.feishu.cn/base/{app_token.strip()}")
        print("    2. 点击右上角的「分享」按钮")
        print("    3. 在「添加协作者」中搜索你的应用名称")
        print("    4. 给应用授予「可编辑」权限")
        print()
        print("  原因 2: 应用权限范围 (scope) 不足")
        print("  解决方法:")
        print(f"    1. 打开飞书开放平台: https://open.feishu.cn/app/{app_id.strip()}")
        print("    2. 进入「权限管理」")
        print("    3. 添加以下权限:")
        print("       - bitable:app  访问和修改多维表格")
        print("       - bitable:readonly:app  只读访问多维表格（如果只需读）")
        print("    4. 点击「批量申请」，等待权限审核通过")
        print()
        print("  原因 3: 使用了 user_access_token 而非 tenant_access_token")
        print("  解决方法: 确保使用 tenant_access_token（企业自建应用推荐）")
        print()
        return
    elif result.get("code") != 0:
        print(f"[错误] 访问失败: {result}")
        return
    else:
        print(f"[成功] 应用可以访问多维表格")
        print()

    # 3. 尝试获取记录
    print("[步骤 3] 验证记录是否存在...")
    url = f"https://open.feishu.cn/open-apis/bitable/v1/apps/{app_token.strip()}/tables/{table_id.strip()}/records/{record_id.strip()}"
    response = requests.get(url, headers=headers, timeout=15)
    result = response.json()

    if result.get("code") != 0:
        print(f"[错误] 获取记录失败: {result}")
        print()
        print("  可能原因:")
        print("  - record_id 错误")
        print("  - table_id 错误")
        print("  - app_token 错误")
        return
    else:
        print(f"[成功] 记录存在")
        print()

    # 4. 尝试更新记录
    print("[步骤 4] 尝试更新记录...")
    url = f"https://open.feishu.cn/open-apis/bitable/v1/apps/{app_token.strip()}/tables/{table_id.strip()}/records/{record_id.strip()}"
    payload = {"fields": {"完成状态": "已完成"}}
    response = requests.put(url, headers=headers, json=payload, timeout=15)
    result = response.json()

    if result.get("code") == 0:
        print(f"[成功] 更新成功!")
    else:
        print(f"[错误] 更新失败: {result}")

    print()
    print("=" * 60)

if __name__ == "__main__":
    main()
