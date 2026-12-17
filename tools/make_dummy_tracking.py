#!/usr/bin/env python3
"""
tools/make_dummy_tracking.py
Unity 재생기 테스트용 더미 02_tracking.json 생성기. 실측 데이터가 아니다.
(QB 외 등번호는 임의 값, 신장은 CONTEXT.md 3장의 포지션별 기본값)

사용법:
    python tools/make_dummy_tracking.py episodes/<episode_id>
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

FPS = 30
KEY_TIMES = (0.0, 1.0, 2.0, 2.5, 4.0, 5.0)
SNAP_TO_QB_SEC = 0.35
GRAVITY_YD = 9.81 / 0.9144
HOLD_Z, RELEASE_Z, CATCH_Z = 1.4, 2.0, 1.5
QB_ID, CENTER_ID, TARGET_ID = 1, 5, 10
HEIGHTS = {"OL": 1.96, "DL": 1.96, "QB": 1.91, "TE": 1.91, "WR": 1.88, "LB": 1.88, "RB": 1.80, "DB": 1.80}

# (id, team, position, jersey, KEY_TIMES 시점별 (x, y) 야드). LOS = 60, 공격 방향 = +x.
# 공격 방향(+x)을 볼 때 높은 y(상단 사이드라인)가 QB의 왼쪽이다.
PLAYERS = [
    (1, "OFF", "QB", 15, [(55, 26.65), (52.5, 26.65), (51, 26.3), (50, 25.3), (49.5, 25), (49.5, 25)]),
    (2, "OFF", "RB", 20, [(55, 24.5), (55.5, 19.8), (59, 13.8), (60.5, 11.3), (62.5, 7.8), (63.5, 7.3)]),
    (3, "OFF", "OL", 70, [(59, 29.65), (57.5, 29.1), (56.3, 28.3), (55.8, 28), (55.2, 27.7), (55, 27.6)]),
    (4, "OFF", "OL", 64, [(59, 28.15), (57.5, 27.5), (57, 26.9), (56.8, 26.7), (56.2, 26.4), (56, 26.3)]),
    (5, "OFF", "OL", 52, [(59.4, 26.65), (57.6, 26.1), (57, 25.4), (56.8, 25.3), (56.2, 25.1), (56, 25)]),
    (6, "OFF", "OL", 65, [(59, 25.15), (57.5, 24.5), (57, 23.9), (56.8, 23.8), (56.2, 23.7), (56, 23.7)]),
    (7, "OFF", "OL", 74, [(59, 23.65), (57.3, 22.8), (56.4, 22.1), (56, 22.1), (55.5, 22.1), (55.3, 22.1)]),
    (8, "OFF", "TE", 87, [(59, 21.8), (57.8, 21), (57, 20.3), (56.7, 20.3), (56.3, 20.3), (56.2, 20.3)]),
    (9, "OFF", "WR", 11, [(59.5, 45.3), (66, 45.3), (73.5, 44.3), (77.5, 42.8), (89, 37.3), (95, 34.3)]),
    (10, "OFF", "WR", 80, [(59, 17.3), (65, 17.3), (71, 19.3), (73.5, 21.8), (78, 32.3), (84.5, 37.8)]),
    (11, "OFF", "WR", 17, [(59.5, 7.3), (66, 7.3), (73.5, 8.3), (77.5, 9.8), (89, 15.3), (95, 18.3)]),
    (12, "DEF", "DL", 91, [(61, 30.5), (58.8, 29.1), (57.4, 28.3), (57, 28.1), (56.4, 27.8), (56.2, 27.7)]),
    (13, "DEF", "DL", 99, [(61, 27.7), (58.8, 26.9), (58.2, 26.3), (58, 26.1), (57.4, 25.8), (57.2, 25.7)]),
    (14, "DEF", "DL", 95, [(61, 24.9), (58.8, 24.6), (58.2, 24.3), (58, 24.2), (57.4, 24.1), (57.2, 24.1)]),
    (15, "DEF", "DL", 90, [(61, 22.1), (58.8, 21.9), (57.8, 21.3), (57.4, 21.3), (56.8, 21.3), (56.6, 21.3)]),
    (16, "DEF", "LB", 54, [(65, 28.3), (65.5, 27.8), (68, 27.3), (69.5, 27.5), (73, 30.8), (80, 36.3)]),
    (17, "DEF", "LB", 50, [(65, 23.8), (66, 23.8), (69, 22.3), (70.5, 23.3), (74.5, 28.3), (81, 35.3)]),
    (18, "DEF", "DB", 21, [(66, 44.8), (69, 44.8), (75.5, 43.8), (79.5, 42.3), (90, 37.3), (96, 34.3)]),
    (19, "DEF", "DB", 24, [(66, 7.8), (69, 7.8), (75.5, 8.8), (79.5, 10.3), (90, 15.3), (96, 18.3)]),
    (20, "DEF", "DB", 23, [(62, 34.3), (60.5, 32.8), (55.5, 30.3), (53.5, 27.8), (50.8, 26.1), (50.6, 25.9)]),
    (21, "DEF", "DB", 31, [(75, 26.3), (77, 26.3), (80, 25.3), (81.5, 25.3), (84, 29.3), (86.5, 34.8)]),
    (22, "DEF", "DB", 33, [(66, 18.3), (66, 17.3), (64.5, 13.3), (64, 11.8), (64, 9.3), (66, 10.3)]),
]


def lerp(a: float, b: float, u: float) -> float:
    return a + (b - a) * u


def path(keys: list[tuple[float, float]], frame_count: int) -> list[tuple[float, float]]:
    """키프레임 선형 보간 후 ±0.2초 이동 평균으로 급격한 방향 전환을 완화한다."""
    raw = []
    for f in range(frame_count):
        t = f / FPS
        i = max(k for k in range(len(KEY_TIMES) - 1) if KEY_TIMES[k] <= t)
        u = (t - KEY_TIMES[i]) / (KEY_TIMES[i + 1] - KEY_TIMES[i])
        raw.append((lerp(keys[i][0], keys[i + 1][0], u), lerp(keys[i][1], keys[i + 1][1], u)))
    out = []
    for f in range(frame_count):
        win = [raw[min(max(g, 0), frame_count - 1)] for g in range(f - 6, f + 7)]
        out.append((sum(p[0] for p in win) / 13, sum(p[1] for p in win) / 13))
    return out


def main(episode_dir: Path) -> None:
    brief = json.loads((episode_dir / "01_play_brief.json").read_text(encoding="utf-8"))
    ts, matchup = brief["key_timestamps_sec"], brief["matchup"]
    release, catch = round(ts["release_or_cutback"] * FPS), round(ts["catch_or_end"] * FPS)
    end = round(KEY_TIMES[-1] * FPS)
    paths = {p[0]: path(p[4], end + 1) for p in PLAYERS}

    def ball(f: int) -> tuple[float, float, float, int | None]:
        t = f / FPS
        if t < SNAP_TO_QB_SEC:
            u, (cx, cy), (qx, qy) = t / SNAP_TO_QB_SEC, paths[CENTER_ID][0], paths[QB_ID][f]
            return lerp(cx + 0.4, qx + 0.4, u), lerp(cy, qy, u), lerp(0.2, HOLD_Z, u), None
        if f < release:
            x, y = paths[QB_ID][f]
            return x + 0.4, y, HOLD_Z, QB_ID
        if f < catch:
            (x0, y0), (x1, y1) = paths[QB_ID][release], paths[TARGET_ID][catch]
            hang, s = (catch - release) / FPS, (f - release) / FPS
            vz = (CATCH_Z - RELEASE_Z + 0.5 * GRAVITY_YD * hang**2) / hang
            return (
                lerp(x0 + 0.4, x1, s / hang),
                lerp(y0, y1, s / hang),
                RELEASE_Z + vz * s - 0.5 * GRAVITY_YD * s**2,
                None,
            )
        x, y = paths[TARGET_ID][f]
        return x, y, CATCH_Z, TARGET_ID

    frames = []
    for f in range(end + 1):
        bx, by, bz, carrier = ball(f)
        frames.append({
            "frame": f,
            "time_sec": round(f / FPS, 4),
            "ball": {"x": round(bx, 3), "y": round(by, 3), "z": round(bz, 3), "carrier_id": carrier},
            "players": [{"id": i, "x": round(p[f][0], 3), "y": round(p[f][1], 3)} for i, p in paths.items()],
        })

    roster = [
        {"id": i, "team": team, "position": pos, "jersey": num, "height_m": HEIGHTS[pos]}
        for i, team, pos, num, _ in PLAYERS
    ]
    qb = brief["pov_hook_angle"]["primary_pov_player"]
    roster[0].update(jersey=qb["jersey"], name=qb["name"], height_m=qb["height_m"])

    data = {
        "episode_id": brief["episode_id"],
        "fps": FPS,
        "play_type": brief["play_type"],
        "teams": {
            "offense": {"abbr": matchup["offense_abbr"], "primary_color_hex": "#E31837"},
            "defense": {"abbr": matchup["defense_abbr"], "primary_color_hex": "#003594"},
        },
        "roster": roster,
        "events": {"snap_frame": 0, "release_frame": release, "catch_frame": catch, "end_frame": end},
        "frames": frames,
    }
    out = episode_dir / "02_tracking.json"
    out.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
    print(f"wrote {out} ({len(frames)} frames)")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
