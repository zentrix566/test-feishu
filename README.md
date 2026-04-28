# 飞书开发简单 Demo

Python 飞书 API 调用示例项目。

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

**运行基础 Demo：**
```bash
python feishu_demo.py
```

**发送群消息：**
```bash
python send_group_message.py
```

## 功能说明

### feishu_demo.py - 基础 API 演示
- 获取 `tenant_access_token`
- 获取应用信息
- 给指定用户发送单聊消息

### send_group_message.py - 群消息发送
- 给指定群聊发送纯文本消息
- 给指定群聊发送富文本消息（带标题）

## 发送消息说明

如需测试发送消息功能：

1. 在飞书开放平台「权限管理」中，申请并开通以下权限：
   - `im:message` - 发送消息
   - `im:message:send_as_bot` - 以机器人身份发送消息

2. 发布版本，等待企业管理员审批

3. 获取接收者 ID（`open_id`、`user_id`、`email` 或 `chat_id`），填入配置

## 常用 API 文档

- [认证与授权](https://open.feishu.cn/document/server-docs/authentication/access-token/tenant-access-token)
- [发送消息](https://open.feishu.cn/document/server-docs/im-v1/message/create)
- [机器人信息](https://open.feishu.cn/document/server-docs/im-v1/bot/info)

## 项目结构

```
.
├── feishu_demo.py          # 基础 API 演示
├── send_group_message.py   # 群消息发送工具
├── requirements.txt        # 依赖文件
├── .env.example           # 配置模板（供参考）
├── .env                   # 实际配置（不会被 Git 提交）
├── .gitignore             # Git 忽略规则
└── README.md              # 说明文档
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

## 许可证

MIT License
