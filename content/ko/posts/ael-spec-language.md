---
title: "AEL, 구현 코드를 한 줄도 보지 않는 개발의 시작일까?"
date: 2026-12-13T11:00:00+09:00
draft: false
toc: false
images:
  - /posts/images/ael-spec-language-cover.png
tags:
  - ael
  - sdd
  - codd
  - agentic-dev
  - harness-engineering
---

> 권한 테스트에서 GET 한 번을 뺀 PR이 CI를 통과했다고 하자. 그 GET이 어떤 결함을 잡기 위해 들어갔는지, 다음 에이전트는 어디서 찾아야 할까?

{{< figure src="/posts/images/Dohyun.png" title="정도현 - 로보코 수석 컨설턴트" style=".author-image" >}}

---

## TL;DR

- AEL은 설계 결정과 기각한 대안을 자연어로 기록하고, 그 결정이 적용되는 컴포넌트와 소스 파일을 연결한다. 에이전트가 편집할 파일에서 어떤 판단 근거까지 찾아갈 수 있는지는 명세에 기록한 관계에 달려 있다.
- 같은 명세를 편집 전에는 `ael contract`로 조회하고 편집 후에는 `ael check`로 검사한다. 금지된 정적 의존성은 직접 검출할 수 있지만, 동작에 관한 불변 조건은 별도의 검증 수단이 필요하다.
- RealWorld 권한 테스트에서 본문 재조회를 삭제했을 때와 주석만 추가했을 때 AEL은 같은 오류를 냈다. 재조회 삭제로 어떤 결함을 놓치게 되는지는 모의 서버에 Hurl 테스트를 실행해 확인했다.
- TLC는 모델에서 반례를 찾고, Hurl은 서버에서 그 동작을 재현한다. AEL에 모델과 검사 설정, 테스트를 같은 불변 조건으로 묶어 두면 셋 중 무엇이 바뀌었는지 추적할 수 있다.

---

![사람과 로봇이 설계도와 조립한 다리를 비교하며 잘못 놓인 빨간 블록을 찾는 모습](/posts/images/ael-spec-language-cover.png)

## 1. 테스트가 통과해도 사라지는 정보

[앞 글의 RealWorld 실험](/posts/pstack-formal-verification/)에서 수정 요청에 403을 반환하면서 저장된 본문을 바꾸도록 설정한 모의 서버가 공식 Hurl 권한 테스트를 통과했다. 수정 거부 이후 테스트가 다시 조회한 대상은 댓글이었다. 테스트 사본에 작성자 권한으로 글을 다시 읽고 원문과 비교하는 단계를 추가하자 비로소 결함이 드러났다.

이제 테스트 최적화를 맡은 에이전트가 수정 거부 직후에 추가한 본문 재조회 GET을 제거하는 PR을 올렸다고 가정하자. 정상 서버를 대상으로 실행한 결과만 보면 변경 전후 모두 통과한다. 요청은 한 번 줄었다. 이 PR을 기각할 근거는 **재조회가 없으면 403을 반환하면서 본문을 바꾸는 결함을 놓친다는 실험 결과**에 있다.

이 정도라면 테스트 옆에 주석 한 줄을 남기고 모의 서버를 CI에 넣는 것으로 충분할 수 있다. 내가 관심을 갖는 지점은 같은 판단이 여러 파일에 걸쳐 있을 때다. 권한 정책은 도메인 코드에, 거부 시의 응답은 API 명세에, 상태 변경 여부를 확인하는 절차는 별도 Hurl 파일에 있다. 셋 중 어디서 작업을 시작하든 관련 결정을 찾을 수 있게 하려면 그 관계를 어디에 기록할 것인가.

[AEL(Agentic Engineering Language)](https://ael.sh/)은 이 관계를 저장소 안에 명시하는 설계 명세 언어다. 내가 주목한 기능은 **설계할 때는 결정에서 구현으로 연결하고, 에이전트가 편집할 때는 구현에서 결정으로 거슬러 올라갈 수 있다는 점**이다.

## 2. 반례에서 명세로 옮길 것

앞 글에서는 Hurl 테스트의 관찰 범위를 TLA+로 모델링하고 pstack의 `/statechart`를 통해 TLC가 찾은 반례를 확인했다. 모델에서 발견한 실행 경로를 모의 서버에 재현한 덕분에 다음 세 가지를 구분할 수 있었다.

| 구분 | RealWorld 사례에서 남길 내용 |
|---|---|
| 불변 조건 | 권한 없는 수정 요청은 대상 글의 본문을 변경하지 않는다. |
| 반례 | 서버가 403을 반환해도 본문은 바뀔 수 있다. 응답 코드만 검사하면 두 동작을 구별할 수 없다. |
| 검증 방법 | 작성자 권한으로 같은 글을 다시 조회해 요청 전의 본문과 비교한다. |

이 구분은 동시 쓰기가 있는 환경에서 중요해진다. 예를 들어 거부된 요청과 재조회 사이에 작성자가 정상적으로 본문을 바꾸면 비교는 실패한다. 권한 검사가 올바르게 동작해도 마찬가지다. **본문의 전후 값이 같아야 한다는 판정은 해당 글에 대한 다른 쓰기를 배제할 때 의미가 있다.** 재조회가 지연된 복제본을 읽는다면 반대로 결함을 놓칠 수도 있다.

명세의 범위를 데이터베이스 전체로 넓혀도 문제가 생긴다. 같은 트랜잭션에서 거부 이력을 감사 로그에 남기기로 했다면 본문은 보존하되 로그는 추가해야 한다. 프로토타입을 에이전트에게 맡겨도 나는 실행 결과와 반례를 보면서 어떤 상태를 보호할지, 어떤 부수 효과를 허용할지 계속 조정하게 된다. 이때 발견한 전제까지 기록해야 다음 에이전트가 검증 방법을 다른 환경에 그대로 이식하는 실수를 줄일 수 있다.

## 3. 파일에서 설계 결정까지

AEL은 `.ael/` 아래에 KCL로 명세를 작성하고 코드와 함께 버전 관리한다. 아키텍처 결정 기록(ADR)을 써 온 팀이라면 `Decision`의 구성이 익숙할 것이다. 결정 내용은 `statement`, 판단 근거는 `rationale`, 기각한 대안과 이유는 `rejected_alternatives`에 자연어로 남긴다. 이 결정이 관할하는 컴포넌트는 `governs`에서 식별자로 참조한다.

이렇게 자연어로 서술한 판단과 타입이 있는 참조를 함께 쓴다. 에이전트가 “이 설계 결정이 어느 컴포넌트에 적용되는가”를 알아내기 위해 매번 ADR 전체에서 문맥을 추론할 필요가 줄어든다. AEL은 이 관계를 표현하기 위해 네 영역에 걸쳐 13종의 핵심 엔티티를 제공한다.[^1]

| 영역 | 엔티티 | 무엇을 기록하나 |
|---|---|---|
| 의도 | `Requirement`, `Constraint`, `Invariant`, `Measure` | 요구사항, 외부 제약, 항상 지켜야 할 조건, 측정 가능한 한계 |
| 아키텍처 | `Component`, `Interface`, `State` | 구성 요소의 경계, 외부에 제공하는 기능, 상태를 관리하는 주체 |
| 동작 | `Operation`, `Flow`, `Config` | 개별 작업, 작업의 흐름, 동작을 바꾸는 설정 |
| 설계 판단 | `Decision`, `Tradeoff`, `Assumption` | 선택의 근거, 선택에 따른 득실, 판단의 전제 |

### Redis 예제의 의존성 경계

AEL 프로젝트의 [Redis 예제](https://ael.sh/w/redis)에서는 네트워킹 계층이 이벤트 루프에 콜백을 등록하고 반대 방향의 의존성을 금지한다. 아래는 공식 명세의 일부다.[^2]

```kcl
ael.Component("event_loop") {
    title = "AE event loop"
    statement = "Portable epoll/kqueue/select reactor driving all file and timer events."
    forbids = [
        ael.Forbid(ref.component("networking")) { per = [ref.decision("threaded_io_not_execution")] }
    ]
}

impl.Bind(ref.component("event_loop")) { owns = [impl.glob("src/ae*")] }
impl.Bind(ref.component("networking")) { owns = [impl.glob("src/networking.c"), impl.glob("src/connection.*")] }
```

여기서 눈여겨볼 부분은 `per`다. 의존 방향은 `forbids`만으로도 표현할 수 있다. `per`를 통해 이 규칙을 특정 설계 결정에 연결하면 에이전트가 규칙을 재검토할 때 어떤 전제부터 확인할지 알 수 있다.

공식 예제에서 `ael contract src/ae.c`가 보여 주는 정보를 참조 순서로 정리하면 다음과 같다.

```text
src/ae.c
  → component.event_loop          (owns: src/ae*)
  → forbids component.networking
  → per decision.threaded_io_not_execution
```

결정 본문을 따라가면 병렬화의 범위가 나온다. 소켓 I/O는 여러 스레드에 분산하되 명령 실행은 메인 루프에 남겨 잠금 없이 원자성을 유지한다. 스레드마다 이벤트 루프를 두는 대안은 스레드 간 명령 전달과 클라이언트 목록 잠금이 필요해 기각했다.

이 맥락은 특히 **기존 결정을 뒤집는 변경**에서 유용하다. 에이전트가 스레드별 이벤트 루프를 제안한다면 명령 전달 비용과 공유 상태의 동기화를 이번에는 어떻게 처리할지부터 검토할 수 있다. 설계 당시의 논의를 재구성하는 데 드는 수고가 줄어든다.

### 같은 명세를 편집 후에 사용하는 법

공식 예제에서 `src/ae.c`가 `#include "connection.h"`를 추가하면 `ael check`는 `arch/forbidden-dep`를 보고하고 종료 코드 1을 반환한다. 소스에서 추출한 정적 의존성의 양 끝을 `impl.Bind`의 파일 패턴으로 해석하면 `event_loop → networking`이 된다. 이 방향은 명세에서 금지했다. 판정에 LLM 호출은 없고, 오류 메시지에는 연결된 결정의 근거와 기각한 대안도 나온다.

여기서 검출한 것은 금지된 헤더 참조다. 이 검사를 통과해도 런타임에 명령이 어느 스레드에서 실행되는지, 원자성이 유지되는지는 알 수 없다. **설계 결정에서 정적으로 검사할 수 있는 부분을 어디까지 뽑아냈는지**가 검사 결과의 의미를 결정한다.

## 4. RealWorld의 권한 사양을 AEL로 옮겨 보니

[RealWorld 오류 처리 사양](https://github.com/realworld-apps/realworld/blob/4248dbe042138a357578c15a655a38c12abba353/docs/src/content/docs/specifications/backend/error-handling.md#L37)에서 403을 설명한 문장을 우리말로 옮기면 다음과 같다.

> 요청 자체는 유효할 수 있지만 사용자에게 해당 작업을 수행할 권한이 없으면 403을 반환한다.

게시글 수정에 한정해 이 문장을 AEL로 옮기면 `Requirement` 하나로 충분하다. 그런데 이 요구사항만 만족시키는 구현 중에는 앞 글의 모의 서버도 포함된다. **거부된 요청이 저장된 본문에 어떤 영향을 미쳐도 되는지**는 이 문장만으로 판정할 수 없다.

그래서 원문에서 가져온 요구와 실험을 통해 추가한 판단을 분리했다.

| 근거 | AEL에 기록한 내용 | 역할 |
|---|---|---|
| RealWorld의 403 사양 | `Requirement` · 수정 권한이 없으면 403을 반환한다. | 관찰할 HTTP 응답 |
| ‘수정 거부’에 대한 내 해석 | `Invariant` · 거부된 수정 요청은 본문을 바꾸지 않는다. | 보호할 상태 |
| 앞 글에서 재현한 반례 | `Decision` · 403만 확인하는 방안을 기각하고 작성자가 본문을 다시 읽는다. | 검증 방법과 선택 근거 |
| 실험용 저장소의 구성 | `Component`와 `impl.Bind` · 게시글 API에 책임을 부여하고 불변 조건에 Hurl 파일을 연결한다. | 구현을 담당하는 영역과 검증 수단 |

### 실행한 명세 전문

빈 Git 저장소에서 [AEL 0.2.0](https://github.com/0xff-ai/ael/releases/tag/v0.2.0)의 `ael init`을 실행하고 아래 내용을 `.ael/system.k`로 저장했다. [공식 Hurl 권한 테스트](https://github.com/realworld-apps/realworld/blob/4248dbe042138a357578c15a655a38c12abba353/specs/api/hurl/errors_authorization.hurl#L49-L62)를 `tests/authorization.hurl`로 복사한 뒤, 수정 거부 직후 작성자 토큰으로 GET을 보내 `$.article.body`가 원래 값인 `"test"`인지 확인하는 단계를 추가했다.

```kcl
import ael
import ael.ref
import ael.impl

ael.Requirement("reject_unauthorized_update") {
    title = "게시글 수정 권한"
    statement = "수정 권한이 없는 사용자의 요청에 403을 반환한다."
}

ael.Invariant("body_preserved") {
    title = "본문 보존"
    statement = "권한 없는 수정 요청은 게시글 본문을 변경하지 않는다."
    category = "security"
    scope = [ref.component("articles")]
}

ael.Component("articles") {
    title = "게시글 API"
    statement = "게시글 조회와 수정을 담당한다."
    satisfies = [ref.requirement("reject_unauthorized_update")]
    preserves = [ref.invariant("body_preserved")]
}

ael.Decision("read_after_denial") {
    title = "수정 거부 후 본문 재조회"
    statement = "작성자 권한으로 본문을 다시 읽어 원문과 비교한다."
    rationale = "403을 반환하면서 본문을 바꾸는 모의 서버가 기존 테스트를 통과했다."
    rejected_alternatives = {
        status_only = "응답 코드만으로는 본문 변경을 검출할 수 없다."
    }
    governs = [ref.component("articles")]
}

impl.Bind(ref.invariant("body_preserved")) {
    verified_by = [impl.file("tests/authorization.hurl")]
}
```

`articles`가 `satisfies`로 연결한 요구사항과 `preserves`로 연결한 불변 조건을 구분했다. 검증 방법을 바꿀 때는 `Decision`과 테스트를 검토하면 된다. 이때 본문 보존이라는 조건까지 바꿀 이유는 없다.

### 테스트 파일에서 어디까지 역추적할 수 있나

`ael lock`으로 기준 해시를 기록하고 명세와 테스트를 커밋했다. `ael check --strict`는 엔티티 4개에 오류 0건, 경고 0건으로 통과했다. 이 저장소에는 API 구현체가 없다. 여기서 통과한 검사는 명세와 테스트 파일의 연결까지다.

에이전트가 테스트 최적화를 맡았다고 보고 편집 전에 계약을 조회했다. 다음은 실제 출력이다.

```text
$ ael contract tests/authorization.hurl
# Edit contract: tests/authorization.hurl

unowned | other | boundaries not enforced
> No component owns this file.
> This file is excluded from production indexing.

## Verify after editing
- `tests/authorization.hurl` — invariant.body_preserved
```

Redis 예제와 달리 여기에는 결정 이름이 나오지 않는다. 이 파일은 `verified_by`로만 연결했고 어느 컴포넌트에도 소유권을 지정하지 않았다. **테스트가 무엇을 검증하는지와 그 테스트를 왜 그렇게 작성했는지는 서로 다른 경로로 찾게 된다.**

이 예제에서 에이전트는 `body_preserved`의 `scope`를 따라 `articles`를 찾고, 이 컴포넌트를 `governs`로 참조하는 `read_after_denial`을 읽어야 재조회를 넣은 이유까지 알 수 있다. 한 컴포넌트에 결정이 수십 개라면 이 경로만으로는 후보가 충분히 좁혀지지 않는다. 실제 도입을 검토한다면 자주 수정하는 파일에서 출발해 필요한 판단 근거까지 찾아가는 과정을 먼저 시험해 보겠다.

### AEL과 Hurl이 각각 검출한 것

기준 해시를 유지한 채 Hurl 파일만 바꿔 가며 `ael check`를 실행했다. 각 변경은 기준 파일에서 독립적으로 시작했다.[^3]

| Hurl 파일 | AEL 결과 | 종료 코드 |
|---|---|---|
| 본문 재조회를 추가한 기준 파일 | 통과 | 0 |
| 재조회와 비교를 삭제해 공식 테스트로 복원 | `drift/verifier-modified` | 1 |
| 기준 파일 끝에 주석 한 줄만 추가 | `drift/verifier-modified` | 1 |

이번에는 Hurl 8.0.1로 두 버전의 테스트를 직접 실행했다. 로컬 모의 서버에서 권한 없는 PUT에 403을 반환하도록 하고, 저장된 본문을 바꿀지 여부만 전환했다.

| 테스트 | 403과 원문 보존 | 403과 본문 변경 |
|---|---|---|
| 공식 테스트 | 통과 | 통과 |
| 본문 재조회 추가 | 통과 | 실패 · 기대값 `test`, 실제 값 `hijacked` |

AEL은 파일이 달라진 사실을 두 번 모두 검출했다. 재조회 삭제가 검증 능력을 떨어뜨린다는 근거는 두 번째 표에 있다. AEL 자체는 연결된 테스트를 실행하거나 자연어로 작성한 불변 조건을 증명하지 않는다.[^4]

파일 전체를 잠그면 무관한 주석 변경에도 검토 비용이 든다. 반대로 파일을 그대로 둔 채 CI에서 Hurl 실행을 빼면 해시 비교로는 알아낼 수 없다. 나라면 독립적으로 변경되는 시나리오는 파일을 분리하고, CI에서는 결함을 주입했을 때 **본문 비교에서 실패했는지**까지 확인하겠다. 인증 설정 오류로 실패해도 종료 코드만 보면 구분하기 어렵기 때문이다.

## 5. 형식 검증과 AEL이 서로 보완하는 지점

앞 글에서 pstack의 `/statechart`로 살펴본 TLA+ 모델을 다시 꺼냈다. AEL에 적은 `body_preserved`와 모델의 `BodyUnchanged`는 이름이 비슷하지만 각각 다른 대상을 다룬다.

- **AEL에 기록한 제품 요구**는 권한 없는 수정 요청이 본문을 변경해서는 안 된다는 것이다.
- **TLC로 검사한 테스트의 속성**은 권한 테스트가 끝까지 통과한 모든 경로에서 삭제 직전의 본문이 원문과 같아야 한다는 것이다.

```tla
BodyUnchanged == pc = 6 => ~edited
```

`pc = 6`은 테스트 통과를, `edited`는 거부된 수정이 본문에 반영된 상태를 뜻한다. 모델에는 서버가 403을 보내면서 본문을 바꾸는 전이도 허용했다. 그 경로를 애초에 배제하면 테스트가 이 결함을 놓치는지 확인할 수 없다.

### TLC가 통과하는 두 가지 방법

첫 번째 실험에서는 Hurl에 추가한 GET과 본문 비교를 모델에도 반영했다. 수정 거부 직후인 `pc = 2`에서 글이 존재하고 본문이 그대로일 때만 댓글 작성 단계(`pc = 8`)로 진행한다. 나머지는 테스트 실패(`pc = 7`)로 종료한다.

```tla
ReadBody == pc = 2 /\ pc' = (IF article /\ ~edited THEN 8 ELSE 7)
            /\ UNCHANGED <<article, edited, comment>>
```

두 번째 실험에서는 재조회가 없는 원래 모델을 그대로 두고 TLC 설정 파일의 `INVARIANT` 목록에서 `BodyUnchanged`만 뺐다. TLC 2.19로 실행한 결과다.

| 모델과 검사 설정 | 발견한 고유 상태 수 | 판정 |
|---|---:|---|
| 앞 글의 원래 모델 | 21 | `BodyUnchanged` 위반 |
| 재조회와 본문 비교를 추가한 모델 | 17 | 위반 없음 |
| 원래 모델에서 본문 보존 검사만 제외 | 21 | 위반 없음 |

두 번째 행에서는 본문을 바꾼 경로가 테스트 통과 상태에 도달하지 못한다. 세 번째 행에서는 그 경로가 여전히 열려 있지만 TLC에 해당 속성을 검사하라고 요청하지 않았다. **두 실행 모두 성공한다. CI에 남은 성공 표시만으로는 어느 쪽인지 알 수 없다.**

### 모델과 검사 설정까지 같은 불변 조건에 연결하기

그래서 4절의 `impl.Bind`를 다음과 같이 확장했다. 재조회를 추가한 모델과 세 불변식을 모두 검사하는 설정, 재조회가 포함된 Hurl 파일을 기준으로 `ael lock`을 다시 실행했다.

```kcl
impl.Bind(ref.invariant("body_preserved")) {
    verified_by = [
        impl.file("tests/authorization.hurl"),
        impl.file("formal/Authorization.tla"),
        impl.file("formal/Authorization.cfg")
    ]
}
```

`ael check --strict`는 세 파일을 모두 찾았다. 이후 한 번에 한 파일씩 바꿨다. Hurl에서 재조회를 삭제하거나, TLA+ 모델을 이전 버전으로 되돌리거나, 설정에서 `BodyUnchanged`를 빼는 세 경우 모두 `drift/verifier-modified`가 발생했다. 오류에는 바뀐 파일과 `invariant.body_preserved`가 함께 표시됐다.

이 연결은 다음 에이전트에게 **변경할 때 함께 검토해야 할 범위**를 알려 준다. Hurl에서 GET을 삭제하고 모델에 `ReadBody`를 남겨 두면 TLC는 실제 테스트보다 더 강한 검사를 모델링한 채 계속 통과할 수 있다. AEL은 Hurl 파일의 변경을 감지하지만 어느 요청과 어느 전이가 어긋났는지까지 판정하지는 않는다.

나라면 이 세 파일 중 하나를 바꾸는 PR에서 Hurl 요청과 모델 전이의 대응을 먼저 검토한다. 이어서 TLC로 반례가 남아 있는지 확인하고, Hurl로 정상 서버와 결함을 주입한 서버를 구별하는지 확인한 뒤 잠금 갱신을 승인한다. 여기서도 모델의 범위는 고정된 요청 순서와 격리된 글 한 건이다. 2절에서 다룬 동시 쓰기나 복제 지연까지 검증하려면 모델에 그 동작을 추가해야 한다.

## 6. 명세를 바꾸는 PR에서 검토할 것

기존 저장소에서는 [공식 가이드](https://github.com/0xff-ai/ael#quick-start)에 따라 `ael setup`으로 환경을 준비하고 에이전트가 작성한 초안을 `ael reconcile`로 실제 의존 관계와 Git 이력에 대조할 수 있다. 내가 첫 리뷰에서 가장 경계할 것은 **현재 구현의 우연한 특성을 앞으로도 지켜야 할 제약으로 고정하는 일**이다. 지금까지 두 컴포넌트 사이에 직접 의존성이 없었다는 사실만으로 `forbids`를 추가할 근거는 부족하다.

운영 단계에서는 반대 문제가 생긴다. 구현과 명세를 함께 변경할 권한이 있는 에이전트는 규칙을 완화하거나 잠금 파일을 갱신해 검사를 통과시킬 수 있다. AEL의 로컬 승인도 셸 권한이 있는 에이전트가 직접 할 수 있다.[^5] 나라면 CI에서 기준 브랜치와 비교하고 `.ael/`과 CI 설정 변경에 담당자 승인을 요구하겠다. `ael diff`와 `ael history`를 참고해 변경의 성격에 따라 리뷰 기준을 달리할 수 있다.

- **검증 방법을 교체한다면** 기존 반례를 새 테스트에 재현한다. 재조회가 사라져도 본문 보존이라는 요구는 유지할 수 있다.
- **불변 조건의 범위를 바꾼다면** 어떤 상태 변경을 새로 허용하는지 검토한다. 감사 로그 추가를 허용한다는 이유로 본문 보존까지 완화할 근거는 없다.
- **설계의 전제가 달라졌다면** 그 전제를 공유하는 결정을 다시 살핀다. 읽기 경로를 복제본으로 옮기는 변경은 권한 테스트가 관찰하는 값의 신뢰성에도 영향을 준다.

이 지점에서 [CoDD(Coherence-Driven Development)](https://github.com/yohey-w/codd-dev)가 명세 주도 개발(SDD)을 보완한다고 본다. 명세에 낡은 결정이 남아 있으면 다음 에이전트가 이미 폐기한 제약을 되살릴 수 있다. 구현을 매번 읽지 않고 SDD를 지속하려면 설계 규칙의 위반과 검증 수단의 변경을 기계적으로 감지하고, 변경된 판단 근거를 명세에 반영하는 과정이 필수라고 생각한다.

---

## 7. AEL이 보여 주는 변화

[StrongDM이 공개한 개발 방식](https://factory.strongdm.ai/)처럼 사람이 구현을 직접 리뷰하지 않는다면 설계 판단을 어디에 남기고 무엇을 근거로 변경을 승인할지가 더 중요해진다.

처음의 GET 한 번을 없애는 PR로 돌아가 보자. 내가 기대하는 에이전트는 재조회를 넣은 이유를 찾고, 대체한 검증 방법이 같은 반례를 검출한다는 실행 결과를 PR에 첨부한다. 리뷰어는 그 결과와 함께 새 방법이 전제하는 읽기 일관성과 테스트 격리 조건을 검토한다. AEL은 그 과정에서 어떤 설계 결정과 검증 코드를 함께 봐야 하는지 찾을 수 있게 한다.

프로토타입을 돌려 보고 반례를 찾는 과정에서 얻은 판단이 다음 코드 변경의 입력이 된다. 구현을 에이전트에 맡길수록 사람이 직접 읽고 고치는 대상도 이런 판단과 전제를 담은 명세로 옮겨 갈 수 있다. **설계 맥락을 코드와 함께 관리하고 다음 에이전트의 작업에 연결하는 흐름이 AEL에서 구체적인 모습을 드러냈다. 관심을 가지고 지켜보자.**

---

[^1]: [AEL의 명세 계층과 13개 핵심 엔티티](https://github.com/0xff-ai/ael#spec-layers)
[^2]: [AEL 공식 Redis 예제와 명령 실행 결과](https://github.com/0xff-ai/ael#example). 코드에서 import와 네트워킹 컴포넌트, 설계 결정의 정의는 생략했다.
[^3]: AEL의 [파일 연결 스키마](https://github.com/0xff-ai/ael/blob/main/schema/ael/impl/bind.k)와 [파일 해시 비교 구현](https://github.com/0xff-ai/ael/blob/main/crates/ael-engine/src/drift/lock.rs)의 `verify_verifier_file` 함수.
[^4]: [AEL이 정적으로 검사할 수 있는 범위](https://github.com/0xff-ai/ael#scope-and-limits)
[^5]: [AEL의 명세 변경 승인과 CI 검토 방식](https://github.com/0xff-ai/ael#trust-model)
