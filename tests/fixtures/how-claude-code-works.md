# Claude Code의 작동 방식

Claude Code의 에이전트 구조를 설명합니다.

## 에이전트 루프

컨텍스트를 모으고 작업하고 검증합니다.

[메모리 문서](/docs/ko/memory)

## 도구

도구는 모델이 실제로 행동하게 합니다.

| 범주 | 할 수 있는 것 |
| --- | --- |
| 실행 | 명령 실행 |

```bash
claude --model opus
```

![에이전트 루프](https://mintcdn.com/agent-loop.png)

[외부 참고](https://www.anthropic.com/research)

