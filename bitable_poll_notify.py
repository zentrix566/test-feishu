#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
飞书多维表格轮询通知服务。

功能：定时检查多维表格新记录，发现新增时自动发送消息卡片到群聊。
使用方法：
    1. 配置 .env 中的相关参数
    2. 运行：python bitable_poll_notify.py
"""

import json
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

import requests
from dotenv import load_dotenv

from issue_card import build_issue_card


load_dotenv()

# 轮询间隔（秒）
POLL_INTERVAL = int(os.getenv("POLL_INTERVAL", "30"))

# 已处理记录的存储文件
PROCESSED_RECORDS_FILE = "processed_records.json"


class FeishuClient:
    """飞书 API 客户端"""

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
            raise Exception(f"获取 token 失败: {result.get('msg')}")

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

    def list_bitable_records(
        self,
        app_token: str,
        table_id: str,
        page_size: int = 100,
    ) -> List[Dict[str, Any]]:
        """列出多维表格中的所有记录"""
        url = (
            f"{self.base_url}/open-apis/bitable/v1/apps/{app_token.strip()}"
            f"/tables/{table_id.strip()}/records"
        )
        params = {
            "page_size": page_size,
        }

        response = requests.get(url, headers=self.headers, params=params, timeout=15)
        result = response.json()

        if result.get("code") != 0:
            raise Exception(f"获取记录失败: {result.get('msg')}")

        return result.get("data", {}).get("items", [])

    def send_group_card(
        self,
        chat_id: str,
        card_data: Dict[str, Any],
    ) -> Dict[str, Any]:
        """发送消息卡片到群聊"""
        url = f"{self.base_url}/open-apis/im/v1/messages"
        params = {"receive_id_type": "chat_id"}
        payload = {
            "receive_id": chat_id.strip(),
            "msg_type": "interactive",
            "content": json.dumps(card_data, ensure_ascii=False),
        }

        response = requests.post(
            url, headers=self.headers, params=params, json=payload, timeout=15
        )
        result = response.json()

        if result.get("code") != 0:
            raise Exception(f"发送卡片失败: {result.get('msg')} (code={result.get('code')})")

        return result


def load_processed_records() -> Set[str]:
    """加载已处理的记录 ID 集合"""
    if not Path(PROCESSED_RECORDS_FILE).exists():
        return set()

    try:
        with open(PROCESSED_RECORDS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return set(data.get("processed_ids", []))
    except Exception:
        return set()


def save_processed_records(processed_ids: Set[str]) -> None:
    """保存已处理的记录 ID 集合"""
    data = {
        "processed_ids": list(processed_ids),
        "last_updated": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    with open(PROCESSED_RECORDS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def get_config(name: str, required: bool = True) -> Optional[str]:
    value = os.getenv(name)
    if required and not value:
        raise RuntimeError(f"缺少配置：{name}")
    return value


def main():
    print("=" * 60)
    print("飞书多维表格轮询通知服务启动")
    print(f"轮询间隔: {POLL_INTERVAL} 秒")
    print("=" * 60)

    client = FeishuClient(
        get_config("FEISHU_APP_ID"),
        get_config("FEISHU_APP_SECRET"),
    )

    app_token = get_config("BITABLE_APP_TOKEN")
    table_id = get_config("BITABLE_TABLE_ID")
    group_chat_id = get_config("TEST_GROUP_CHAT_ID")

    # 首次启动时，加载当前所有记录作为"已处理"基准
    processed_ids = load_processed_records()

    if not processed_ids:
        print("\n[init] 首次启动，获取当前所有记录作为基准...")
        try:
            records = client.list_bitable_records(app_token, table_id)
            processed_ids = {r.get("record_id") for r in records if r.get("record_id")}
            save_processed_records(processed_ids)
            print(f"[init] 已加载 {len(processed_ids)} 条历史记录，不会重复发送通知")
        except Exception as e:
            print(f"[init] 获取初始记录失败: {e}")
            return

    print(f"\n已处理记录数: {len(processed_ids)}")
    print("开始轮询... (按 Ctrl+C 停止)\n")

    try:
        while True:
            try:
                # 获取最新记录
                records = client.list_bitable_records(app_token, table_id)

                # 找出新记录
                new_records = []
                for record in records:
                    record_id = record.get("record_id")
                    if record_id and record_id not in processed_ids:
                        new_records.append(record)

                if new_records:
                    print(f"[{time.strftime('%H:%M:%S')}] 发现 {len(new_records)} 条新记录")

                    for record in new_records:
                        record_id = record.get("record_id")
                        fields = record.get("fields", {})

                        print(f"  → 处理新记录: {record_id}")

                        try:
                            # 构建并发送消息卡片
                            card_data = build_issue_card(record_id, fields)
                            client.send_group_card(group_chat_id, card_data)
                            print(f"  ✓ 已发送卡片通知")

                            # 标记为已处理
                            processed_ids.add(record_id)

                        except Exception as e:
                            print(f"  ✗ 发送失败: {e}")

                    # 保存已处理状态
                    save_processed_records(processed_ids)
                else:
                    print(f"[{time.strftime('%H:%M:%S')}] 无新记录")

                # 等待下一次轮询
                time.sleep(POLL_INTERVAL)

            except Exception as e:
                print(f"[{time.strftime('%H:%M:%S')}] 轮询出错: {e}")
                time.sleep(POLL_INTERVAL)

    except KeyboardInterrupt:
        print("\n\n服务已停止")
        save_processed_records(processed_ids)


if __name__ == "__main__":
    main()
