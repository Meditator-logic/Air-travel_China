#!/usr/bin/env python3
"""Read-only structural check for one archived day. It cannot verify factual accuracy."""
import argparse
import json
import re
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True)
    parser.add_argument("--day", type=int, required=True)
    parser.add_argument("--log", help="旧日或非状态 last_log 的相对路径")
    args = parser.parse_args()
    root = Path(args.root).expanduser().resolve()
    errors = []
    try:
        state = json.loads((root / "旅行状态.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        print(json.dumps({"ok": False, "errors": ["状态 JSON 无法读取: " + str(exc)]}, ensure_ascii=False, indent=2))
        return 2
    if args.log:
        log = root / args.log
    elif state.get("last_completed_day") == args.day and state.get("last_log"):
        log = root / state["last_log"]
    else:
        print(json.dumps({"ok": False, "errors": ["旧日请用 --log 指定主日志相对路径"]}, ensure_ascii=False, indent=2))
        return 2
    prefix = f"第{args.day:02d}天_"
    if not log.is_file() or not log.name.startswith(prefix):
        errors.append("主日志不存在或序号不符")
        text = ""
    else:
        text = log.read_text(encoding="utf-8-sig")
    city = log.parent
    required = [f"第{args.day:02d}天_来源记录.json", f"第{args.day:02d}天_归档核验记录.md", "目录.md"]
    # 实景图寻源记录：新归档日强制；以 --log 回溯旧日豁免（历史早于 v5.9，不倒填记录）
    retro = bool(args.log)
    if not retro:
        required.append(f"第{args.day:02d}天_实景图寻源记录.json")
    for filename in required:
        if not (city / filename).is_file():
            errors.append("缺少 " + str(city / filename))
    src = city / f"第{args.day:02d}天_来源记录.json"
    if src.is_file():
        try:
            data = json.loads(src.read_text(encoding="utf-8-sig"))
            if data.get("day") != args.day or not data.get("sources"):
                errors.append("来源 JSON 缺少当天序号或来源列表")
        except ValueError:
            errors.append("来源 JSON 无法解析")
    if not retro:
        search_path = city / f"第{args.day:02d}天_实景图寻源记录.json"
        if search_path.is_file():
            try:
                sdata = json.loads(search_path.read_text(encoding="utf-8-sig"))
            except ValueError:
                sdata = {}
                errors.append("实景图寻源记录 JSON 无法解析")
            channels = sdata.get("channels", [])
            if not isinstance(channels, list) or len(channels) < 3:
                errors.append("实景图寻源记录缺少至少 3 个检索渠道")
            else:
                for idx, ch in enumerate(channels, 1):
                    if not isinstance(ch, dict) or not ch.get("name") or not ch.get("query"):
                        errors.append(f"寻源渠道 {idx} 缺少渠道名或查询词")
                    if isinstance(ch, dict) and ch.get("result") not in ("hit", "no_hit", "error"):
                        errors.append(f"寻源渠道 {idx} result 非法")
            outcome = sdata.get("outcome")
            if outcome not in ("photos_added", "no_usable_photo"):
                errors.append("实景图寻源记录 outcome 非法")
            selected = sdata.get("selected", [])
            if outcome == "photos_added" and (not isinstance(selected, list) or not selected):
                errors.append("outcome=photos_added 但 selected 为空")
            if outcome == "no_usable_photo":
                reason = str(sdata.get("fallback_reason") or "")
                if not reason or reason in ("无来源可追溯", "无合适照片"):
                    errors.append("no_usable_photo 必须写明 ≥3 渠道的降级理由")
                if isinstance(selected, list) and selected:
                    errors.append("no_usable_photo 不应有 selected 图片")
            for item in selected if isinstance(selected, list) else []:
                if not isinstance(item, dict) or not item.get("why_relevant"):
                    errors.append("selected 每条须说明与当日场景的 why_relevant")
            # 照片质量最低要求（v5.11）：至少两张；schema_version>=2 时至少一张支撑当日核心论点
            # 旧记录（v1，含事后补录）不追溯强制质量标记，只保留数量口径
            if outcome == "photos_added":
                if not isinstance(selected, list) or len(selected) < 2:
                    errors.append("photos_added 须至少采用 2 张实景照片")
                try:
                    schema_ver = int(sdata.get("schema_version", 1))
                except (TypeError, ValueError):
                    schema_ver = 1
                if schema_ver >= 2:
                    if not any(isinstance(i, dict) and i.get("supports_core_argument") is True
                               for i in (selected if isinstance(selected, list) else [])):
                        errors.append("schema_version>=2 须至少一张 selected 标 supports_core_argument=true（支撑当日核心论点）")
                    for i in (selected if isinstance(selected, list) else []):
                        if isinstance(i, dict) and "supports_core_argument" in i and not isinstance(i["supports_core_argument"], bool):
                            errors.append("supports_core_argument 必须为布尔值")
            # 底图寻源（v5.10）：≥2 渠道；real_base 底图文件在位；schematic_fallback 逐渠道失败理由
            bm = sdata.get("base_map_search")
            if not isinstance(bm, dict):
                errors.append("寻源记录缺少 base_map_search 底图寻源段")
            else:
                attempts = bm.get("attempts", [])
                if not isinstance(attempts, list) or len(attempts) < 2:
                    errors.append("底图寻源缺少至少 2 个渠道尝试")
                else:
                    for idx, at in enumerate(attempts, 1):
                        if not isinstance(at, dict) or not at.get("channel") or not at.get("query"):
                            errors.append(f"底图渠道 {idx} 缺少渠道名或查询词")
                        if isinstance(at, dict) and at.get("result") not in ("hit", "no_hit", "error"):
                            errors.append(f"底图渠道 {idx} result 非法")
                b_outcome = bm.get("outcome")
                if b_outcome not in ("real_base", "schematic_fallback"):
                    errors.append("底图寻源 outcome 非法（real_base / schematic_fallback）")
                if b_outcome == "real_base":
                    sb = bm.get("selected_base") or {}
                    bf = sb.get("file") if isinstance(sb, dict) else None
                    if not bf:
                        errors.append("real_base 但 selected_base.file 为空")
                    elif not (city / bf).is_file():
                        errors.append("real_base 底图文件不存在: " + bf)
                    if isinstance(sb, dict) and not sb.get("source"):
                        errors.append("real_base 须注明底图来源")
                if b_outcome == "schematic_fallback":
                    reason = str(bm.get("fallback_reason") or "")
                    if not reason or reason in ("网络受限", "瓦片 502", "无底图", "在线瓦片因网络受限（502）未取得"):
                        errors.append("schematic_fallback 必须逐条写明 ≥2 渠道的失败现象")
    if text:
        if "# 题注" not in text or "## 参考文献" not in text:
            errors.append("主日志缺少题注或参考文献")
        refs = [int(x) for x in re.findall(r"^\[(\d+)\]\s", text, re.MULTILINE)]
        if not refs or refs != list(range(1, len(refs) + 1)):
            errors.append("参考文献编号不连续")
        for local in re.findall(r"!\[[^]]*\]\((\./[^)]+)\)", text):
            if not (city / local).is_file():
                errors.append("本地图片不存在: " + local)
        for word in ["唯一住宿", "示意图", "待核"]:
            if word not in text:
                errors.append("缺少关键标记: " + word)
        if (city / "目录.md").is_file() and log.name not in (city / "目录.md").read_text(encoding="utf-8-sig"):
            errors.append("地方目录未链接主日志")
        journey_catalog = root / "目录.md"
        if journey_catalog.is_file() and log.name not in journey_catalog.read_text(encoding="utf-8-sig"):
            errors.append("本趟目录未链接主日志")
    print(json.dumps({"ok": not errors, "day": args.day, "log": str(log), "errors": errors,
                      "photo_search_required": not retro, "base_map_required": not retro,
                      "photo_quality_required": not retro,
                      "scope": "仅结构校验；文献、图片、画质、路况、统计口径需人工复核"}, ensure_ascii=False, indent=2))
    return 2 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
