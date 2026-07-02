---
name: skland-daily-checkin
description: 用于森空岛（https://www.skland.com/）明日方舟每日签到
---

## 目标
每天自动执行森空岛明日方舟签到。通过 Python 脚本调用森空岛 API 完成签到。

## 执行步骤

### 1. 运行签到脚本
```bash
python3 skland_sign.py
```

### 2. 处理结果
- 签到成功：发送成功消息（包含角色名、获得奖励）
- 签到失败：发送失败消息及原因
- 无 token：提示用户配置 token

## Token 配置

Token 通过以下方式获取：
1. 电脑浏览器登录 https://www.skland.com/
2. 访问 https://web-api.skland.com/account/info/hg
3. 复制返回的整个 JSON 内容

Token 保存位置（任选其一）：
- 文件：Skill 目录下的 `TOKEN.txt`（把 JSON 内容粘贴进去）
- 环境变量：`SKLAND_TOKEN`（支持单个 token、JSON、JSON 数组；多个裸 token 可用逗号分隔）
- 自定义 token 文件路径：`SKLAND_TOKEN_FILE=/path/to/TOKEN.txt`

## 安全与边界
本 Skill 仅用于森空岛每日签到，不得进行其他任何操作。
