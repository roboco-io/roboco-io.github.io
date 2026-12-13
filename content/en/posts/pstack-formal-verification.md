---
title: "Can We Verify a Spec Written in Plain Language? A RealWorld Experiment with an AI Coding Harness"
date: 2026-12-13T10:00:00+09:00
draft: false
toc: false
images:
  - /posts/images/pstack-formal-verification-cover.png
tags:
  - pstack
  - harness-engineering
  - formal-verification
  - tla-plus
  - realworld
---

> I derived one invariant from a long-established specification written in plain language. A model checker found a four-step counterexample.[^1]

{{< figure src="/posts/images/Dohyun.png" title="Dohyun Jung - Principal Consultant, ROBOCO" style=".author-image" >}}

---

## TL;DR

- Developers have refined the RealWorld spec for over nine years and built more than 100 implementations. When I checked one invariant about favorites, I found a Go implementation that returned a count of zero for an article I’d favorited.
- I used pstack’s `/statechart` to model-check the unfavorite operation. It took just four steps to produce a contradiction. I replayed those steps in the Go service and confirmed the result.
- I recommend a top-tier reasoning model for translating natural language into a formal language. A human reviews the interpretation and scope. The harness repeats the checks whenever the code changes.

---

![A robot traces state transitions on a screen showing a red heart next to a zero.](/posts/images/pstack-formal-verification-cover.png)

## 1. Adding one line to a nine-year-old spec

RealWorld is an open project where developers use different technologies to build the same blogging service, Conduit. They implement sign-up, publishing, comments, follows, and favorites. A shared API lets you connect one team’s frontend to another team’s backend. The project lists more than 100 implementations.[^2]

That history made RealWorld an interesting choice. When so many developers have spent years implementing and refining a spec, what else can formal verification tell us?

These two fields already appeared side by side in a sample article response in the May 2017 API docs. They still have the same names today.[^3]

```json
{ "favorited": false, "favoritesCount": 0 }
```

A boolean tells me whether I’ve favorited the article. An integer tells me how many favorites it has. What about `true, 0`? Both values pass a type check. The contradiction becomes clear as soon as we assume that my favorite counts toward the total.

Here’s how I turned that interpretation into a check.

| Step | Statement |
|---|---|
| What the spec says | Favoriting and unfavoriting return an article. The response includes my favorite status and the total count. |
| Our interpretation | Both fields describe the same instant, and the total includes my favorite. |
| A necessary condition | If I’ve favorited the article, the total must be at least one. |
| Machine-checkable expression | `favorited ⇒ favoritesCount ≥ 1` |

I derived the last line for this experiment. You won’t find it verbatim in the official spec. The direction of the implication matters. Someone else could have favorited the article, so `false, 1` must be allowed. But `true, 0` should fail every time.

**Once we express an agreed interpretation in a formal language, we can build a check that gives the same verdict for the same input.** Model checking goes a step further. Within the bounds we set, we can ask whether any permitted sequence of operations violates that expression.

## 2. What happened when I checked a real implementation?

I applied the rule to the Go backend of a public learning project built with vibe coding.[^1] I set up one user and one article, then saved one favorite in SQLite. The favorite request returned `true, 1`. Fetching the same article immediately afterward returned `true, 0`.

The first bug was easy to explain. When loading the article, `GetBySlug` initializes the count to zero. The response builder, `buildArticleResponse`, checks my favorite status separately but keeps the zero it received. One test that favorites an article and fetches it again can catch this bug.

Would looking up the count every time we read an article solve the problem?

The same service already does that in `UnfavoriteArticle`. It deletes the favorite, counts the remaining rows, then checks my favorite status again while building the response. Every query could return the right answer. What if **the two answers describe different points in time**?

## 3. How does pstack teach an AI coding agent to work?

[pstack](https://github.com/cursor/plugins/blob/bc459eed8023ec5f67f00fe2060cabbce2d565f3/pstack/README.md) is a plugin that packages the development practices Lauren Tan uses at Cursor. Each procedure tells the agent what to check first, which tools to run, and what evidence to present. A procedure like this is called a **skill**.

Originally built for Cursor, pstack officially supports Cursor and Claude Code. A [community port](https://github.com/bemoat/pstack/blob/dc8e617f179cf0bdc68b61e672f33e9eb64c20cf/README.md) also works with Codex, Gemini CLI, OpenCode, and Pi. The available skills vary by port. The one linked here points users to a separate plugin for formal verification.

Take the bug we found when fetching an article again. With pstack’s `/tdd`, the agent would first write a test that favorites an article and reads it back. It would confirm that the test fails on the existing code before starting the fix. With `/blast-radius`, it would examine other features that share the response builder and run the code to check how the change affects them.

But where do you start when you don’t know which order of events to test, as with overlapping requests? Three pstack skills are particularly useful here.[^4]

| Skill | What it contributes to the project |
|---|---|
| `/create-formal-verification-skill` | Selects a tool to verify a critical rule and writes a project-specific skill so the next agent can repeat the check. |
| `/statechart` | Runs TLC on a TLA+ model and draws reachable states and transitions in Mermaid. If a rule fails, it shows the shortest counterexample. |
| `/maintain-formal-verification-skill` | Reviews changes since the last commit where someone compared the model with the code. It helps distinguish implementation defects from an outdated model. |

Since execution order mattered here, I described the possible actions in TLA+ and checked them with TLC.[^5] Of the three skills, I ran `/statechart`. The other two informed the workflow I propose below.

**You can keep the same verification model when you switch coding agents.** TLA+ and TLC work independently of the agent. Even without `/statechart`, you can run TLC directly on the same model and configuration to find a sequence that violates the invariant.

## 4. From a written spec to a merge, what belongs in the harness?

By harness, I mean the instructions an agent reads when changing code, the tools it runs, and the checks that determine when the work is done. How do pstack’s skills fit in?

If I ask a coding agent to “fix favorites and test the change,” the agent decides which tests to write. To apply the same standard next time, we first need to decide which rule we care about.

An invariant is a condition that must hold regardless of the order of operations. Our favorites invariant should hold for any number of users. I wanted to see whether just one user could break it.

![A human reviews the formalized spec. Compare code with transitions, run TLC and regression tests, then merge. On failure, fix the cause and review again.](/posts/images/pstack-flow-en.png)

### Use a top-tier reasoning model for the translation

The first translation from prose to logic is where I’d use the best model available. Reversing “if I favorited it, the count is at least one” to “if the count is at least one, I favorited it” yields a perfectly valid formula. The checker will dutifully check it. I didn’t benchmark models in this experiment. My recommendation reflects how far an interpretation error can spread through the work that follows.

Choose the reasoning effort level to suit the project. I’d expect `medium` to be enough for most projects. For more on effort levels, see [Using Claude Code: Spending your effort](https://claude.dev/blog/spending-your-effort/) on the official Claude developer blog.

## 5. A step that’s easy to miss when mapping code to state transitions

What happens if we start by drawing the entire unfavorite operation as a single arrow?

```text
Favorited ── Unfavorite ──▶ Not favorited
```

That’s enough to explain the feature to a user. But it leaves no room for another request to intervene. I split the operation at each database read and write, assuming that reading the author and tags has no effect on favorites.

| What the Go code does | Model transition | What changes |
|---|---|---|
| The unfavorite request deletes the row | `Remove` | Number of rows in the database |
| `GetFavoritesCount` counts the rows | `ReadCount` | Count saved for the response |
| Another request saves the same user’s favorite again | `AddAgain` | Number of rows in the database |
| `IsFavorited` checks my favorite status | `ReadMine` | Favorite status for the response |

The key distinction is between the current database value and the value **already read for the response**. Updating the database doesn’t change the number sitting in a Go variable.

The model starts with one favorite. It allows one removal and at most one subsequent addition. I left the timing of that addition open so TLC could explore the possible orderings. Once both response values were set, I checked this expression.

```tla
Consistent == (phase = "sent" /\ mine) => count >= 1
```

## 6. Four steps to a zero next to the heart

I ran `/statechart` in pstack 0.15.51. TLC found 10 distinct states. Here’s the shortest path to a violation, seen from the two requests.[^6]

| Step | Tab A removes a favorite | Tab B adds a favorite | DB rows | Count saved by A |
|---|---|---|---:|---:|
| Start | | | 1 | — |
| 1 | Delete the favorite | | 0 | — |
| 2 | Read the count | | 0 | **0** |
| 3 | | Add the favorite again | 1 | **0** |
| 4 | Check my status → true | | 1 | **0** |

Tab A combines the zero it read in step 2 with the true it read in step 4. The database always contained either zero rows or one row. The response builder produced a combination that never existed in the database.

Could the real code execute in that order? I copied the source into a temporary directory and inserted a test hook to call `FavoriteArticle` for the same user just after the unfavorite request read the count. That let me replay the sequence in the Go service and SQLite without relying on lucky timing in two browsers.

| Experiment | Fetch immediately after favoriting | Unfavorite response when the user adds it again mid-request |
|---|---|---|
| Original code with tests only | `true, 0` | `false, 0` without adding it again |
| Original code with the ordering forced | `true, 0` | `true, 0` |
| Read both values in one SQL statement | `true, 1` | `true, 1` |
| Restore the original reads | `true, 0` | `true, 0` |

The experimental change used one SQL statement to count all rows and check whether mine existed. In the model, I replaced the two reads with one `Snapshot` transition. None of the six reachable states violated the invariant. Restoring the old reads made the tests fail again.

But **is `true, 1` an acceptable response to an unfavorite request?** The fields agree. A user might still expect to see the result immediately after removal. The product owner and the team need to decide whether to show the state at the instant of removal or the latest state when building the response. Our invariant leaves both policies open.

I reproduced a specific ordering at the Go service layer. I didn’t measure how often HTTP requests overlap or test multiple users, database errors, or other isolation levels. I left the original project unchanged.

## 7. Helping the next agent avoid the same bug

Here’s what I’d put in the harness. For example, the repository could include a skill called `verify-favorites` with these instructions.

| Item | Instructions for favorites |
|---|---|
| When to run | Run when changing article retrieval, favoriting, unfavoriting, or response construction. |
| Rule | Any response with `favorited = true` must have a `favoritesCount` of at least one. |
| Compare model and code | Check the order of reads and writes in `internal/service/article.go` and `internal/repository/article.go`. If one query becomes two, split the model transition too. |
| Checks | Check the model against the updated implementation and replay the counterexample as a Go regression test. On failure, show the shortest path and the actual response. |
| Completion criteria | Update the last reviewed commit only after checking the rule in both the model and the implementation. Agree on changes to the rule with the product owner first. |

There’s one more detail to consider when connecting this workflow to CI. Suppose someone splits a single read into two queries for performance reasons. The old `Snapshot` model will keep passing. CI has no way to tell that the code and model have diverged.

When covered files have changed since the last review, check the mapping between the code and the transitions again. Reviewers have a concrete question to ask. **“Can another request intervene while this one arrow is executing?”**

### A prompt for your project

How would you introduce formal verification in your own project? A short prompt explaining your goal gives pstack enough to suggest what to verify and which tools to use. An in-depth interview can fill in missing context.

> I’d like to use pstack (https://github.com/cursor/plugins/tree/main/pstack) to add formal verification to this project’s development harness. Turn the specifications and business rules written in natural language into machine-checkable rules, and check them automatically whenever the code changes. If you need more context, interview me in depth.

---

## Conclusion

Developers have implemented the RealWorld spec many times over more than nine years. Writing down one interpretation, “my favorite counts toward the total,” let us pinpoint the moment one implementation broke that promise. This formula alone can’t prove the two fields always describe the same instant. But we no longer need to ask an AI each time whether `true, 0` is acceptable.

One test was enough for the first bug. For the second, the hard part was figuring out which sequence to test. Model checking found that sequence, and the statechart showed me exactly where to insert the second favorite request.

To bring formal verification into a harness, start with a question that often comes up in code review. “What if another request comes in between?” Leave behind a small model that answers it and a test that fails on the bug. The next agent can then review changes against the same standard.

---

[^1]: Hands-On-Vibe-Coding’s RealWorld implementation at commit `3c8fe1fc`, [service code](https://github.com/Hands-On-Vibe-Coding/realworld-vibe-coding/blob/3c8fe1fc16a48a56a87f309a9ef2e86bb3873562/backend/internal/service/article.go) and [repository code](https://github.com/Hands-On-Vibe-Coding/realworld-vibe-coding/blob/3c8fe1fc16a48a56a87f309a9ef2e86bb3873562/backend/internal/repository/article.go)
[^2]: [Official RealWorld project and implementations](https://github.com/realworld-apps/realworld#implementations)
[^3]: [RealWorld API spec from May 2017](https://github.com/realworld-apps/realworld/blob/c9b8938942b214a9d96c2772aa4844a6f5110e02/api/README.md), [current favorite and unfavorite endpoints](https://docs.realworld.show/specifications/backend/endpoints/), [article response format](https://docs.realworld.show/specifications/backend/api-response-format/), and [OpenAPI field definitions](https://github.com/realworld-apps/realworld/blob/4248dbe042138a357578c15a655a38c12abba353/specs/api/openapi.yml)
[^4]: Cursor pstack guides to [creating a formal verification skill](https://github.com/cursor/plugins/blob/bc459eed8023ec5f67f00fe2060cabbce2d565f3/pstack/skills/create-formal-verification-skill/SKILL.md), [drawing statecharts](https://github.com/cursor/plugins/blob/bc459eed8023ec5f67f00fe2060cabbce2d565f3/pstack/skills/statechart/SKILL.md), and [maintaining formal verification](https://github.com/cursor/plugins/blob/bc459eed8023ec5f67f00fe2060cabbce2d565f3/pstack/skills/maintain-formal-verification-skill/SKILL.md)
[^5]: Leslie Lamport, [TLA+ Tools](https://lamport.azurewebsites.net/tla/tools.html)
[^6]: I used Go 1.27.2, Java 21.0.4, and tla2tools 1.7.4.
