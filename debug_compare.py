#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
对比本地和服务器的配置差异
"""
import os
import sys
sys.stdout.reconfigure(encoding='utf-8')

from dotenv import load_dotenv

load_dotenv()

def mask(s, n=4):
    if not s:
        return "(空)"
    if len(s) <= n * 2:
        return s[:n] + "***" + s[-n:]
    return s[:n] + "***" + s[-n:]

print("=" * 60)
print("当前环境配置检查")
print("=" * 60)
print()
print(f"FEISHU_APP_ID       : {mask(os.getenv('FEISHU_APP_ID', ''))}")
print(f"FEISHU_APP_SECRET   : {mask(os.getenv('FEISHU_APP_SECRET', ''))}")
print(f"BITABLE_APP_TOKEN   : {os.getenv('BITABLE_APP_TOKEN', '(空)')}")
print(f"BITABLE_TABLE_ID    : {os.getenv('BITABLE_TABLE_ID', '(空)')}")
print()
print("请对比本地和服务器的输出是否一致")
print("=" * 60)
