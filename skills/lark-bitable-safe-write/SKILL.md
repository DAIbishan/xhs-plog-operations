---
name: lark-bitable-safe-write
description: 飞书多维表格（Bitable）安全批量写入与静默失败校验。当需要对 Bitable 做 record-batch-update 批量更新，且必须确保每条记录真正落库（而不是只看接口回 ok:true）时使用。覆盖代理绕过、按视图顺序读取、--json 注入批量写、写后逐条回查、静默失败清单输出四大坑点。
color: "#3370FF"
emoji: 📊
---

# 飞书多维表格 安全批量写入 + 静默失败校验

## 什么时候用
- 对 Bitable 做跨多记录的批量更新（`+record-batch-update`），例如：统一改字段、按行位置重排序号、全局查找替换。
- **任何一次「改表后必须确认生效」的场景** —— 飞书批量更新接口会返回 `ok:true`，但个别记录可能静默没写入（我们被坑过 `recvre4Uw3kRUC` 这条，正文整段没生效接口却报成功）。

## 核心坑点（必须记住）
1. **代理绕过**：本机 lark-cli 默认走 `127.0.0.1:7890` 代理会被拒（`proxyconnect refused`）。任何 lark-cli 命令前都要清掉 proxy 环境变量。两种写法任选：
   - Shell：`env -u HTTP_PROXY -u HTTPS_PROXY -u http_proxy -u https_proxy -u ALL_PROXY -u all_proxy lark-cli ...`
   - Python：在 subprocess 前 `os.environ.pop(v)` 掉这 6 个变量（见脚本）。
2. **必须用 `--view-id` 读顺序**：`+record-list` 默认返回「创建/存储顺序」，不会反映你在界面里**手动拖动行**后的真实可视顺序。要读真实顺序就得带 `--view-id <视图id>`。`+view-list` 可列出视图。
3. **用 `--json` 注入 JSON，别内联**：CLI 已**不支持 `@file` 写法**。批量写用 `--json "$(cat x.json)"` 注入（Windows/GitBash 下 argv 过长时，改由脚本读文件内容直接注入 `--json`，见下）。**读命令（list/get）用 `--format json`，绝不可加 `--json`**（写命令才用 `--json`）。
4. **写后必须逐条回查**：批量更新返回 `ok:true` 不等于每条都生效。正确做法是：写前拉一份快照 → 写入 → 再拉一份 → 逐 rid 逐字段比对预期值 → 输出「成功 / 静默失败」清单。

## 记录数据结构（返回 JSON 的层级）
`+record-list --json` 返回：
```
d['data']['fields']          # list[str] 字段名列表
d['data']['data']            # list[list] 每条记录的值列表（顺序与 fields 对齐）
d['data']['record_id_list']  # list[str] 记录 id 列表
```
组装成 dict：`dict(zip(fields, values[i]))`。

## 批量更新 Payload 格式
```json
{
  "update_records": {
    "recIdxxxx": { "字段名": "新值", "另一个字段": "新值" },
    "recIdyyyy": { "字段名": "新值" }
  }
}
```
⚠️ 不是 `{"records":[...]}`（那是错误格式，会报 800010701）。

## 标准工作流（推荐用脚本）
1. 准备 payload（`update_records` 结构）。
2. 跑 `scripts/safe_bitable_update.py`：
   ```
   python safe_bitable_update.py \
       --base-token <base_token> \
       --table-id <table_id> \
       --view-id <view_id> \        # 需要真实顺序时必填
       --payload update.json \
       [--fields 字段1,字段2]        # 只校验这些字段；默认校验全部被改字段
   ```
3. 脚本会自动：清代理 → 读当前 → 写 → 再读 → 逐条比对 → 打印成功/失败清单；有静默失败则 `exit(2)`。

## 纯 Shell 兜底（不想用脚本时）
```bash
cd /your/project
# 读（带视图顺序，用 --format json）
env -u HTTP_PROXY -u HTTPS_PROXY -u http_proxy -u https_proxy -u ALL_PROXY -u all_proxy \
  lark-cli base +record-list --base-token X --table-id Y --view-id Z --format json > before.json

# 写（--json 注入，@file 已失效）
env -u HTTP_PROXY -u HTTPS_PROXY -u http_proxy -u https_proxy -u ALL_PROXY -u all_proxy \
  lark-cli base +record-batch-update --base-token X --table-id Y --format json --json "$(cat update.json)"

# 再读校验
env -u HTTP_PROXY -u HTTPS_PROXY -u http_proxy -u https_proxy -u ALL_PROXY -u all_proxy \
  lark-cli base +record-list --base-token X --table-id Y --view-id Z --format json > after.json
# 用 python 比对 before/after 里每个 rid 的目标字段
```

## 典型场景
- **按行位置重排序号**：读视图顺序 → 第 i 行标题/正文里的 `DayN` / `进度：N/30篇` 替换为行号 i → 写回 → 逐行校验「标题Day==正文Day==进度==行号」。
- **全局查找替换**：如「210」→「213」，扫所有文本字段，统一替换，回查清零。
- **单字段修正**：某条记录静默失败后，单独生成只含该 rid 的 payload 重推，再校验。

## 注意事项
- 附件上传（`+record-upload-attachment`）必须带 `--base-token` 和 `--table-id`，否则静默失败返回 `{}`。
- file_token 是 27 位字符串，截短会触发 800030413。
- 字段类型：emoji 在飞书表格里只能用**单码点**，禁用 ZWJ 组合（😮‍💨）和 VS16 变体（⚠️）；安全替代：⚠️→🚨、✍️→📝。
