#!/usr/bin/env python3
"""
harness/validate_brief.py
Gemini(NFL-Film-Scout)가 생성한 01_play_brief.json의 필수 항목과 형식을 검사하는 스크립트.

사용법:
    python harness/validate_brief.py episodes/<episode_id>/01_play_brief.json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

EPISODE_ID_RE = re.compile(r"^[0-9]{4}_wk[0-9]{2}_[a-z]{2,3}_[a-z]{2,3}_q[1-5]$")
VALID_PLAY_TYPES = {"pass", "run", "special_teams"}


def validate_brief(brief_path: Path) -> list[str]:
    errors: list[str] = []

    if not brief_path.exists():
        return [f"파일을 찾을 수 없습니다: {brief_path}"]

    try:
        data: dict[str, Any] = json.loads(brief_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"JSON 파싱 실패: {exc}"]

    required_top = [
        "episode_id",
        "matchup",
        "play_type",
        "scheme_summary",
        "pov_hook_angle",
        "key_timestamps_sec",
        "verified_metrics",
    ]
    for key in required_top:
        if key not in data:
            errors.append(f"최상위 필수 키 누락: '{key}'")
    if errors:
        return errors

    ep_id = str(data["episode_id"])
    if not EPISODE_ID_RE.match(ep_id):
        errors.append(f"episode_id 형식 오류: '{ep_id}' (예: 2026_wk09_gb_ne_q3)")

    if data["play_type"] not in VALID_PLAY_TYPES:
        errors.append(f"play_type 오류: '{data['play_type']}' ({VALID_PLAY_TYPES} 중 하나여야 함)")

    matchup = data["matchup"]
    for k in ("offense_abbr", "defense_abbr", "quarter", "clock", "down_distance", "yard_line"):
        if not matchup.get(k):
            errors.append(f"matchup.{k} 누락 또는 비어 있음")
    if matchup.get("quarter") not in (1, 2, 3, 4, 5):
        errors.append(f"matchup.quarter 범위 오류: {matchup.get('quarter')} (1~5)")

    pov = data["pov_hook_angle"]
    primary = pov.get("primary_pov_player")
    if not isinstance(primary, dict):
        errors.append("pov_hook_angle.primary_pov_player 객체 누락")
    else:
        h = primary.get("height_m")
        if h is None or not (1.50 <= float(h) <= 2.25):
            errors.append(f"primary_pov_player.height_m 범위 오류: {h} (1.50~2.25m)")

    ts = data["key_timestamps_sec"]
    ordered_keys = [
        "snap",
        "fake_or_dropback",
        "pressure_or_read_key",
        "release_or_cutback",
        "catch_or_end",
    ]
    prev_val: float | None = None
    for k in ordered_keys:
        val = ts.get(k)
        if val is not None:
            val_f = float(val)
            if val_f < 0:
                errors.append(f"key_timestamps_sec.{k}는 음수일 수 없습니다: {val_f}")
            if prev_val is not None and val_f < prev_val:
                errors.append(
                    f"타임스탬프 순서 오류: {k}({val_f}s)가 이전 시점({prev_val}s)보다 앞섭니다."
                )
            prev_val = val_f

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate 01_play_brief.json for NFL 3D Shorts pipeline.")
    parser.add_argument("brief_json", type=Path, help="검사할 01_play_brief.json 경로")
    args = parser.parse_args()

    errors = validate_brief(args.brief_json)
    if errors:
        print(f"[FAIL] {len(errors)}개의 오류가 발견되었습니다 ({args.brief_json}):")
        for err in errors:
            print(f"  - {err}")
        return 1

    print(f"[PASS] {args.brief_json} 검증 통과!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
