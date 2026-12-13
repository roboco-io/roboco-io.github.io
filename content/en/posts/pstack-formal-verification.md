---
title: "Can We Verify a Spec Written in Plain Language? A RealWorld Experiment with an AI Coding Harness"
date: 2026-12-13T10:00:00+09:00
draft: false
toc: false
images:
  - /posts/images/pstack-realworld-spec-cover.png
tags:
  - pstack
  - harness-engineering
  - formal-verification
  - tla-plus
  - realworld
---

> The server rejected the edit. The official test passed. Yet the article stored on the mock server had changed.[^1]

{{< figure src="/posts/images/Dohyun.png" title="Dohyun Jung - Principal Consultant, ROBOCO" style=".author-image" >}}

---

## TL;DR

- Developers have spent over nine years refining the RealWorld spec and built more than 100 implementations. Even so, the schema accepts some inputs the prose appears to rule out, including a user update with no fields to change.
- Does passing the official authorization test mean the original text survived? Using pstack’s `/statechart`, I found a six-step counterexample and confirmed it by running the official test against a mock server.
- I recommend a top-tier reasoning model for translating natural language into a formal language. Have a human review the interpretation and scope, then let the development harness repeat the checks whenever the spec or tests change.

---

![A robot examines a line marked in red on one of two documents beneath a green check mark.](/posts/images/pstack-realworld-spec-cover.png)

Suppose you tell an AI coding agent, “Implement the official spec and make sure all the tests pass.” A little later, the agent reports that every test passed. Is it safe to merge?

To answer that, we first need to know **what those tests might miss**.

## 1. Putting a spec with over nine years of use to the test

RealWorld is an open project where developers build the same blogging service, Conduit, in different languages and frameworks. A common API covers sign-up, publishing, comments, and follows. That lets one team connect its frontend to another team’s backend. The API spec was already public in May 2017. The project reports more than 100 implementations to date.[^2]

I chose the **official spec and tests** these implementations share. I used commit `4248dbe` of the RealWorld repository. It gives us three ways to examine the same requirement.

| Source | Question to ask |
|---|---|
| The prose developers read | What inputs does it accept, and what outcome does it promise? |
| The schema in the OpenAPI document | Can data that violates the written requirement pass validation? |
| Hurl tests that send HTTP requests and check responses | Can a server break the promise and still pass the test? |

Let’s start by comparing one short sentence with its schema.

## 2. “At least one field” still lets an empty object through

The description of `UpdateUserRequest`, which updates a user’s details, includes this sentence.[^3]

> At least **one** field is required.

I read that as a requirement to send at least one field to change, such as an email address or a bio. Under that interpretation, this request should fail.

```json
{ "user": {} }
```

I extracted the request schema and the schema it references from the official OpenAPI document and checked them with a JSON Schema validator.

| Request body | Expected under this interpretation | Schema verdict |
|---|---|---|
| `{}` | Reject | Reject |
| `{"user": {}}` | Reject | **Accept** |
| `{"user": {"bio": "hello"}}` | Accept | Accept |

The outer object requires the `user` key. The nested `UpdateUser` schema defines each field’s type but doesn’t require any of them to be present. How a running service handles an empty update is a separate question.

Let’s make “at least one” more precise. **The request must include at least one editable field.** That also tells us what to do with a request containing just one unrecognized key.

```text
Editable = {"email", "password", "username", "bio", "image"}
keys(user) ∩ Editable ≠ ∅
```

The keys in the request’s `user` object and the list of editable fields must have at least one entry in common. Now the same input gives the same verdict every time. So far, we’ve compared text with a schema and checked examples. How do we verify a promise that spans several requests?

## 3. Does passing the official test mean the article is intact?

RealWorld’s error handling guide says to return HTTP 403 when the caller lacks permission. In the official authorization test, A writes an article and B tries to edit it. The test checks for 403 and the error message. It then creates and retrieves a comment before A deletes the article to end the scenario.[^1]

As the author, I have one more question. **Did the rejected request change my article?**

We took a rejected edit to mean that the original text must remain unchanged. With that interpretation, we set a condition on the test itself.

> On every execution path where the authorization test passes, the article body just before cleanup must match the text the author originally wrote.

An invariant is a condition that must hold on every execution path. In our TLA+ model, `pc = 6` means the test passed, and `edited` means the rejected edit changed the body. Since the author deletes the article at the end, the model retains a snapshot from just before deletion.

```tla
BodyUnchanged == pc = 6 => ~edited
```

The crucial choice is what behavior to allow in the model. If we assume from the start that a 403 leaves the body untouched, we can never tell whether the test would catch a violation. We let the server return the same 403 in both cases, whether it applied the change or ignored it.

## 4. Finding a counterexample with pstack

[pstack](https://github.com/cursor/plugins/blob/bc459eed8023ec5f67f00fe2060cabbce2d565f3/pstack/README.md) is a plugin that packages the development practices Lauren Tan uses at Cursor. Each procedure tells the agent what to check first, which tools to run, and what evidence to present. A procedure like this is called a **skill**.

Originally built for Cursor, pstack officially supports Cursor and Claude Code. A [community port](https://github.com/bemoat/pstack/blob/dc8e617f179cf0bdc68b61e672f33e9eb64c20cf/README.md) also works with Codex, Gemini CLI, OpenCode, and Pi. The available skills vary by port. The one linked here points users to a separate plugin for formal verification.

I drew on three formal verification skills for this experiment.[^4]

| Skill | What it contributes to the project |
|---|---|
| `/create-formal-verification-skill` | Selects a tool to verify a critical rule and writes a project-specific skill so the next agent can repeat the check. |
| `/statechart` | Runs TLC on a TLA+ model and draws reachable states and transitions in Mermaid. If a rule fails, it shows the shortest counterexample. |
| `/maintain-formal-verification-skill` | Reviews changes since the last commit where someone compared the model with the code. It helps distinguish implementation defects from an outdated model. |

I wrote a TLA+ model to see what the test could observe at each point in the sequence. I ran `/statechart` in pstack 0.15.51 to view the results from TLC, the model checker, as a state transition diagram.[^5]

**You can keep the same verification model when you switch coding agents.** TLA+ and TLC work independently of the agent. Even without `/statechart`, you can run TLC directly on the same model and configuration to find a sequence that violates the invariant.

## 5. Six steps to a passing test and a changed article

I started with two users and one article and kept the official test’s request order fixed. I varied only whether the server actually changed the data in response to three unauthorized requests to delete the article, edit it, and delete a comment. Two possible outcomes per request gave eight combinations.

TLC explored 21 states. Here’s the shortest path that violates `BodyUnchanged`, mapped to the requests in the official test. The initial body of A’s article is `test`.

| Step | What the official test observed | What happened on the mock server |
|---|---|---|
| 1 | 403 when B tries to delete the article | The article remains. |
| 2 | 403 when B tries to edit the article | **The body changes.** |
| 3 | 201 when A posts a comment | The article still exists, so the comment is added. |
| 4 | 403 when B tries to delete the comment | The comment remains. |
| 5 | 200 on retrieval, original comment confirmed | The article body is still different. |
| 6 | 204 when A deletes the article during cleanup | The test passes without reading the article again. |

The three rejected requests had different consequences for the test. We assumed that if the article disappeared, adding a comment in step 3 would fail. If the comment disappeared, the test would catch that in step 5. Yet all subsequent requests could succeed after a change to the body. **The last thing the test read was the comment.**

To check the model’s prediction, I ran the official Hurl authorization test against a local mock server configured for each of the eight combinations. In a temporary copy of the test, I then added a check immediately after step 2. The author fetched the article again and compared the body with the original.

| Mock server behavior | Official test | With the extra read |
|---|---|---|
| None of the three requests changes the data | Pass | Pass |
| Only the article body changes | **Pass** | Fail |
| Six other faulty combinations | All fail | All fail |

This experiment shows what the test can miss. It doesn’t establish that anyone can edit another person’s article on a production server. I kept the request order fixed and excluded concurrent edits by others, restoration after a change, and read errors from the model.

## 6. Two checks disagree on the same response

I also checked the opposite direction. Could the official test reject a response the schema accepts?

For example, the tag list response schema requires `tags`, an array of strings. It allows an additional field. Hurl also checks that the response has exactly one top-level key.[^6]

This time the property was “the schema and the test return the same verdict.” At 22 locations in response objects where every declared field was required, I compared the original example with a version containing one extra key. The model explored 44 states. I isolated the corresponding key-count checks and ran them 44 times in Hurl. The results matched the model.

- Both checks accepted all 22 original examples.
- The schema accepted all 22 examples with an extra key. Hurl rejected all of them.

We shouldn’t count these as 22 independent bugs. The team first has to decide whether adding a response field preserves the existing contract. If the response shape must stay fixed, make that policy explicit in the schema. If extensions are allowed, revisit the key-count check.

## 7. Applying the same checks when the spec changes

An AI coding harness includes the instructions an agent reads, the tools it runs, and the checks that determine when the job is done. If I put the rules from this experiment into a harness, I’d want anyone changing the spec to follow this review process too.

![A human reviews the formalized spec. Compare code with transitions, run TLC and regression tests, then merge. On failure, fix the cause and review again.](/posts/images/pstack-flow-en.png)

### Use a top-tier reasoning model for the translation

I’d use the best model available when first translating the spec into logic. Translating “at least one field” as “at least one key of any kind” gives a syntactically valid expression. The checker will faithfully check it. A human needs to compare examples that should pass with examples that should fail to see whether the expression captures the intent. I’m making this recommendation because an interpretation error can affect every subsequent check. I didn’t benchmark models in this experiment.

Choose the reasoning effort level to suit the project. I’d expect `medium` to be enough for most projects. For more on effort levels, see [Using Claude Code: Spending your effort](https://claude.dev/blog/spending-your-effort/) on the official Claude developer blog.

### Make sure tests fail when they should

| What to keep in the harness | RealWorld example |
|---|---|
| Rule and rationale | Record what the documentation says about 403 separately from our interpretation that the body must remain unchanged. |
| State transition mapping | Map each Hurl request to a model transition. Revisit the mapping when the request order or assertions change. |
| Counterexample and control | Check that correct behavior passes and that a mock server changing only the body fails. |
| When to rerun | Run the model checker and replay tests in CI when the spec or tests change. Update the baseline commit only after comparing the model with the source. |

Suppose someone removes the extra article read to speed up the test. If the old model still includes that read, model checking could keep passing. Running the actual Hurl test against a mock server that changes the body would reveal the discrepancy. That’s why I’d keep the model and the executable test together.

### A prompt for your project

How would you introduce formal verification in your own project? A short prompt explaining your goal gives pstack enough to suggest what to verify and which tools to use. An in-depth interview can fill in missing context.

> I’d like to use pstack (https://github.com/cursor/plugins/tree/main/pstack) to add formal verification to this project’s development harness. Turn the specifications and business rules written in natural language into machine-checkable rules, and check them automatically whenever the code changes. If you need more context, interview me in depth.

---

## Conclusion

I had the same question in mind when I tried an empty object against the schema and when I built a mock server that changed the body after rejecting an edit. **Can we break the promise we care about and still pass this check?**

Once we express a promise agreed on in plain language as a checkable formula, a tool can determine whether any path within the bounds we set violates it. This time, following that path revealed a missing check. Nobody had read the article body again.

Next time your AI coding agent says, “All tests passed,” ask for one more thing. “Show me which test fails when you deliberately break one of our most important rules.”

---

[^1]: RealWorld’s [error handling guide](https://github.com/realworld-apps/realworld/blob/4248dbe042138a357578c15a655a38c12abba353/docs/src/content/docs/specifications/backend/error-handling.md#L37) and [official Hurl authorization test](https://github.com/realworld-apps/realworld/blob/4248dbe042138a357578c15a655a38c12abba353/specs/api/hurl/errors_authorization.hurl#L27-L95). We introduced the change to the article body in a mock server for the experiment.
[^2]: [Official RealWorld project and implementations](https://github.com/realworld-apps/realworld#implementations) and [May 2017 API spec](https://github.com/realworld-apps/realworld/blob/c9b8938942b214a9d96c2772aa4844a6f5110e02/api/README.md)
[^3]: The [UpdateUserRequest description](https://github.com/realworld-apps/realworld/blob/4248dbe042138a357578c15a655a38c12abba353/specs/api/openapi.yml#L850-L860) and [UpdateUser schema](https://github.com/realworld-apps/realworld/blob/4248dbe042138a357578c15a655a38c12abba353/specs/api/openapi.yml#L507-L524) in RealWorld’s OpenAPI 3.1 document
[^4]: Cursor pstack guides to [creating a formal verification skill](https://github.com/cursor/plugins/blob/bc459eed8023ec5f67f00fe2060cabbce2d565f3/pstack/skills/create-formal-verification-skill/SKILL.md), [drawing statecharts](https://github.com/cursor/plugins/blob/bc459eed8023ec5f67f00fe2060cabbce2d565f3/pstack/skills/statechart/SKILL.md), and [maintaining formal verification](https://github.com/cursor/plugins/blob/bc459eed8023ec5f67f00fe2060cabbce2d565f3/pstack/skills/maintain-formal-verification-skill/SKILL.md)
[^5]: Leslie Lamport, [TLA+ Tools](https://lamport.azurewebsites.net/tla/tools.html)
[^6]: RealWorld’s [TagsResponse schema](https://github.com/realworld-apps/realworld/blob/4248dbe042138a357578c15a655a38c12abba353/specs/api/openapi.yml#L653-L665) and [Hurl checks for the tag list](https://github.com/realworld-apps/realworld/blob/4248dbe042138a357578c15a655a38c12abba353/specs/api/hurl/tags.hurl#L29-L39). I used Bun 1.3.5, Hurl 8.0.1, TLC 1.7.4, and Java 21.
