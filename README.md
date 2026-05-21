# 飞书开发简单 Demo

Python 飞书 API 调用示例项目，包含基础 API、多维表格操作、消息卡片及回调服务。

## 快速开始

### 1. 创建虚拟环境（推荐）

**Windows（PowerShell / CMD）：**
```bash
# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
venv\Scripts\activate

# 激活后，命令行前面会显示 (venv)
```

**macOS / Linux：**
```bash
# 创建虚拟环境
python3 -m venv venv

# 激活虚拟环境
source venv/bin/activate

# 激活后，命令行前面会显示 (venv)
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 获取飞书应用凭证

1. 访问 [飞书开放平台](https://open.feishu.cn/)
2. 创建企业自建应用
3. 在「凭证与基础信息」获取 `App ID` 和 `App Secret`

### 4. 配置并运行 Demo

**安全说明：** 所有敏感配置都通过环境变量管理，不会硬编码在代码中。

1. 复制配置模板：
```bash
cp .env.example .env
```

2. 编辑 `.env` 文件，填入真实配置：
```bash
# 飞书应用凭证
FEISHU_APP_ID=cli_xxxxxxxxxxxxx
FEISHU_APP_SECRET=xxxxxxxxxxxxxxxxxxxx

# 接收者 Open ID
MY_OPEN_ID=ou_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

### 5. 运行脚本

**基础 Demo：**
```bash
python feishu_demo.py
```

**发送群消息：**
```bash
python send_group_message.py
```

**查询用户 Open ID：**
```bash
python get_open_id.py
```

**多维表格 - 列出所有表：**
```bash
python list_bitable_tables.py
```

**多维表格 - 列出表字段：**
```bash
python list_bitable_fields.py
```

**多维表格 - 列出记录：**
```bash
python list_bitable_records.py
```

**发送值班问题单卡片：**
```bash
python send_task_card.py
```

**启动卡片回调服务：**
```bash
python card_callback_server.py
```

**启动表格轮询通知服务（新记录自动发群通知）：**
```bash
python bitable_poll_notify.py
```

## 功能说明

### 基础功能

| 脚本 | 功能说明 |
|------|---------|
| `feishu_demo.py` | 基础 API 演示 - 获取 token、应用信息、发送单聊消息 |
| `send_group_message.py` | 群消息发送 - 纯文本、富文本消息 |
| `get_open_id.py` | 用户 Open ID 查询 - 通过手机号/邮箱查询 |

### 多维表格操作

| 脚本 | 功能说明 |
|------|---------|
| `list_bitable_tables.py` | 列出多维表格中的所有数据表 |
| `list_bitable_fields.py` | 列出指定数据表的所有字段结构 |
| `list_bitable_records.py` | 列出指定数据表的所有记录数据 |

### 消息卡片与回调

| 脚本 | 功能说明 |
|------|---------|
| `issue_card.py` | 值班问题单卡片构建模块 - 飞书 2.0 卡片模板 |
| `send_task_card.py` | 发送值班问题单消息卡片给指定用户 |
| `card_callback_server.py` | Flask 回调服务 - 处理卡片按钮点击事件 |
| `update_status_in_progress.py` | 更新多维表格记录状态示例 |

## 飞书权限配置

如需测试相关功能，需在飞书开放平台「权限管理」中申请并开通对应权限：

### 消息发送权限
- `im:message` - 发送消息
- `im:message:send_as_bot` - 以机器人身份发送消息

### 多维表格权限
- `bitable:app` - 访问多维表格
- `bitable:app:readonly` - 只读访问多维表格
- `bitable:record` - 多维表格记录管理

## 回调服务配置

处理卡片交互事件需要配置回调服务：

1. 启动回调服务：
```bash
python card_callback_server.py
```

2. 使用内网穿透工具（如 ngrok）暴露本地服务：
```bash
ngrok http 5000
```

3. 在飞书开放平台「事件与回调」中配置回调地址：
   - 回调 URL：`https://<ngrok-id>.ngrok.io/card_callback`
   - Verification Token：填入 `.env` 中配置的 `FEISHU_VERIFICATION_TOKEN`

4. 添加事件订阅：`卡片消息回传事件`

## 常用 API 文档

- [认证与授权](https://open.feishu.cn/document/server-docs/authentication/access-token/tenant-access-token)
- [发送消息](https://open.feishu.cn/document/server-docs/im-v1/message/create)
- [消息卡片](https://open.feishu.cn/document/server-docs/im-v1/message-card/overview)
- [多维表格](https://open.feishu.cn/document/server-docs/docs/bitable-v1/bitable-overview)
- [回调事件](https://open.feishu.cn/document/server-docs/event-subscription-guide/event-subscription-overview)

## 项目结构

```
.
├── feishu_demo.py              # 基础 API 演示
├── send_group_message.py       # 群消息发送工具
├── get_open_id.py             # 用户 Open ID 查询工具
├── list_bitable_tables.py     # 列出多维表格所有表
├── list_bitable_fields.py     # 列出表字段结构
├── list_bitable_records.py    # 列出表记录数据
├── issue_card.py              # 值班问题单卡片构建
├── send_task_card.py          # 发送任务消息卡片
├── card_callback_server.py    # Flask 卡片回调服务
├── update_status_in_progress.py  # 更新记录状态示例
├── debug_*.py                 # 调试脚本
├── requirements.txt           # 依赖文件
├── .env.example              # 配置模板（供参考）
├── .env                      # 实际配置（不会被 Git 提交）
├── .gitignore                # Git 忽略规则
└── README.md                 # 说明文档
```

## 虚拟环境常用命令

| 操作 | Windows | macOS / Linux |
|------|---------|---------------|
| 创建 | `python -m venv venv` | `python3 -m venv venv` |
| 激活 | `venv\Scripts\activate` | `source venv/bin/activate` |
| 退出 | `deactivate` | `deactivate` |
| 删除 | 删除 `venv` 文件夹 | `rm -rf venv` |

> 💡 **为什么使用虚拟环境？**
> - 隔离项目依赖，避免与全局 Python 环境冲突
> - 不同项目可以使用不同版本的库
> - 便于管理和复现开发环境

## 安全规范

- ✅ 所有密钥、Token 等敏感信息必须放入 `.env` 文件
- ✅ `.env` 已加入 `.gitignore`，永远不会被提交到代码仓库
- ✅ 使用 `.env.example` 提供配置模板，不含真实数据
- ❌ 禁止在代码中硬编码任何敏感信息
- ❌ 禁止提交包含真实 app_token、table_id 等标识的配置文件

## 许可证

MIT License
