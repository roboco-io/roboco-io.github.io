---
title: "Could AEL Let Us Build Software Without Reading a Line of Implementation Code?"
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

> A PR removes one GET from an authorization test, and CI passes. Where can the next agent find out which bug that GET was meant to catch?

{{< figure src="/posts/images/Dohyun.png" title="Dohyun Jung - Principal Consultant, ROBOCO" style=".author-image" >}}

---

## TL;DR

- AEL records design decisions and rejected alternatives in plain language and links them to components and source files. The relationships you specify determine how much of the rationale an agent can recover from the file it plans to edit.
- An agent can query the spec with `ael contract` before editing and run `ael check` against it afterward. AEL detects forbidden static dependencies directly. Behavioral invariants need separate checks.
- AEL reported the same error when I removed the second read from RealWorld’s authorization test and when I simply added a comment. Running Hurl against a mock server showed which defect escaped detection without that read.
- TLC finds a counterexample in the model. Hurl reproduces the behavior on a server. Binding the model, checker configuration, and test to one AEL invariant lets you track which of the three changed.

---

![A developer and a robot compare a bridge with its blueprint and spot a misplaced red block](/posts/images/ael-spec-language-cover.png)

## 1. What a passing test can hide

In [my earlier RealWorld experiment](/en/posts/pstack-formal-verification/), a mock server passed the official Hurl authorization test even though it updated the stored article body while returning 403. After the rejected edit, the test fetched the comments again. The bug surfaced only when I added a step to a copy of the test that fetched the article as its author and compared the body with the original.

Suppose an agent optimizing the test submits a PR that removes the GET immediately after the rejected edit. Against a correctly functioning server, both versions pass. The new one saves a request. I’d reject that PR because **the experiment showed that without the second read, the test misses a server that returns 403 while changing the body**.

A comment beside the test and a mock server in CI might be enough here. What interests me is what happens when one decision spans several files. The authorization policy lives in domain code, the rejection response in the API spec, and the state check in a separate Hurl file. Where do we record those relationships so an agent starting from any of the three can find the decision?

[Agentic Engineering Language (AEL)](https://ael.sh/) is a design specification language that makes those relationships explicit in the repository. What caught my attention was **the ability to link decisions to implementations during design and let an agent follow those links back from the implementation during an edit**.

## 2. What to carry from a counterexample into the spec

In the previous post, I modeled what the Hurl test could observe in TLA+ and used pstack’s `/statechart` to inspect the counterexample TLC found. Reproducing that execution path on a mock server helped me separate three things.

| Category | What to record for RealWorld |
|---|---|
| Invariant | An unauthorized update must leave the target article’s body unchanged. |
| Counterexample | A server can return 403 and still change the body. The status code alone cannot distinguish the two behaviors. |
| Verification method | Fetch the article again as its author and compare its body with the pre-request value. |

That distinction matters with concurrent writes. If the author legitimately edits the article between the rejected request and the second read, the comparison fails even when authorization works correctly. **Comparing the before and after values assumes the test excludes other writes to that article.** Conversely, reading from a lagging replica could hide a defect.

Extending the invariant to the entire database creates another problem. If the same transaction logs the denial, the article body must stay intact while the audit log grows. Even when an agent builds the prototype, I use its behavior and counterexamples to refine which state to protect and which side effects to allow. Recording those assumptions makes it less likely that the next agent will reuse the check in an environment where it no longer holds.

## 3. From a file to a design decision

AEL specs live under `.ael/` as KCL files versioned alongside the code. Teams that use architecture decision records (ADRs) will recognize the structure of a `Decision`. You write the decision in `statement`, the reasoning in `rationale`, and the alternatives you ruled out and why in `rejected_alternatives`, all in plain language. The `governs` field references the affected components by ID.

Combining prose with typed references reduces the need for an agent to infer which components a decision affects from the full text of an ADR. AEL provides 13 core entity types across four areas to express these relationships.[^1]

| Area | Entities | What they capture |
|---|---|---|
| Intent | `Requirement`, `Constraint`, `Invariant`, `Measure` | Requirements, external constraints, invariants, measurable bounds |
| Architecture | `Component`, `Interface`, `State` | Component boundaries, exposed capabilities, state ownership |
| Behavior | `Operation`, `Flow`, `Config` | Individual operations, flows, configuration that changes behavior |
| Reasoning | `Decision`, `Tradeoff`, `Assumption` | Rationale, tradeoffs, assumptions |

### Dependency boundaries in the Redis example

In the AEL project’s [Redis example](https://ael.sh/w/redis), the networking layer registers callbacks with the event loop. The spec forbids dependencies in the reverse direction. Here’s an excerpt.[^2]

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

The interesting part is `per`. The `forbids` field already specifies the prohibited direction. Linking that rule to a decision through `per` tells an agent which assumptions to revisit when reconsidering the rule.

Following the references in the official example, we can summarize the output of `ael contract src/ae.c` as follows.

```text
src/ae.c
  → component.event_loop          (owns: src/ae*)
  → forbids component.networking
  → per decision.threaded_io_not_execution
```

The decision explains where parallelism stops. Socket I/O can run across threads while command execution stays on the main loop to preserve atomicity without locks. The authors ruled out an event loop per thread because that would require handing commands between threads and locking the client list.

This context is especially valuable **when reversing a decision**. If an agent proposes per-thread loops, the review can start with how the new design handles command handoff costs and shared-state synchronization. There’s less of the original debate to reconstruct.

### Using the same spec after an edit

In the official example, adding `#include "connection.h"` to `src/ae.c` makes `ael check` report `arch/forbidden-dep` and exit with code 1. Mapping both ends of the static dependency through the `impl.Bind` file patterns yields `event_loop → networking`, a direction the spec forbids. The check makes no LLM calls. The error includes the rationale and rejected alternatives from the linked decision.

AEL caught a forbidden header reference. Passing this check tells us neither which thread executes a command at runtime nor whether execution is atomic. **What a passing check means depends on how much of the decision we’ve expressed as statically checkable rules.**

## 4. Translating RealWorld’s authorization spec into AEL

The [RealWorld error handling spec](https://github.com/realworld-apps/realworld/blob/4248dbe042138a357578c15a655a38c12abba353/docs/src/content/docs/specifications/backend/error-handling.md#L37) describes 403 this way.

> 403 for Forbidden requests, when a request may be valid but the user doesn't have permissions to perform the action

For article updates, a single `Requirement` captures that sentence. The mock server from my earlier post satisfies it, too. The sentence leaves open **what a rejected request may do to the stored body**.

I separated the original requirement from the decisions I made after the experiment.

| Basis | AEL entry | Role |
|---|---|---|
| RealWorld’s 403 spec | `Requirement` · Return 403 if the user lacks permission to edit. | HTTP response to observe |
| My interpretation of a rejected edit | `Invariant` · A rejected edit leaves the body unchanged. | State to protect |
| Counterexample from the previous post | `Decision` · Rule out checking only for 403 and fetch the body again as the author. | Verification method and rationale |
| Experimental repository layout | `Component` and `impl.Bind` · Assign responsibility to the articles API and bind the Hurl file to the invariant. | Responsible component and verifier |

### The full spec I ran

I ran `ael init` with [AEL 0.2.0](https://github.com/0xff-ai/ael/releases/tag/v0.2.0) in an empty Git repository and saved the following as `.ael/system.k`. I copied the [official Hurl authorization test](https://github.com/realworld-apps/realworld/blob/4248dbe042138a357578c15a655a38c12abba353/specs/api/hurl/errors_authorization.hurl#L49-L62) to `tests/authorization.hurl`. Immediately after the rejected edit, I added a GET using the author’s token and checked that `$.article.body` still held its original value, `"test"`.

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

The `articles` component uses `satisfies` for the requirement and `preserves` for the invariant. Changing the verification method calls for reviewing the `Decision` and the test. The requirement to preserve the body can stay intact.

### How far can we trace a test file back to a decision?

I recorded the baseline hash with `ael lock` and committed the spec and test. `ael check --strict` passed with 4 entities, 0 errors, and 0 warnings. This repository contains no API implementation. The check established that the spec could resolve the test file.

I queried the contract before editing, as an agent optimizing the test might do. Here’s the actual output.

```text
$ ael contract tests/authorization.hurl
# Edit contract: tests/authorization.hurl

unowned | other | boundaries not enforced
> No component owns this file.
> This file is excluded from production indexing.

## Verify after editing
- `tests/authorization.hurl` — invariant.body_preserved
```

Unlike the Redis example, this output gives no decision name. I linked the file only through `verified_by` and assigned it no owning component. **Finding what the test verifies and finding why we wrote it this way take different paths.**

To find the reason for the second read, the agent follows `scope` on `body_preserved` to `articles`, then reads `read_after_denial`, which references that component through `governs`. If dozens of decisions govern one component, this path alone may leave too many candidates. Before adopting AEL, I’d try tracing frequently edited files back to the reasoning I need.

### What AEL and Hurl each detected

I kept the baseline hash fixed and ran `ael check` after changing only the Hurl file. Each trial started from the same baseline file.[^3]

| Hurl file | AEL result | Exit code |
|---|---|---|
| Baseline with the second read | Pass | 0 |
| Restored the official test by removing the second read and comparison | `drift/verifier-modified` | 1 |
| Appended one comment to the baseline | `drift/verifier-modified` | 1 |

I then ran both test versions with Hurl 8.0.1. The local mock server always returned 403 for unauthorized PUTs. I toggled only whether it changed the stored body.

| Test | 403, body preserved | 403, body changed |
|---|---|---|
| Official test | Pass | Pass |
| With the second read | Pass | Fail · expected `test`, got `hijacked` |

AEL detected both file changes. The second table shows why removing the read weakened the test. AEL itself neither executes bound tests nor proves invariants written in prose.[^4]

Locking the whole file means even an unrelated comment costs review time. Conversely, removing the Hurl step from CI while leaving the file untouched escapes a hash check. I’d split independently evolving scenarios into separate files. In CI, I’d also check that injecting the fault **causes the body comparison to fail**. An authentication misconfiguration could produce a failure that looks the same from the exit code alone.

## 5. How formal verification and AEL complement each other

I revisited the TLA+ model I explored with pstack’s `/statechart` in the previous post. The AEL invariant `body_preserved` and the model’s `BodyUnchanged` have similar names but describe properties of different things.

- **The product requirement recorded in AEL** says an unauthorized update must leave the article body unchanged.
- **The property of the test checked by TLC** says that on every path where the authorization test passes, the body immediately before cleanup must equal the original.

```tla
BodyUnchanged == pc = 6 => ~edited
```

`pc = 6` means the test passed. `edited` means the rejected edit took effect. I allowed a transition where the server returns 403 and changes the body. Excluding that path up front would make it impossible to check whether the test misses the defect.

### Two ways to get a passing TLC run

For the first experiment, I added the same GET and body comparison to the model as I’d added to Hurl. Immediately after the rejected edit (`pc = 2`), the test proceeds to comment creation (`pc = 8`) only if the article still exists and its body is unchanged. Otherwise the test fails (`pc = 7`).

```tla
ReadBody == pc = 2 /\ pc' = (IF article /\ ~edited THEN 8 ELSE 7)
            /\ UNCHANGED <<article, edited, comment>>
```

For the second experiment, I kept the original model without the second read and removed only `BodyUnchanged` from the `INVARIANT` list in the TLC configuration. I ran both experiments with TLC 2.19.

| Model and configuration | Distinct states found | Result |
|---|---:|---|
| Original model from the previous post | 21 | `BodyUnchanged` violated |
| Added a second read and body comparison | 17 | No violations |
| Original model with only the body preservation check disabled | 21 | No violations |

In the second row, paths that change the body can no longer reach the passing state. In the third, those paths remain open, but I never asked TLC to check the property. **Both runs succeed. A green CI indicator alone can’t tell you which happened.**

### Binding the model and its configuration to the same invariant

I extended the `impl.Bind` from section 4 and reran `ael lock`. The new baseline consisted of the model with the second read, the configuration checking all three invariants, and the Hurl file with the second read.

```kcl
impl.Bind(ref.invariant("body_preserved")) {
    verified_by = [
        impl.file("tests/authorization.hurl"),
        impl.file("formal/Authorization.tla"),
        impl.file("formal/Authorization.cfg")
    ]
}
```

`ael check --strict` resolved all three files. I then changed one file at a time. Removing the second read from Hurl, reverting the TLA+ model, and removing `BodyUnchanged` from the configuration each triggered `drift/verifier-modified`. Each error named the changed file and `invariant.body_preserved`.

These links tell the next agent **what to review together when something changes**. Delete the GET from Hurl but leave `ReadBody` in the model, and TLC can keep passing while modeling a stronger test than the one you run. AEL flags the changed Hurl file. It can’t pinpoint which request and transition have diverged.

On a PR touching any of the three files, I’d first review the mapping between Hurl requests and model transitions. Before approving a lock update, I’d run TLC to look for remaining counterexamples and Hurl to confirm the test distinguishes the correct server from the faulty one. The model still covers a fixed request order and a single isolated article. Testing concurrent writes or replica lag from section 2 would require modeling those behaviors.

## 6. Reviewing a PR that changes the spec

For an existing repository, the [official guide](https://github.com/0xff-ai/ael#quick-start) starts with `ael setup`. You can compare the agent’s draft with actual dependencies and Git history using `ael reconcile`. My biggest concern in that first review is **turning an incidental feature of today’s implementation into a permanent constraint**. The absence of a direct dependency between two components is insufficient grounds for adding `forbids`.

Once the system is in use, the opposite problem arises. An agent allowed to change both implementation and spec can pass checks by relaxing a rule or updating the lockfile. An agent with shell access can even approve a change locally in AEL.[^5] I’d compare against the base branch in CI and require owner approval for changes to `.ael/` and CI configuration. With `ael diff` and `ael history`, reviewers can tailor their checks to the change.

- **Replacing a verification method?** Reproduce the existing counterexample with the new test. The body preservation requirement can outlive the second read.
- **Changing the scope of an invariant?** Check which state changes become permissible. Allowing an audit log entry gives no reason to relax body preservation.
- **Revising a design assumption?** Revisit decisions that share it. Routing reads to a replica also affects how much the authorization test can trust the observed value.

This is where I see [Coherence-Driven Development (CoDD)](https://github.com/yohey-w/codd-dev) complementing spec-driven development (SDD). An outdated decision in a spec can lead the next agent to reinstate a retired constraint. To sustain SDD without reading every implementation change, I consider it essential to detect design violations and changes to verifiers mechanically, then update the spec to reflect any revised reasoning.

---

## 7. What AEL tells us about the direction of development

When humans no longer review the implementation directly, as in [StrongDM’s development process](https://factory.strongdm.ai/), where we record decisions and what evidence we require to approve changes matter even more.

Back to the PR that removes a GET. I’d expect the agent to find the reason for that second read and attach results showing that the replacement still catches the same counterexample. The reviewer examines those results alongside the read consistency and test isolation the new approach assumes. AEL helps identify which decisions and verification code belong in that review.

What we learn from prototypes and counterexamples informs the next code change. As agents take on more implementation work, developers may spend more time reading and editing the specs that capture these judgments and assumptions. **AEL gives us a concrete example of keeping design context alongside code and bringing it into the next agent’s work. That’s a trend worth watching.**

---

[^1]: [AEL spec layers and 13 core entity types](https://github.com/0xff-ai/ael#spec-layers)
[^2]: [Official Redis example and command output](https://github.com/0xff-ai/ael#example). The excerpt omits imports and definitions of the networking component and design decision.
[^3]: AEL’s [file binding schema](https://github.com/0xff-ai/ael/blob/main/schema/ael/impl/bind.k) and the `verify_verifier_file` function in its [file hash comparison implementation](https://github.com/0xff-ai/ael/blob/main/crates/ael-engine/src/drift/lock.rs).
[^4]: [Scope and limits of AEL’s static checks](https://github.com/0xff-ai/ael#scope-and-limits)
[^5]: [AEL’s spec approvals and CI review model](https://github.com/0xff-ai/ael#trust-model)
