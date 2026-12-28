#!/bin/bash
# Shared Claude Code / Codex PostToolUse reminder. Requires jq.
input=$(cat)
paths=$(printf '%s' "$input" | jq -r '[
  (.tool_input.file_path? | strings),
  (if .tool_name == "apply_patch" then
    (.tool_input.command? | strings | split("\n")[]
      | select(test("^\\*\\*\\* ((Add|Update|Delete) File: |Move to: )"))
      | sub("^\\*\\*\\* ((Add|Update|Delete) File: |Move to: )"; ""))
   else empty end)
] | unique[]' 2>/dev/null) || exit 0

rels=()
while IFS= read -r fp; do
  case "$fp" in
    content/ko/*.md) rels+=("${fp#content/ko/}") ;;
    */content/ko/*.md) rels+=("${fp#*/content/ko/}") ;;
  esac
done <<< "$paths"
[ ${#rels[@]} -gt 0 ] || exit 0

printf '%s\n' "${rels[@]}" | jq -Rs '{
  hookSpecificOutput: {
    hookEventName: "PostToolUse",
    additionalContext: ("[i18n] 한국어 콘텐츠 변경: " +
      (split("\n") | map(select(length > 0)) | unique |
        map("content/ko/" + . + " → content/en/" + . + ", content/ja/" + .) | join("; ")) +
      ". 번역 상태를 확인한다. 삭제·이동도 대응 번역과 링크를 확인하되 임의로 삭제하지 않는다. 공통 절차는 .agents/skills/translate-content/SKILL.md에 있다. 원문 작성·수정 작업은 사용자 확인 후 번역하며, 이미 확인된 원문의 직접 번역 요청에는 확인을 반복하지 않는다. 번역 보류·언어 제한 지시가 우선이며, 이미 동기화했다면 추가 작업은 필요 없다.")
  }
}'
