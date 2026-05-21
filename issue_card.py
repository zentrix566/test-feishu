#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
值班问题单飞书 2.0 消息卡片构建逻辑。
"""

import json
import os
from datetime import datetime
from typing import Any, Dict


FIELD_RECORD_NO = os.getenv("ISSUE_FIELD_RECORD_ID", "记录ID")
FIELD_SUBMIT_TIME = os.getenv("ISSUE_FIELD_SUBMIT_TIME", "提交时间")
FIELD_REPORTER = os.getenv("ISSUE_FIELD_REPORTER", "反馈人员")
FIELD_CUSTOMER = os.getenv("ISSUE_FIELD_CUSTOMER", "客户名称")
FIELD_PROBLEM = os.getenv("ISSUE_FIELD_PROBLEM", "客户问题")
FIELD_DUTY_OWNER = os.getenv("ISSUE_FIELD_DUTY_OWNER", "值班人员")
FIELD_AI_SOLUTION = os.getenv("ISSUE_FIELD_AI_SOLUTION", "AI给出的解决方案")

PROCESS_FIELD = os.getenv("ISSUE_PROCESS_FIELD", "当前状态")
STATUS_TODO = os.getenv("ISSUE_STATUS_TODO", "未完成")
STATUS_PROCESSING = os.getenv("ISSUE_STATUS_PROCESSING", "进行中")
STATUS_DONE = os.getenv("ISSUE_STATUS_DONE", "已完成")

DEFAULT_DETAIL_URL = "https://xxx.feishu.cn/base/xxxxxxxxxxxxxxxxxxxxxx?table=tblxxxxxxxxxxxxxx&view=xxxxxxxxxx"
DETAIL_URL = os.getenv("ISSUE_DETAIL_URL") or DEFAULT_DETAIL_URL
SOURCE_NAME = os.getenv("ISSUE_SOURCE_NAME", "值班-问题记录表")


def text_value(value: Any, mention_people: bool = False) -> str:
    if value is None:
        return ""
    if isinstance(value, list):
        return " ".join([text_value(item, mention_people=mention_people) for item in value if item])
    if isinstance(value, dict):
        user_id = value.get("id") or value.get("open_id") or value.get("user_id")
        name = value.get("name") or value.get("en_name") or value.get("email")
        if mention_people and user_id:
            return f"<at id={user_id}></at>"
        return name or value.get("text") or value.get("value") or json.dumps(value, ensure_ascii=False)
    return str(value)


def timestamp_value(value: Any) -> float:
    if value is None:
        return 0
    if isinstance(value, (int, float)):
        return float(value) / 1000 if float(value) > 10_000_000_000 else float(value)
    raw = str(value).strip()
    if raw.isdigit():
        number = float(raw)
        return number / 1000 if number > 10_000_000_000 else number
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y/%m/%d %H:%M:%S", "%Y-%m-%d", "%Y/%m/%d"):
        try:
            return datetime.strptime(raw, fmt).timestamp()
        except ValueError:
            pass
    return 0


def display_time(value: Any) -> str:
    if isinstance(value, (int, float)) or (isinstance(value, str) and value.strip().isdigit()):
        timestamp = timestamp_value(value)
        if timestamp:
            return datetime.fromtimestamp(timestamp).strftime("%Y-%m-%d %H:%M:%S")
    return text_value(value)


def button_config(status: str) -> Dict[str, Any]:
    if status == STATUS_DONE:
        return {
            "content": "✅已完成",
            "type": "primary",
            "disabled": True,
            "action": "noop",
            "next_value": STATUS_DONE,
            "status_line": "✅已完成",
        }
    if status == STATUS_PROCESSING:
        return {
            "content": "进行中|点我确认完成",
            "type": "danger",
            "disabled": False,
            "action": "confirm_done",
            "next_value": STATUS_DONE,
            "status_line": STATUS_PROCESSING,
        }
    return {
        "content": "点我开始处理",
        "type": "danger",
        "disabled": False,
        "action": "start_processing",
        "next_value": STATUS_PROCESSING,
        "status_line": status or STATUS_TODO,
    }


def build_issue_card_data(record_id: str, fields: Dict[str, Any]) -> Dict[str, Any]:
    record_no = text_value(fields.get(FIELD_RECORD_NO)) or record_id
    submit_time = display_time(fields.get(FIELD_SUBMIT_TIME)) or "未填写"
    reporter = text_value(fields.get(FIELD_REPORTER), mention_people=True) or "未填写"
    customer = text_value(fields.get(FIELD_CUSTOMER)) or "未填写"
    problem = text_value(fields.get(FIELD_PROBLEM)) or "未填写"
    duty_owner = text_value(fields.get(FIELD_DUTY_OWNER), mention_people=True) or "未填写"
    ai_solution = text_value(fields.get(FIELD_AI_SOLUTION)) or "暂无"
    status = text_value(fields.get(PROCESS_FIELD)) or STATUS_TODO
    btn = button_config(status)

    return {
        "schema": "2.0",
        "config": {
            "update_multi": True,
            "style": {
                "text_size": {
                    "normal_v2": {
                        "default": "normal",
                        "pc": "normal",
                        "mobile": "heading",
                    }
                }
            },
        },
        "header": {
            "template": "purple",
            "title": {
                "tag": "plain_text",
                "content": "你的[值班问题单]已被创建，请查收~~",
            },
            "subtitle": {"tag": "plain_text", "content": ""},
        },
        "body": {
            "direction": "vertical",
            "horizontal_spacing": "8px",
            "vertical_spacing": "8px",
            "horizontal_align": "left",
            "vertical_align": "top",
            "elements": [
                {
                    "tag": "markdown",
                    "content": (
                        f"**记录ID**：{record_no}\n"
                        f"**提交时间**：{submit_time}\n"
                        f"**反馈人员**：{reporter}\n"
                        f"**客户名称**：{customer}\n"
                        f"**客户问题**：{problem}\n"
                        f"**值班人员**：{duty_owner}\n"
                        f"**当前状态**：{btn['status_line']}\n\n"
                        f"---\n"
                        f"**AI给出的解决方案**：{ai_solution}"
                    ),
                    "text_align": "left",
                    "text_size": "normal_v2",
                    "margin": "0px 0px 0px 0px",
                },
                {
                    "tag": "form",
                    "elements": [
                        {
                            "tag": "column_set",
                            "flex_mode": "flow",
                            "horizontal_spacing": "8px",
                            "horizontal_align": "left",
                            "columns": [
                                {
                                    "tag": "column",
                                    "width": "auto",
                                    "elements": [
                                        {
                                            "tag": "button",
                                            "text": {"tag": "plain_text", "content": btn["content"]},
                                            "type": btn["type"],
                                            "width": "default",
                                            "size": "medium",
                                            "disabled": btn["disabled"],
                                            "behaviors": [
                                                {
                                                    "type": "callback",
                                                    "value": {
                                                        "action": btn["action"],
                                                        "record_id": record_id,
                                                        "field_name": PROCESS_FIELD,
                                                        "field_value": btn["next_value"],
                                                    },
                                                }
                                            ],
                                            "form_action_type": "submit",
                                            "name": "process_status_button",
                                            "element_id": "status",
                                        }
                                    ],
                                },
                                {
                                    "tag": "column",
                                    "width": "auto",
                                    "elements": [
                                        {
                                            "tag": "button",
                                            "text": {"tag": "plain_text", "content": "查看详情"},
                                            "type": "primary",
                                            "width": "default",
                                            "size": "medium",
                                            "behaviors": [
                                                {
                                                    "type": "open_url",
                                                    "default_url": DETAIL_URL,
                                                    "pc_url": DETAIL_URL,
                                                    "ios_url": DETAIL_URL,
                                                    "android_url": DETAIL_URL,
                                                }
                                            ],
                                            "name": "detail_button",
                                        }
                                    ],
                                },
                            ],
                        }
                    ],
                    "direction": "vertical",
                    "horizontal_align": "left",
                    "vertical_align": "top",
                    "padding": "0px 0px 0px 0px",
                    "margin": "0px 0px 0px 0px",
                    "name": "issue_form",
                },
                {
                    "tag": "markdown",
                    "content": f"---\n来自 [{SOURCE_NAME}]({DETAIL_URL})",
                    "text_align": "left",
                    "text_size": "normal_v2",
                    "margin": "0px 0px 0px 0px",
                },
            ],
        },
    }


def build_issue_card(record_id: str, fields: Dict[str, Any]) -> Dict[str, Any]:
    """发送消息时使用的卡片结构。"""
    return build_issue_card_data(record_id, fields)


def build_issue_card_response(record_id: str, fields: Dict[str, Any]) -> Dict[str, Any]:
    """卡片回调响应中使用的 raw 卡片结构。"""
    return {
        "type": "raw",
        "data": build_issue_card_data(record_id, fields),
    }
