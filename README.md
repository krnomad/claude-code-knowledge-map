# Claude Code 지식 지도

Claude Code 한국어 공식 문서 11개를 Scrapling으로 수집하고, 다섯 개의 큰 개념으로
재구성한 탐색형 학습 지도입니다.

## 범위

- 핵심 개념 5개 문서
- Claude Code 사용하기 6개 문서
- 원문 HTML과 공식 Markdown을 함께 수집
- 진행률, 로그인, 학습 상태 저장 기능 없음

정확한 문서 목록은 `config/documents.yaml`, 개념 구조는 `content/concepts.yaml`에 있습니다.

## 전체 갱신

```bash
./scripts/refresh.sh
```

이 명령은 의존성 동기화, Python 테스트와 정적 검사, 11개 문서 재수집과 검증,
프론트엔드 데이터 생성, UI 테스트와 프로덕션 빌드를 순서대로 수행합니다. 수집이
완전하지 않으면 기존 정상 코퍼스를 보존하고 실패로 종료합니다.

## 로컬 및 Tailscale 제공

먼저 프로덕션 빌드를 만든 뒤 모든 네트워크 인터페이스에 서버를 엽니다.

```bash
npm run build --prefix web
uv run python scripts/serve_site.py --root web/dist --host 0.0.0.0 --port 4174
```

상태 확인:

```bash
curl http://127.0.0.1:4174/healthz
```

같은 Tailnet의 기기에서는 이 Mac의 Tailscale IP 또는 MagicDNS 이름과 `4174` 포트로
접속합니다. 서버는 SPA 하위 경로를 `index.html`로 돌려주며 모든 응답에
`Cache-Control: no-store`를 사용합니다.

## GitHub Pages

`main` 브랜치에 푸시하면 `.github/workflows/pages.yml`이 UI 테스트와 빌드를 실행하고
GitHub Pages에 배포합니다. 프로젝트 사이트 하위 경로에서도 자산과
`data/concept-map.json`을 찾도록 저장소 이름 기반 경로를 빌드 시 주입합니다.

## 데이터 구조

- `data/raw/`: 수집한 HTML과 공식 Markdown 원본, Git에서 제외
- `data/normalized/`: 정규화된 문서별 Markdown/JSON과 통합 코퍼스
- `data/crawl-report.json`: 요청 범위와 성공 여부
- `web/public/data/concept-map.json`: UI가 읽는 생성 데이터
