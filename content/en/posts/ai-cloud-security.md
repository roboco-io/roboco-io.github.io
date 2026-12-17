---
title: "How AI Changes the Economics of Attack and the Cloud Changes the Cost of Defense"
date: 2026-12-12T08:00:00+09:00
draft: false
toc: false
images:
  - /posts/images/ai-cloud-security-cover.png
tags:
  - aws
  - cloud-security
  - serverless
  - ai
---

> Attackers have AI on their side. We have the cloud on ours. One of the biggest advantages of the cloud is that every customer benefits from security capabilities built to meet the most demanding customers’ requirements.[^1]

{{< figure src="/posts/images/Dohyun.png" title="Dohyun Jung - Principal Consultant, ROBOCO" style=".author-image" >}}

---

## TL;DR

- AI cuts the time attackers spend finding vulnerabilities and deceiving people. Defenders may still need to reach the business owner before they can decide whether to take a service offline.
- Cloud providers spread the cost of security infrastructure across many customers. Even a small team running a weeklong giveaway benefits from that protection.
- At re:Invent 2026, AWS unveiled capabilities that automate threat investigations and preauthorized containment actions. Teams in the Seoul Region can already use existing services to spend less time prioritizing patches.
- Serverless lets the cloud provider take care of server OS patches. I expect the freedom to focus on applications and access controls to become a major reason to choose serverless.

---

Imagine an alert at 2 a.m. on Friday. Two internet-facing servers are running vulnerable software. One takes orders. The other collects entries for a giveaway someone put together in a hurry last month. The giveaway ended, but the server is still running.

Someone is on call for the order server. Who owns the giveaway server?

![A shield bearing a cloud emblem protects servers from a swarm of red bugs over a city at night.](/posts/images/ai-cloud-security-cover.png)

## 1. Attackers have no reason to follow your priorities

Security work usually starts with an inventory of IT assets and a decision about what to protect first. When a small team can’t examine every system in equal depth, starting with the order server makes sense.

Attackers once faced a similar calculation. Studying a particular company’s systems or impersonating a supplier in an email that would convince an employee took time. They had to pick targets worth the effort.

Automated tools scanned the internet around the clock long before AI came along. What AI has changed is **the effort it takes to go further**. AWS reports that attackers can now chain vulnerabilities together and prepare an attack much faster.[^2] The FBI has also warned that criminals use generative AI to polish messages in other languages and mimic familiar voices, allowing them to run scams on a larger scale.[^3]

What if the giveaway server still holds customer data or has access to internal systems? Leaving it unattended can be costly even if the attacker has no particular interest in your company or last month’s promotion.

## 2. Alerts arrive around the clock. Finding the right person takes time.

Suppose the on-call engineer sees the alert immediately. Can they shut down the giveaway server? Have the winners been announced? Is the shipping company still looking up addresses? Would shutting it down interrupt other work? Finding someone who knows the answers at 2 a.m. is a challenge.

An attacker who hits a dead end can move on. Defenders have to spend time even to decide whether they can safely dismiss an alert. To me, that’s where attackers have the biggest advantage today.

### Economies of scale apply even to a weeklong giveaway

Few teams can justify building a high-capacity network and staffing it around the clock to detect and mitigate attacks for a single giveaway site. A cloud provider can spread those infrastructure and staffing costs across many customers. AWS says its customers share the benefits of data centers and networks designed to meet the requirements of the most security-sensitive organizations.[^1]

[AWS Shield Standard](https://docs.aws.amazon.com/waf/latest/developerguide/ddos-standard-summary.html) is one example. AWS automatically protects all customers against common network and transport layer DDoS attacks at no extra charge. **That protection extends to a two-person operations team running a weeklong giveaway.**

Whether the site can keep accepting entries during an attack still depends on its design. Even when AWS mitigates attack traffic at the network layer, our team needs to understand how much load a single submission puts on the database.

### Costs our team still bears

The giveaway runs for a week, but if the server stays online for another three months, someone still has to review and apply security patches and verify that staff can look up entries afterward. Those hours never show up on the server bill.

When evaluating a managed service, weigh any increase in fees against the hours saved on overnight response, patching, and verification. The numbers will look different for a team that already patches servers in batches and one that checks each machine individually.

## 3. Security automation in AWS’s November updates and at re:Invent 2026

I picked examples from AWS security and operations announcements between November 1 and December 12 that reduce repetitive work. They cover the five areas in ROBOCO’s [re:Invent 2026 security and operations briefing](https://claude.ai/artifact/N2oHqWYFdLjS4GoWqhD3DE#en), plus announcements from early November.

| What operations teams ask | What AWS automates |
|---|---|
| Which server should we patch first? | Since November 16, **Security Hub** has combined GuardDuty Runtime Monitoring and Inspector VM Scanner data to raise the severity of findings when affected software is running on EC2.[^4] |
| Is the application likely to use a vulnerable package? | On November 23, [Amazon Inspector](https://aws.amazon.com/about-aws/whats-new/2026/11/inspector-runtime-reachability/) added runtime reachability analysis based on package locations in container images or processes observed on EC2. |
| Can someone get new credentials with a revoked certificate? | Enable the automatic checks added to [IAM Roles Anywhere](https://aws.amazon.com/about-aws/whats-new/2026/11/iam-roles-anywhere-cdp/) on November 5 to refresh revocation lists periodically and reject requests using revoked certificates. |
| Does this alert need immediate action? | [AWS Continuum for threats](https://aws.amazon.com/about-aws/whats-new/2026/12/aws-continuum-for-threats-gated-preview/) investigates GuardDuty alerts alongside related records. With prior authorization, it can also isolate compromised EC2 instances. |
| Can we catch dangerous packages before deployment? | [Continuum for software supply chain](https://aws.amazon.com/continuum/), currently in preview, blocks malicious packages during installation in the build process. |
| Which AI agents are running in our company? | [Continuum for agents](https://aws.amazon.com/about-aws/whats-new/2026/12/aws-continuum-for-agents-gated-preview/) keeps an inventory that includes agents developers never registered. |
| Where’s the evidence that we met our security requirements? | [AWS Assurance](https://aws.amazon.com/assurance/) continuously collects evidence across accounts and Regions and maps it to regulatory frameworks. |
| Could this deployment cause an outage? | [AWS Ops Agent](https://aws.amazon.com/ops-agent/) reviews code changes before deployment using service dependencies and helps investigate incidents. |

AWS announced Continuum for threats and Continuum for agents at re:Invent. As of December 12, 2026, both require approval to join the preview. Neither is available in Seoul yet.

**If you already use Security Hub Essentials in Seoul**, start with the first row. It can save on-call engineers the trouble of signing in to each server to check what’s running. Essentials includes this feature at no extra charge. Check the required monitoring settings and fees for related services separately.

## 4. What if we never provisioned the giveaway server?

The giveaway only needs to accept and store entries for a few days. Next time, API Gateway could receive requests and a Lambda function could save entries in DynamoDB.

Who would have to wake up if an OS security update came out in the middle of the night?

On EC2, customers patch the virtual server’s OS. On Lambda, AWS takes care of it. AWS also applies runtime security patches if you use a supported managed runtime with the default automatic update settings.[^5][^6] That’s why service selection matters under the shared responsibility model.

Removing the servers we manage and their remote administration interfaces shrinks our attack surface. The entry API is still public, though. If a function that only accepts entries can read every participant’s address, it’s up to us to revoke that permission.

I’d name an owner and set a closing time before the giveaway begins. Once entries close, I’d disable the entry API and manage read access for shipping separately. After delivery, I’d verify that personal data was deleted according to our retention policy. The cloud provider has no way of knowing when we’ve finished shipping prizes.

---

## Conclusion

Next time you review an architecture, add one question alongside the monthly estimate. **If a security alert comes in at 2 a.m., what will our team have to do?**

Economies of scale and the shared responsibility model answer different parts of that question. **Economies of scale let small teams benefit from large investments in security. The shared responsibility model tells us which tasks still fall to our team.** The giveaway site gets AWS’s baseline DDoS protection either way. Whether AWS also handles OS patching depends on whether we choose EC2 or Lambda.

As attackers reach more targets with less effort, companies will have to decide where to spend their teams’ limited time. I expect more of them to choose cloud and serverless architectures simply to reduce the work their security teams must handle around the clock.

---

[^1]: [AWS data center and network design standards and the shared responsibility model](https://docs.aws.amazon.com/IAM/latest/UserGuide/security.html)
[^2]: [AWS is making a higher standard of security possible](https://aws.amazon.com/blogs/aws/aws-is-making-a-higher-standard-of-security-possible/)
[^3]: [FBI, Criminals Use Generative Artificial Intelligence to Facilitate Financial Fraud](https://www.ic3.gov/PSA/2024/PSA241203)
[^4]: [AWS Security Hub detects vulnerable software running on EC2](https://aws.amazon.com/about-aws/whats-new/2026/11/security-hub-detects-vulnerable-software/)
[^5]: [AWS Shared Responsibility Model](https://aws.amazon.com/compliance/shared-responsibility-model/)
[^6]: [AWS Lambda runtime updates and customer responsibilities](https://docs.aws.amazon.com/lambda/latest/dg/lambda-runtimes.html)
