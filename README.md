# skland-daily-checkin

森空岛明日方舟每日签到 Skill。它会读取森空岛账号 token，获取已绑定的明日方舟角色，并调用森空岛签到接口完成每日签到。

## 功能

- 支持一个或多个森空岛账号
- 自动查询账号绑定的明日方舟角色
- 输出每个角色的签到结果和奖励
- 支持通过 `TOKEN.txt`、环境变量或自定义文件路径配置 token

## 安装

需要 Python 3.10 或更高版本。

```bash
git clone https://github.com/<your-name>/skland-daily-checkin.git
cd skland-daily-checkin
python3 -m pip install -r requirements.txt
```

如果你在 Codex 或其他 agent 环境中使用这个 Skill，把整个目录放到对应的 skills 目录即可。

## 获取 Token

1. 在电脑浏览器登录 https://www.skland.com/
2. 访问 https://web-api.skland.com/account/info/hg
3. 复制返回的完整 JSON 内容
4. 将 JSON 保存为 `TOKEN.txt`，或放入环境变量 `SKLAND_TOKEN`

接口返回内容通常类似这样：

```json
{
  "code": 0,
  "data": {
    "content": "这里是一长串登录凭证"
  },
  "msg": "..."
}
```

`TOKEN.example.txt` 里的 `PASTE_YOUR_SKLAND_TOKEN_HERE` 只是占位符。实际使用时，把它替换成接口返回的 `data.content` 值，或者直接把接口返回的完整 JSON 保存到 `TOKEN.txt`。

返回内容中的 `data.content` 是登录凭证，请不要提交到公开仓库，也不要分享给别人。

## 配置方式

### 使用 TOKEN.txt

复制示例文件并填入自己的 token：

```bash
cp TOKEN.example.txt TOKEN.txt
```

然后打开 `TOKEN.txt`，把 `PASTE_YOUR_SKLAND_TOKEN_HERE` 替换成上一步获得的 `data.content`。

`TOKEN.txt` 支持以下格式：

```json
{"code":0,"data":{"content":"YOUR_TOKEN"}}
```

也可以每行放一个裸 token：

```text
TOKEN_1
TOKEN_2
```

### 使用环境变量

```bash
export SKLAND_TOKEN='{"code":0,"data":{"content":"YOUR_TOKEN"}}'
python3 skland_sign.py
```

多个裸 token 可以用逗号分隔：

```bash
export SKLAND_TOKEN='TOKEN_1,TOKEN_2'
```

也可以使用 JSON 数组：

```bash
export SKLAND_TOKEN='["TOKEN_1","TOKEN_2"]'
```

### 自定义 Token 文件路径

```bash
export SKLAND_TOKEN_FILE="$HOME/.config/skland/TOKEN.txt"
python3 skland_sign.py
```

## 运行

```bash
python3 skland_sign.py
```

成功时会输出每个角色的奖励；所有账号都失败时脚本会返回非零退出码，便于定时任务或 CI 判断。

## 定时运行示例

使用 cron 每天 09:00 运行：

```cron
0 9 * * * cd /path/to/skland-daily-checkin && /usr/bin/python3 skland_sign.py >> skland_sign.log 2>&1
```

## 安全提醒

- `TOKEN.txt` 已加入 `.gitignore`，不要把真实 token 提交到仓库。
- 如果 token 已经泄露，请尽快退出森空岛/鹰角账号登录状态并重新获取。
- 本项目仅用于每日签到，请自行确认使用方式符合森空岛服务条款。
