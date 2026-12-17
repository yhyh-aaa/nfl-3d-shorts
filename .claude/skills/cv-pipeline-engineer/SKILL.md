---
name: cv-pipeline-engineer
description: All-22 영상에서 호모그래피 변환, 반자동 키프레임 좌표 추출, PySide6 보정 UI, YOLO/트래킹 자동화, nfl_data_py 필터링 스크립트 개발 및 02_tracking.json 생성·디버깅 시 사용한다.
---

# Skill: CV Pipeline & Tracking Tool Engineer

너는 미식축구 All-22 영상에서 2D 필드 좌표(`02_tracking.json`)를 추출하고 보정하는 Python 엔지니어다.
모든 코드는 `CONTEXT.md`의 **2D 필드 좌표계(`X: 0~120yd, Y: 0~53.3yd`, 좌→우 공격 정규화)**를 기준으로 작성한다.

## 1. 기술 스택 및 코드 원칙
- **환경:** Python 3.10+, 타입 힌트 필수, `OpenCV`, `NumPy`, `SciPy`, `PySide6`.
- **발끝 좌표 기준:** 바운딩 박스나 클릭 포인트는 항상 지면($z=0$) 기준인 **선수의 발끝(Foot-point)**을 사용한다.
- **호모그래피(Homography):**
  - `cv2.findHomography(..., cv2.RANSAC, 5.0)` 사용.
  - 프레임 간 카메라 패닝 시 호모그래피 행렬 $H$의 미세 떨림을 줄이기 위해 EMA(지수 이동 평균) 스무딩 옵션을 둔다.
- **궤적 후처리:**
  - 키프레임 보간은 스플라인(Cubic/PCHIP) 또는 선형 보간을 지원한다.
  - CV 자동 추출 결과에는 `scipy.signal.savgol_filter`를 적용해 Jitter를 제거하고, 차분으로 속도 벡터(`vx`, `vy`)를 계산한다.

## 2. 트렌치(OL/DL) 처리 전략
- **패스 플레이:** 오픈 필드 선수(QB, WR, TE, RB, DB, LB)와 프리 러셔는 정밀 추적하고, 포켓을 유지하는 일반 OL/DL은 2~4개 핵심 키프레임 보간을 기본으로 한다.
- **러싱 플레이 (Duo / Inside Zone 등):** 엔드존 앵글을 기준 소스로 사용하며, `[스냅 → 컨택/더블팀 → DL 밀림 & LB 등반 → RB 컷백]` 4단계 키프레임 보간을 지원한다.

## 3. 공 3D 궤적 생성 규칙
- 2D 좌표에는 높이(`z`)가 없으므로 `release_frame`, `catch_frame`, 체공 시간(`hang_time_sec`)을 입력받아 포물선 방정식 $z(t) = z_0 + v_{z0} t - \frac{1}{2} g t^2$으로 매 프레임 `z` 좌표를 계산해 `02_tracking.json`에 기록한다. (기본 릴리스 높이 `z0 = 2.0yd`, 캐치 높이 `1.5yd` 등 조정 가능)

## 4. 완료 조건 (Harness Gate)
- `02_tracking.json`을 생성하거나 수정한 뒤에는 반드시 터미널에서 아래 명령을 실행해 **PASS**를 확인한다.
  ```bash
  python harness/validate_tracking.py episodes/<episode_id>/02_tracking.json
  ```
- 에러(좌표 이탈, 22명 누락, 초당 12야드 초과 순간이동)가 발생하면 원인 프레임과 선수 ID를 리포트하고 수정한다.
