# Claude Code · Codex 공통 설정

스킬과 작업 규칙은 한 원본을 공유하고, 도구별 설정에는 연결 정보만 둔다.

| 항목 | 공통 원본 | Claude Code | Codex |
|---|---|---|---|
| 작업 규칙 | `AGENTS.md` | `CLAUDE.md`에서 참조 | 직접 읽기 |
| 스킬 4개 | `.agents/skills/` | `.claude/skills/` 상대 심볼릭 링크 | 직접 탐색 |
| 번역 알림 | `.agents/hooks/i18n-sync-reminder.sh` | `.claude/settings.json` | `.codex/hooks.json` |
| 마케팅 리뷰 | `.agents/reviewers/marketing.md` | Agent | `collaboration.spawn_agent` |

스킬: `blog-from-ideation`, `refresh-corporate-pages`, `translate-blog-post`, `translate-content`.
새 스킬은 `.agents/skills/<이름>/SKILL.md`에 작성하고 `.claude/skills/<이름>`에 상대 링크를 추가한다.
Claude의 `blog-from-ideation` 수동 호출 설정은 유지한다. 이 Claude 전용 설정은 Codex에 적용되지 않는다.

## 훅 사용

- 공통 스크립트는 Bash와 `jq`를 사용한다. Claude의 `tool_input.file_path`와 Codex `apply_patch`의 `tool_input.command`를 읽는다.
- 한국어 Markdown의 추가·수정·삭제·이동 경로를 모아 하나의 `PostToolUse.additionalContext` 알림을 반환한다. 번역이나 파일 삭제를 실행하지 않는다.
- Codex는 저장소를 프로젝트로 열어야 한다. 지원되는 로컬 Codex 환경에서 프로젝트 설정과 훅 정의를 신뢰한 뒤 실행된다. 새 세션의 `/hooks`에서 정의를 검토하고 활성 상태를 확인한다. 훅 정의가 바뀌면 다시 검토해야 할 수 있다.
- 훅은 현재 기본 활성화되어 있다. 사용자·관리자 설정에서 비활성화한 경우 이 저장소에서 강제로 재설정하지 않는다. 신뢰 설정도 자동 변경하지 않는다.
- 셸 명령으로 편집한 파일은 이 훅의 감지 대상이 아니다. 훅을 지원하지 않는 실행 환경도 있으므로 `AGENTS.md`의 완료 전 번역 확인은 항상 수행한다.

## 검증

저장소 루트에서 실행한다.

```bash
python3 .agents/hooks/test_i18n_sync_reminder.py
bash -n .agents/hooks/i18n-sync-reminder.sh
git diff --check
```

테스트는 이벤트 입력과 JSON 출력을 검사한다. 실제 Codex·Claude 세션의 자동 훅 실행 여부는 각 도구에서 별도로 확인한다.

공식 참고: [Codex 스킬](https://learn.chatgpt.com/docs/build-skills), [Codex 훅](https://learn.chatgpt.com/docs/hooks).
