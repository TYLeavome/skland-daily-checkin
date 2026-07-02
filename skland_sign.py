#!/usr/bin/env python3
"""森空岛明日方舟自动签到脚本"""

import hashlib
import hmac
import json
import os
import sys
import time
import uuid
from pathlib import Path
from urllib import parse

import requests

APP_CODE = '4ca99fa6b56cc2ba'
DEFAULT_TIMEOUT = 20
TOKEN_FILE = Path(os.environ.get(
    'SKLAND_TOKEN_FILE',
    Path(__file__).resolve().with_name('TOKEN.txt'),
)).expanduser()
TOKEN_ENV = os.environ.get('SKLAND_TOKEN', '')

SIGN_URL = "https://zonai.skland.com/api/v1/game/attendance"
BINDING_URL = "https://zonai.skland.com/api/v1/game/player/binding"
GRANT_CODE_URL = "https://as.hypergryph.com/user/oauth2/v2/grant"
CRED_CODE_URL = "https://zonai.skland.com/web/v1/user/auth/generate_cred_by_code"


def generate_signature(token: str, path: str, body_or_query: str) -> tuple:
    """生成签名头"""
    t = str(int(time.time()) - 2)
    token_bytes = token.encode('utf-8')
    header_ca = {'platform': '', 'timestamp': t, 'dId': str(uuid.uuid4()), 'vName': ''}
    header_ca_str = json.dumps(header_ca, separators=(',', ':'))
    s = path + body_or_query + t + header_ca_str
    hex_s = hmac.new(token_bytes, s.encode('utf-8'), hashlib.sha256).hexdigest()
    sign = hashlib.md5(hex_s.encode('utf-8')).hexdigest()
    return sign, header_ca


def get_sign_header(url: str, method: str, body: dict | None, cred_token: str) -> dict:
    """生成带签名的请求头"""
    p = parse.urlparse(url)
    if method.lower() == 'get':
        sign, header_ca = generate_signature(cred_token, p.path, p.query)
    else:
        body_str = json.dumps(body) if body else '{}'
        sign, header_ca = generate_signature(cred_token, p.path, body_str)

    headers = {
        'cred': '',
        'User-Agent': 'Skland/1.0.1 (com.hypergryph.skland; build:100001014; Android 31; ) Okhttp/4.11.0',
        'Accept-Encoding': 'gzip',
        'Connection': 'close',
        'sign': sign,
        'platform': header_ca['platform'],
        'timestamp': header_ca['timestamp'],
        'dId': header_ca['dId'],
        'vName': header_ca['vName'],
    }
    return headers


def get_grant_code(token: str) -> str:
    """通过 token 获取授权码"""
    headers = {
        'User-Agent': 'Skland/1.0.1 (com.hypergryph.skland; build:100001014; Android 31; ) Okhttp/4.11.0',
        'Accept-Encoding': 'gzip',
        'Connection': 'close',
    }
    resp = requests.post(GRANT_CODE_URL, json={
        'appCode': APP_CODE,
        'token': token,
        'type': 0
    }, headers=headers, timeout=DEFAULT_TIMEOUT)
    data = resp.json()
    if resp.status_code != 200:
        raise Exception(f'获取授权码失败（HTTP {resp.status_code}）：{data}')
    if data.get('status') != 0:
        raise Exception(f'获取授权码失败：{data.get("msg", data)}')
    return data['data']['code']


def get_cred(grant_code: str) -> dict:
    """通过授权码获取 cred"""
    headers = {
        'User-Agent': 'Skland/1.0.1 (com.hypergryph.skland; build:100001014; Android 31; ) Okhttp/4.11.0',
        'Accept-Encoding': 'gzip',
        'Connection': 'close',
    }
    resp = requests.post(CRED_CODE_URL, json={
        'code': grant_code,
        'kind': 1
    }, headers=headers, timeout=DEFAULT_TIMEOUT)
    data = resp.json()
    if data.get('code') != 0:
        raise Exception(f'获取cred失败：{data.get("message", data)}')
    return data['data']


def get_binding_list(cred_data: dict) -> list:
    """获取绑定的明日方舟角色列表"""
    cred_token = cred_data['token']
    cred = cred_data.get('cred', '')
    headers = get_sign_header(BINDING_URL, 'get', None, cred_token)
    headers['cred'] = cred
    resp = requests.get(BINDING_URL, headers=headers, timeout=DEFAULT_TIMEOUT)
    data = resp.json()
    if data.get('code') != 0:
        raise Exception(f'获取角色列表失败：{data.get("message", data)}')
    
    characters = []
    for binding in data['data']['list']:
        if binding.get('appCode') != 'arknights':
            continue
        characters.extend(binding.get('bindingList', []))
    return characters


def do_sign(cred_data: dict) -> list:
    """执行签到"""
    cred_token = cred_data['token']
    cred = cred_data['cred']
    
    characters = get_binding_list(cred_data)
    
    results = []
    for char in characters:
        body = {'gameId': 1, 'uid': char.get('uid')}
        headers = get_sign_header(SIGN_URL, 'post', body, cred_token)
        headers['cred'] = cred
        
        resp = requests.post(SIGN_URL, headers=headers, json=body, timeout=DEFAULT_TIMEOUT)
        data = resp.json()
        
        name = char.get('nickName', '未知')
        channel = char.get('channelName', '')
        
        if data.get('code') != 0:
            msg = f'角色 {name}({channel}) 签到失败：{data.get("message", data)}'
            results.append({'success': False, 'name': name, 'channel': channel, 'msg': msg})
            continue
        
        awards = data['data']['awards']
        for award in awards:
            res = award['resource']
            count = award.get('count') or 1
            msg = f'角色 {name}({channel}) 签到成功，获得 {res["name"]}×{count}'
            results.append({'success': True, 'name': name, 'channel': channel, 'msg': msg,
                           'award_name': res['name'], 'award_count': count})
    
    return results


def extract_token(value) -> list[str]:
    """从裸 token、森空岛 JSON 或数组中提取 token。"""
    if isinstance(value, str):
        token = value.strip()
        if not token:
            return []
        try:
            return extract_token(json.loads(token))
        except json.JSONDecodeError:
            return [token]

    if isinstance(value, list):
        tokens = []
        for item in value:
            tokens.extend(extract_token(item))
        return tokens

    if isinstance(value, dict):
        content = value.get('data', {}).get('content')
        if content:
            return [str(content).strip()]
        for key in ('content', 'token'):
            if value.get(key):
                return [str(value[key]).strip()]

    return []


def load_env_tokens() -> list[str]:
    if not TOKEN_ENV:
        return []

    tokens = extract_token(TOKEN_ENV)
    if len(tokens) == 1 and ',' in tokens[0]:
        return [t.strip() for t in tokens[0].split(',') if t.strip()]
    return tokens


def load_file_tokens() -> list[str]:
    if not TOKEN_FILE.exists():
        return []

    content = TOKEN_FILE.read_text(encoding='utf-8').strip()
    if not content:
        return []

    try:
        return extract_token(json.loads(content))
    except json.JSONDecodeError:
        pass

    parsed_tokens = []
    for line in content.splitlines():
        parsed_tokens.extend(extract_token(line))
    return parsed_tokens


def load_tokens() -> list[str]:
    """加载 token 列表。"""
    tokens = []
    tokens.extend(load_env_tokens())

    if not tokens:
        tokens.extend(load_file_tokens())

    return tokens


def main():
    tokens = load_tokens()
    if not tokens:
        print("❌ 森空岛签到失败：未找到 token。")
        print("请获取 token 后保存到以下任一位置：")
        print(f"  1. 文件：{TOKEN_FILE}")
        print(f"  2. 环境变量：SKLAND_TOKEN")
        print()
        print("获取 token 的方法：")
        print("  登录 https://www.skland.com/ 后，访问：")
        print("  https://web-api.skland.com/account/info/hg")
        print("  将返回的 JSON 内容保存到 TOKEN.txt")
        sys.exit(1)
    
    all_results = []
    for i, token in enumerate(tokens):
        print(f"处理第 {i+1}/{len(tokens)} 个账号...")
        try:
            grant_code = get_grant_code(token)
            cred_data = get_cred(grant_code)
            results = do_sign(cred_data)
            all_results.extend(results)
        except Exception as e:
            err_msg = f"签到失败：{e}"
            print(f"  ❌ {err_msg}")
            all_results.append({'success': False, 'msg': err_msg})
    
    # 输出汇总
    print()
    has_success = any(r.get('success') for r in all_results)
    has_failure = any(not r.get('success') for r in all_results)
    
    summary_lines = []
    for r in all_results:
        prefix = '✅' if r.get('success') else '❌'
        summary_lines.append(f"{prefix} {r['msg']}")
    
    summary = '\n'.join(summary_lines)
    print(summary)
    
    # 返回状态码
    if not has_success and has_failure:
        print("\n所有账号签到均失败！")
        sys.exit(1)
    
    print("\n签到完成！")
    return summary


if __name__ == '__main__':
    main()
