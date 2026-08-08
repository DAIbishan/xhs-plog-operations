#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
飞书多维表格 安全批量更新 + 静默失败校验

用法:
  python safe_bitable_update.py \
      --base-token LOPMbif9vaECumsZKftc3vYdnKd \
      --table-id tblhATeWutCjSFD1 \
      --view-id vewSHHIgVD \
      --payload update.json \
      [--fields 笔记标题,笔记正文]   # 只校验这些字段(默认校验全部被改字段)

流程:
  1. 代理绕过(os.environ 移除 proxy 变量) -- 关键! 本地 127.0.0.1:7890 代理会被拒
  2. +record-list 读取当前记录(带 view-id 以拿到手动拖动后的真实顺序)
  3. +record-batch-update 写入(读文件内容后通过 --json 注入, 不再支持 @file)
  4. 再次 +record-list 读取
  5. 逐条逐字段比对预期值, 输出 成功 / 静默失败 清单
     - 有静默失败则 exit(2), 方便自动化识别

⚠️ CLI 语法变更(2026-08 起):
  - 所有命令须带 `base` 域前缀(如 `lark-cli base +record-batch-update`)。
  - 读命令(list/get)用 `--format json` 取原始 JSON, 不要加 `--json`。
  - 写命令(batch-update)用 `--json <json字符串>` 注入内容, `@file` 写法已失效。
  - lark-cli 在 WorkBuddy 环境是无扩展名脚本, 须经 shell 解析(Windows CreateProcess
    直接调用会 FileNotFound), 故本脚本统一通过 `bash -c` 调起。
"""
import os
import sys
import json
import shlex
import argparse
import subprocess

# 1. 代理绕过: 移除所有 proxy 环境变量
for v in ['HTTP_PROXY', 'HTTPS_PROXY', 'http_proxy', 'https_proxy', 'ALL_PROXY', 'all_proxy']:
    os.environ.pop(v, None)


def run_lark(args, payload=None):
    """调用 lark-cli base 子命令。

    - 读命令(args 内为 list/get 类, 不加 --json): 用 --format json 取原始 JSON 信封。
    - 写命令(args 内为 batch-update 类, 传 payload): 用 --json 注入内容。
    - 经 `bash -c` 调起, 兼容 WorkBuddy 无扩展名 lark-cli 脚本。
    """
    parts = ['lark-cli', 'base'] + list(args) + ['--format', 'json']
    if payload is not None:
        parts += ['--json', json.dumps(payload, ensure_ascii=False)]
    cmdstr = ' '.join(shlex.quote(p) for p in parts)
    r = subprocess.run(['bash', '-c', cmdstr], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"lark-cli failed ({r.returncode}): {r.stderr[:500]}")
    return json.loads(r.stdout)


def list_records(base_token, table_id, view_id=None):
    args = ['+record-list', '--base-token', base_token, '--table-id', table_id]
    if view_id:
        args += ['--view-id', view_id]
    d = run_lark(args)
    fields = d['data']['fields']          # 字段名列表
    vals = d['data']['data']              # 值列表(list of list)
    rids = d['data']['record_id_list']    # 记录 id 列表
    return fields, vals, rids


def batch_update(base_token, table_id, payload_obj):
    args = ['+record-batch-update', '--base-token', base_token, '--table-id', table_id]
    return run_lark(args, payload_obj)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base-token', required=True)
    ap.add_argument('--table-id', required=True)
    ap.add_argument('--view-id', default=None, help='需要真实(拖动后)顺序时必填')
    ap.add_argument('--payload', required=True, help='含 update_records 的 json 文件')
    ap.add_argument('--fields', default=None, help='逗号分隔, 只校验这些字段; 默认校验全部被改字段')
    a = ap.parse_args()

    payload = json.load(open(a.payload, encoding='utf-8'))
    updates = payload.get('update_records', {})
    if not updates:
        print('payload 里没有 update_records, 退出')
        sys.exit(1)

    # 写前读取(建立快照 + 验证 rid 存在)
    fields, vals, rids = list_records(a.base_token, a.table_id, a.view_id)
    rec_map = {}
    for i, rid in enumerate(rids):
        rec_map[rid] = dict(zip(fields, vals[i]))

    missing = [rid for rid in updates if rid not in rec_map]
    if missing:
        print(f"⚠️ 以下 {len(missing)} 个 rid 在表中不存在(将被跳过): {missing[:5]}...")

    print(f"待更新记录数: {len(updates)}")
    batch_update(a.base_token, a.table_id, payload)

    # 写后重新读取
    fields2, vals2, rids2 = list_records(a.base_token, a.table_id, a.view_id)
    rec_map2 = {}
    for i, rid in enumerate(rids2):
        rec_map2[rid] = dict(zip(fields2, vals2[i]))

    check_fields = set(a.fields.split(',')) if a.fields else None
    silent_fail = []
    ok_cnt = 0
    for rid, changed in updates.items():
        rec_new = rec_map2.get(rid)
        if not rec_new:
            silent_fail.append((rid, '<记录丢失>', '', ''))
            continue
        for fld, expected in changed.items():
            if check_fields and fld not in check_fields:
                continue
            actual = rec_new.get(fld, '')
            # 统一成字符串比对(富文本/附件等不同形态)
            if str(actual) != str(expected):
                silent_fail.append((rid, fld, repr(expected)[:50], repr(actual)[:50]))
            else:
                ok_cnt += 1

    print(f"\n✅ 校验通过: {ok_cnt} 处")
    if silent_fail:
        print(f"\n❌ 静默失败: {len(silent_fail)} 处 (接口回 ok:true 但未生效)")
        for rid, fld, exp, act in silent_fail:
            print(f"  rid={rid} | 字段={fld}")
            print(f"      预期={exp}")
            print(f"      实际={act}")
        sys.exit(2)   # 非零退出, 自动化可据此判定失败
    else:
        print("✅ 无静默失败, 全部落库")


if __name__ == '__main__':
    main()
