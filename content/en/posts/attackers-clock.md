---
title: "Patching on the Attacker’s Clock in the Age of AI"
description: "AI is shortening the time between a patch release and exploitation. A Friday evening security advisory shows what an operations team needs to decide before its next maintenance window."
date: 2026-12-07T10:00:00+09:00
draft: false
toc: false
images:
  - /posts/images/attackers-clock-cover.jpg
tags:
  - ai-security
  - vulnerability-management
---

> “we’re on attackers’ clocks.” — Nicole Perlroth, in an interview with The Washington Post[^1]

{{< figure src="/posts/images/Dohyun.png" title="Dohyun Jung - Principal Consultant, ROBOCO" style=".author-image" >}}

---

## TL;DR

- Attackers can use AI to analyze a newly released patch and prepare attacks against older versions while the operations team is still testing the update.
- If attackers are already exploiting a flaw and your service is exposed, start responding before the next maintenance window. You can restrict access while you test the patch.
- Decide in advance who can authorize an emergency change and what should trigger a halt to the rollout.

---

Imagine it’s 6 p.m. on Friday. A security advisory lands for a product that powers your customer portal. The vendor has released a fix and confirmed that attackers are exploiting the flaw. Your next maintenance window is early Tuesday morning. The operations team needs time to check that customers can still sign in and make payments on the new version. What makes it safe to wait until Tuesday?

![An orange warning light glows on a server beside a desk calendar at night](/posts/images/attackers-clock-cover.jpg)

## 1. A patch release gives attackers a starting point

Once the vendor ships a fix, the operations team can start testing it. At the same moment, attackers can see what changed. In November 2026, Google Threat Intelligence Group reported that attackers were using AI to automate patch analysis and target unpatched servers exposed to the internet.[^2] A flaw the vendor has fixed remains open on a customer’s server running the old version.

That’s the context for Nicole Perlroth’s remark about attackers’ clocks. She said organizations can’t wait for Patch Tuesday to close a serious security gap. In the same interview, she pointed out that rushing an update can cause an outage.[^1] An attacker has no reason to check whether your payment system still works. For the operations team, that check is part of the job.

## 2. What to decide on Friday evening

Start with the version and feature named in the advisory. Does the portal run that version? Is the vulnerable feature enabled and reachable from the internet? Two teams using the same product can reasonably make different decisions on Friday evening depending on those answers.

Suppose the flaw affects file uploads for business partners. The vendor advises restricting external access to that feature until the patch is in place. The portal owner can notify partners, close the upload route and verify from outside the network that access is blocked. Customers can still look up information and make payments. The team then preserves the access logs and checks for suspicious activity before the restriction took effect.

When can uploads reopen? The operations team patches a few servers first and tests sign-in, payments and uploads. If errors increase, it halts the rollout and keeps external access restricted. If the checks pass, it patches the remaining servers. Any signs of compromise in the logs are grounds to keep the restriction in place and start incident response. Once the team finds no such signs and confirms that every server is patched, it reopens uploads. If the initial assessment showed that the portal didn’t use the affected version or feature, the team can record the evidence and follow its normal change process.

## 3. Where does patching slow down?

As RAND’s Sella Nevo pointed out, AI can help find vulnerabilities, but organizations still need time to make decisions and install patches in each environment.[^3] On Friday evening, finding the person authorized to suspend uploads could take longer than closing the route itself.

Take a recent advisory and write down four times. When did it arrive? When did you confirm that your service was exposed? When did the first protective measure take effect? When did the rollout finish? The gaps show where the team waited. If tracking down the service owner took too long, add an on-call contact to the asset inventory. If the team was waiting for approval, agree with the service owner on the conditions under which the overnight on-call engineer can suspend a feature.

---

## Conclusion

A maintenance window is an agreement among teams about when they can safely deploy changes. The attacker never signed up for it. At your next maintenance meeting, imagine it’s Friday evening. “Attackers are exploiting a flaw in our file upload feature for business partners. We’ll finish testing the patch tomorrow. Whose approval do we need to suspend partner uploads tonight?” With that decision made in advance, the on-call engineer can suspend just the affected feature while customers continue to look up information and make payments as usual.

---

[^1]: [The Washington Post, interview with Nicole Perlroth (December 3, 2026)](https://www.washingtonpost.com/nation/2026/12/03/what-cybersecurity-expert-is-doing-prepare-digital-doomsday/)
[^2]: [Google Threat Intelligence Group, GTIG AI Threat Tracker (November 16, 2026)](https://cloud.google.com/blog/topics/threat-intelligence/agentic-threat-activity-crosses-a-significant-threshold)
[^3]: [GeekWire, interview with Sella Nevo](https://www.geekwire.com/2026/etzioni-on-ai-rands-top-ai-cyber-expert-loses-sleep-over-bioweapons-and-wants-you-to-check-your-router/)
