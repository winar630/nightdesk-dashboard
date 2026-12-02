# nightdesk-dashboard — Night Desk 공개 전광판

GitHub Pages 정적 페이지. 빌드·테스트·린트 없음. `index.html`이 `data/status.json`을 1분마다 다시 읽는다.
`data/status.json`은 `nightdesk-exec`가 덮어쓴다 — **여기서 손으로 고치지 않는다.**

## 확인
- 로컬 보기: `python3 -m http.server 8000` → `http://localhost:8000`
- JSON 유효성: `python3 -c "import json;json.load(open('data/status.json'))"`

## 폴더 맵
| 경로 | 내용 |
|---|---|
| `index.html` | CSS(8–335줄) · 본문(337–423줄) · 스크립트(424–917줄) 한 파일 |
| `data/status.json` | 실행기 출력(≈228KB, 대부분 `holdings`) |
| `assets/desk-logo.png` | 로고 원본 |

## 함정: index.html의 초장문 3줄 (전체 340KB 중 ≈258KB)
- 51줄·163줄: 로고 base64가 CSS에 **두 번** 박혀 있다(각 ≈50KB).
- 425줄: `const EMBED = {…}` 샘플 데이터(≈157KB).
- 줄 번호는 수정하면 밀린다. 먼저 `awk 'length>2000{print NR}' index.html`로 긴 줄 위치를 확인한다.
- 이 세 줄은 절대 읽지 않는다. 읽을 때는 `grep -n` 후 그 범위만, offset/limit으로 나눠 읽는다.

## 규칙
- 공개 저장소: 보유 수량·주문 번호·계좌 정보는 표시하지 않는다.
- Screen & Debate에는 사용자가 승인한 종목(승인 주문안 + 대기 주문)만.
- 손절선 이름: 본절가·잠금가·익절가·'-2%가'·손절가. 본절가·잠금가·익절가는 연한 녹색.
- 표시 한도 값은 실행기 `ndx/config.py`와 같아야 한다.

## 컨텍스트 절약
- 함수 찾기: `grep -n "^function \|^async function " index.html` → 해당 범위만 읽기.
- `status.json`은 통째로 읽지 말고 키만: `python3 -c "import json;d=json.load(open('data/status.json'));print(list(d))"`.
- 세션당 작업 하나, 주제가 바뀌면 `/clear`. 화면 문구·색 수정은 Haiku/Sonnet으로 충분.
