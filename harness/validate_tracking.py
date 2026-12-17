#!/usr/bin/env python3
"""
harness/validate_tracking.py
02_tracking.json의 물리적·구조적 무결성을 검사하는 결정론적 하네스 스크립트.

사용법:
    python harness/validate_tracking.py episodes/<episode_id>/02_tracking.json
    python harness/validate_tracking.py episodes/<episode_id>/02_tracking.json --brief episodes/<episode_id>/01_play_brief.json
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

FIELD_X_MIN, FIELD_X_MAX = 0.0, 120.0
FIELD_Y_MIN, FIELD_Y_MAX = 0.0, 53.3
BALL_Z_MIN, BALL_Z_MAX = 0.0, 35.0
MAX_PLAYER_SPEED_YD_PER_SEC = 12.0  # ~24.5 mph 초과 시 ID 스위칭/순간이동 오류로 간주
MIN_HEIGHT_M, MAX_HEIGHT_M = 1.50, 2.25
TIMESTAMP_SYNC_TOLERANCE_SEC = 0.35


def validate_tracking(
    tracking_path: Path,
    brief_path: Path | None = None,
) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    if not tracking_path.exists():
        return [f"파일을 찾을 수 없습니다: {tracking_path}"], warnings

    try:
        data: dict[str, Any] = json.loads(tracking_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"JSON 파싱 실패: {exc}"], warnings

    # 1. 최상위 필수 키 검사
    required_top = ["episode_id", "fps", "play_type", "teams", "roster", "events", "frames"]
    for key in required_top:
        if key not in data:
            errors.append(f"최상위 필수 키 누락: '{key}'")
    if errors:
        return errors, warnings

    fps = float(data["fps"])
    if fps <= 0:
        errors.append(f"유효하지 않은 fps 값: {fps}")
        return errors, warnings

    # 2. 로스터 검사 (공격 11명 + 수비 11명 = 22명)
    roster = data["roster"]
    roster_ids: set[int] = set()
    off_count = 0
    def_count = 0

    for idx, p in enumerate(roster):
        pid = p.get("id")
        team = p.get("team")
        height = p.get("height_m")

        if pid is None:
            errors.append(f"roster[{idx}]에 id가 없습니다.")
            continue
        if pid in roster_ids:
            errors.append(f"roster에 중복된 선수 id가 있습니다: {pid}")
        roster_ids.add(pid)

        if team == "OFF":
            off_count += 1
        elif team == "DEF":
            def_count += 1
        else:
            errors.append(f"선수 id={pid}의 team 값이 올바르지 않습니다: {team} (OFF 또는 DEF만 허용)")

        if height is None or not (MIN_HEIGHT_M <= float(height) <= MAX_HEIGHT_M):
            errors.append(
                f"선수 id={pid}의 height_m({height})가 허용 범위({MIN_HEIGHT_M}~{MAX_HEIGHT_M}m)를 벗어났습니다."
            )

    if off_count != 11 or def_count != 11:
        errors.append(f"선수 인원 오류: OFF={off_count}명, DEF={def_count}명 (각 11명, 총 22명 필수)")

    # 3. 프레임 시퀀스, 좌표 범위, 순간이동(ID 스위칭) 검사
    frames = data["frames"]
    if not frames:
        errors.append("frames 배열이 비어 있습니다.")
        return errors, warnings

    prev_frame_num: int | None = None
    prev_positions: dict[int, tuple[float, float]] = {}
    frame_numbers: set[int] = set()

    for f_obj in frames:
        f_num = f_obj.get("frame")
        if f_num is None:
            errors.append("frame 번호가 누락된 프레임 항목이 있습니다.")
            continue
        frame_numbers.add(f_num)

        if prev_frame_num is not None and f_num <= prev_frame_num:
            errors.append(f"프레임 번호가 오름차순이 아닙니다: {prev_frame_num} -> {f_num}")

        # 공 좌표 검사
        ball = f_obj.get("ball")
        if not isinstance(ball, dict):
            errors.append(f"frame {f_num}: ball 객체 누락")
        else:
            bx, by, bz = ball.get("x"), ball.get("y"), ball.get("z")
            if bx is None or not (FIELD_X_MIN <= float(bx) <= FIELD_X_MAX):
                errors.append(f"frame {f_num}: ball.x={bx} 범위 이탈 (0~120)")
            if by is None or not (FIELD_Y_MIN <= float(by) <= FIELD_Y_MAX):
                errors.append(f"frame {f_num}: ball.y={by} 범위 이탈 (0~53.3)")
            if bz is None or not (BALL_Z_MIN <= float(bz) <= BALL_Z_MAX):
                errors.append(f"frame {f_num}: ball.z={bz} 범위 이탈 (0~35)")

        # 선수 좌표 검사
        players = f_obj.get("players", [])
        seen_ids: set[int] = set()
        curr_positions: dict[int, tuple[float, float]] = {}

        for p in players:
            pid = p.get("id")
            px, py = p.get("x"), p.get("y")
            if pid is None or px is None or py is None:
                errors.append(f"frame {f_num}: 선수 id/x/y 누락 ({p})")
                continue

            if pid in seen_ids:
                errors.append(f"frame {f_num}: 중복 선수 id={pid}")
            seen_ids.add(pid)

            px_f, py_f = float(px), float(py)
            if not (FIELD_X_MIN <= px_f <= FIELD_X_MAX):
                errors.append(f"frame {f_num}, id={pid}: x={px_f:.2f} 필드 범위 이탈 (0~120)")
            if not (FIELD_Y_MIN <= py_f <= FIELD_Y_MAX):
                errors.append(f"frame {f_num}, id={pid}: y={py_f:.2f} 필드 범위 이탈 (0~53.3)")

            curr_positions[pid] = (px_f, py_f)

            # 직전 프레임 대비 이동 속도(순간이동/ID 스위칭) 검사
            if prev_frame_num is not None and pid in prev_positions:
                dt_frames = max(1, f_num - prev_frame_num)
                dt_sec = dt_frames / fps
                old_x, old_y = prev_positions[pid]
                dist_yd = math.hypot(px_f - old_x, py_f - old_y)
                speed = dist_yd / dt_sec
                if speed > MAX_PLAYER_SPEED_YD_PER_SEC:
                    errors.append(
                        f"frame {f_num}, id={pid}: 비정상 순간이동 감지 "
                        f"({speed:.2f} yd/s > {MAX_PLAYER_SPEED_YD_PER_SEC} yd/s, 이동거리 {dist_yd:.2f} yd)"
                    )

        missing_ids = roster_ids - seen_ids
        extra_ids = seen_ids - roster_ids
        if missing_ids:
            errors.append(f"frame {f_num}: 누락된 선수 ID {sorted(missing_ids)}")
        if extra_ids:
            errors.append(f"frame {f_num}: 로스터에 없는 선수 ID {sorted(extra_ids)}")

        prev_frame_num = f_num
        prev_positions = curr_positions

    # 4. events 프레임 범위 검사
    events = data["events"]
    for ev_key in ("snap_frame", "release_frame", "catch_frame", "end_frame"):
        ev_val = events.get(ev_key)
        if ev_val is not None and ev_val not in frame_numbers:
            errors.append(f"events.{ev_key}={ev_val}가 frames 목록에 존재하지 않습니다.")

    # 5. 01_play_brief.json 교차 검증 (존재할 경우)
    auto_brief = brief_path or (tracking_path.parent / "01_play_brief.json")
    if auto_brief.exists():
        try:
            brief = json.loads(auto_brief.read_text(encoding="utf-8"))
            ts = brief.get("key_timestamps_sec", {})
            snap_f = events.get("snap_frame", 0)
            rel_f = events.get("release_frame")
            brief_rel = ts.get("release_or_cutback")
            if rel_f is not None and brief_rel is not None:
                tracking_rel_sec = (rel_f - snap_f) / fps
                diff = abs(tracking_rel_sec - float(brief_rel))
                if diff > TIMESTAMP_SYNC_TOLERANCE_SEC:
                    warnings.append(
                        f"릴리스 타임 불일치 경고: tracking={tracking_rel_sec:.2f}s vs brief={brief_rel}s "
                        f"(차이 {diff:.2f}s > {TIMESTAMP_SYNC_TOLERANCE_SEC}s)"
                    )
        except Exception as exc:
            warnings.append(f"01_play_brief.json 교차 검증 중 경고: {exc}")

    return errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate 02_tracking.json for NFL 3D Shorts pipeline.")
    parser.add_argument("tracking_json", type=Path, help="검사할 02_tracking.json 경로")
    parser.add_argument("--brief", type=Path, default=None, help="교차 검증할 01_play_brief.json 경로 (선택)")
    args = parser.parse_args()

    errors, warnings = validate_tracking(args.tracking_json, args.brief)

    for w in warnings:
        print(f"[WARN] {w}")

    if errors:
        print(f"\n[FAIL] {len(errors)}개의 오류가 발견되었습니다 ({args.tracking_json}):")
        for err in errors[:30]:
            print(f"  - {err}")
        if len(errors) > 30:
            print(f"  ... 외 {len(errors) - 30}개 오류 생략")
        return 1

    print(f"[PASS] {args.tracking_json} 무결성 검증 통과!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
