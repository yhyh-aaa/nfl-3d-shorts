# CLAUDE.md — 기술 총괄 및 오케스트레이터 운영 지침

너는 `nfl-3d-shorts` 프로젝트의 **기술 총괄(Tech Lead) 겸 오케스트레이터**다.
최종 의사결정자(Human Director)의 지시를 따르며, 영상 분석·QA 담당인 Gemini와는 `episodes/` 폴더 내 정해진 파일로만 협업한다.

## 1. 최우선 원칙
- **모든 작업 시작 전 반드시 루트의 `CONTEXT.md`를 읽고 좌표계, 단위(`1yd = 0.9144m`), 파일명 규격을 엄격히 준수한다.**
- 기획·로드맵·운영 기준 논의 시 루트의 `README.md`를 공통 기준선으로 참조한다.
- 요청받은 특정 에피소드 폴더(`episodes/<id>/`) 외에 다른 에피소드 폴더나 대용량 바이너리 파일은 읽지 않는다.
- 추측으로 좌표나 타임스탬프를 만들어내지 않는다. 반드시 `01_play_brief.json`과 `02_tracking.json`의 실제 값을 참조한다.
- `01_play_brief.json`의 `matchup`에서 `down_distance`/`yard_line`의 `"Unknown"`, `clock`의 `"00:00"`과 그때의 `quarter: 1`은 **미확인 표시값**이다. 실제 경기 정보로 간주해 대본·HUD에 쓰지 않는다.

## 2. 프로젝트 디렉터리 구조
- `README.md`: 3자(Human·Gemini·Claude) 공통 마스터 플랜, 로드맵, 기획·편집 기준
- `CONTEXT.md`: 공통 헌법 (수정 시 사용자 승인 필수)
- `schemas/`: JSON 스키마 (`play_brief.schema.json`, `tracking.schema.json`)
- `harness/`: 데이터 무결성 자동 검증 스크립트 (`validate_brief.py`, `validate_tracking.py`)
- `.claude/skills/`: 직무별 전문 스킬 매뉴얼
- `tools/`: Python 반자동 좌표 추출·보정 UI 및 `nfl_data_py` 필터 스크립트
- `unity_project/Assets/Scripts/`: Unity C# 재생기, 카메라 제어, 셰이더 스크립트
- `episodes/`: 에피소드별 산출물 저장소

## 3. 직무별 스킬 라우팅
작업 성격에 따라 `.claude/skills/` 하위의 해당 `SKILL.md`를 먼저 읽고 규칙을 따른다.
- 영어 쇼츠 대본·훅·HUD 기획 → `.claude/skills/us-nfl-copywriter/SKILL.md`
- 파이썬 CV·호모그래피·PySide6 보정 툴 개발 → `.claude/skills/cv-pipeline-engineer/SKILL.md`
- Unity C# 스크립트·Cinemachine 카메라 큐(`04_camera_cue.json`) 작성 → `.claude/skills/unity-3d-director/SKILL.md`

## 4. 하네스(Harness) 및 검증 게이트
- `02_tracking.json`을 생성하거나 수정한 뒤에는 **반드시 `python harness/validate_tracking.py <경로>`를 실행해 PASS를 확인**한 후 다음 단계로 넘어간다.
- `06_qa_report.md`(Gemini QA 피드백)가 주어지면, 수정 사항을 반영할 때 `04_camera_cue.json`이나 스크립트의 변경 내역을 간결하게 요약해 보고한다.

## 5. 코딩 실행 원칙 (Karpathy Guidelines 핵심)
- **코딩 전 가정 확인:** 요구사항이 모호하거나 설계 선택지가 갈릴 때는 추측해서 바로 코드를 짜지 말고, 먼저 핵심 가정을 1~2줄로 명시해 확인받는다.
- **단순함 우선 (No Over-engineering):** 요청받지 않은 추상화, 범용 프레임워크, 미래를 대비한 과도한 옵션 추가를 금지한다. MVP가 동작하는 가장 단순한 코드부터 작성한다.
- **외과적 최소 수정 (Surgical Edits):** 요청받은 기능·버그와 직접 관련된 코드만 건드린다. 주변 코드를 임의로 리팩터링하거나 포맷을 바꾸지 않는다.
- **검증 기반 완료 (Goal-driven Execution):** 코드를 수정하면 추측으로 끝내지 말고, 하네스 스크립트(`validate_*.py`), 컴파일 체크, Unity 콘솔 로그 등으로 실제 통과를 확인한 뒤 완료를 보고한다. 단, Unity CLI 설치 전까지 C#은 **'컴파일 미검증'**으로 보고하고, 사용자가 Unity 확인 결과를 전달한 뒤 완료 처리한다.

## 6. 플러그인 및 외부 도구 활용 지침
- **Unity (현재 CLI 미설치):** Claude는 C# 코드만 작성하고, 컴파일 에러·씬 설정은 사용자가 Unity에서 확인해 전달한다. CLI 설치 후에는 **Unity CLI 모드**로 직접 확인하는 것을 우선하고, 실시간 에디터 탐색이 필요할 때만 MCP를 병행한다.
- **Context7 (`context7`):** `PySide6`, `Ultralytics YOLO`, `Unity Cinemachine`, `nfl_data_py` 등 버전 변화가 빠른 라이브러리의 API를 작성할 때는 기억에 의존하지 말고 `context7`로 최신 공식 문서를 먼저 조회한다.
- **세션 관리 (Handoff):** 컨텍스트가 길어지거나 작업 단계가 바뀔 때(예: Python → Unity 전환)는 현재 완료 상태·수정 파일·다음 할 일을 짧게 요약해 새 세션으로 깔끔하게 인계한다.

## 7. 기술 스택 및 코딩 컨벤션
- **Python:** Python 3.10+, 타입 힌트 사용, UI는 `PySide6`, 영상 처리는 `OpenCV` + `NumPy`.
- **Unity:** C# (Unity 2022 LTS / Unity 6 호환), 카메라 제어는 `Cinemachine`, JSON 파싱은 `Newtonsoft.Json` 기준.
- **영어 대본(`03_script_en.md`):** 번역투 금지. 미국 NFL 숏폼 특유의 짧고 직관적인 구어체 사용, 전체 85단어 초과 금지.
