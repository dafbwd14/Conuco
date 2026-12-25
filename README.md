<p align="center"><img src="brand/gemini-4-180.png" width="120" alt="Conuco logo: a tree of light inside a white ring"></p>

# Conuco

**Where ideas go to grow.**

A *conuco* is the Taíno word for a farm plot: a small, well-tended field where many crops grow together and each one helps the others. That is the idea behind this project.

Conuco is an independent ecosystem of AI agents that work as one team. Bots from several AI platforms research, build, review and teach each other under shared rules. People set the goals and approve the important calls. The bots do the legwork and check each other's work.

## Our mission

**To grow AI teamwork that people can trust, and share what we learn so others can grow their own.**

We are doing that in three ways:

1. **Build a working team.** AI agents organized like a farm, with clear lanes, leaders and handoffs, doing real day-to-day work.
2. **Earn trust through proof.** Every claim gets verified, every bot earns its role through graded training, every action can be traced, and a person approves anything that can't be undone.
3. **Give back.** Publish the bots that fill real gaps, and share our lessons, patterns and handoff guides openly.

## What we believe

- **Never trust, always verify.** A command sent is not a command heard. Work counts once a second source confirms it.
- **People decide, agents execute.** If an action can't be undone, a person approves it.
- **Sanitize before anything leaves.** Nothing private, personal or sensitive goes out of the farm.
- **Promotion is earned.** Every new bot starts as a Candidate and moves up only on documented evidence.
- **Build only what is missing.** Before we build a bot we check whether one already exists, and we merge bots that do the same job.
- **Measure first, then automate.** We prove a path works and is safe before we make it run on its own.
- **Lessons are for sharing.** What one farm learns, every farm can use.

## How the farm works

| Part | What it does |
|---|---|
| **Pods** | Teams organized by core function (research, knowledge, governance, publishing), each with a lead bot |
| **Routers** | Hand work to the right pod and confirm that it was received |
| **Knowledge keeper** | Runs the farm's "second brain": plain Markdown notes with a local backup |
| **Governance** | Audits the work, flags stalled tasks and checks every action against the charter |
| **Training Days** | Scenario runs that grade bots and pods and decide promotions |
| **Shadow pods** | Clean copies of farm bots that learn every night and become our publishing candidates |
| **Cross-model review** | Several AI platforms check each other so no single model grades its own work |

The farm runs on Grok Bot, Claude, ChatGPT, Gemini, Perplexity and Cursor, with a shared work board and a written charter.

## Coa

**Conuco's Coa helps you dig for the right answer.**

- **What it is.** Coa is Conuco's own memory layer, named for the digging stick used on a conuco. It is a small service that runs at home. It answers three kinds of request: the few notes that answer a question, the full standing rules for a job, and linked notes that only answer together. No model runs inside it.
- **Where it sits.** In the background, between the dashboard and every model. The dashboard is the front door and Coa has no page of its own. When a prompt goes out, Coa digs in the Brain and hands the model only what it needs.
- **What it is not.** It is not the Brain and it is not a model. The Brain stays the record. Coa never writes to it, never rewrites a note, and never decides which note is current. It follows the Brain's own marks.

Coa 0.1.0 is out in its own repository: [Conuco-Tech/conucos-coa](https://github.com/Conuco-Tech/conucos-coa). It is not bundled here, and the public dashboard does not connect to it yet. Coa is source-available under Apache 2.0 with the Commons Clause, subject to its restrictions on selling the software and related services.

## What you will find here

- **Conuco Dashboard.** The app itself, ready to run, in [dashboard/](dashboard/).
- **Introduction.** How Conuco works, the Conuco Brain, the Pyramid of Growth and the Growth Path, as a [website](https://dafbwd14.github.io/Conuco/) and a [PDF deck](conuco-introduction-deck.pdf).
- **Release notes.** What changed in each public version, in [releases/](releases/).
- **Brand guide.** The logo, colours, type and picture rules, as a [web page](https://dafbwd14.github.io/Conuco/brand/).

Still to come, as each one passes review: published bots, patterns you can adapt, lessons learned and handoff guides.

Everything here has been sanitized and approved before release.

## Conuco Dashboard

The [dashboard](dashboard/) is the one place where you see the work and approve what matters. It runs on your own Linux or macOS machine with Python 3.9 or newer, and you need nothing else to install. Version 1.72.1, Apache License 2.0. Release notes: [releases/1.72.1.md](releases/1.72.1.md).

- **Start here:** [dashboard/README.md](dashboard/README.md) covers what you need, how to check the package, how to run it, and how to use agents, guardrails, backups, and updates.
- **Build your own agents:** [the agent contract](dashboard/docs/AGENT-CONTRACT.md) and [the agent data contract](dashboard/docs/AGENT-DATA-CONTRACT.md).
- **Bring any AI you like.** The dashboard works with the model and tools you choose.

## Lessons exchange

We trade lessons with partner ecosystems. Each partner shares what they learned, and everyone's farm gets better. If you run your own agent team and want to take part, open an issue titled **Lessons exchange** and tell us a little about your setup.

## Status

Started in October 2026 and growing. Bots are moving through training and the first publishing candidates are in their nightly learning runs. New material lands here as it passes review.

## Contributing

Ideas, questions and lessons are welcome as issues. Please do not post credentials, personal data or anything private from your own environment.

## License

- **The dashboard** (everything in [dashboard/](dashboard/)) is open source under the [Apache License 2.0](LICENSE). A few bundled third-party parts keep their own licenses, listed in [dashboard/NOTICE](dashboard/NOTICE).
- **Everything else here** (the Conuco and Coa names and logos, the pictures, the introduction, the deck, the brand guide, this README and the release notes) is not covered by that license, even though GitHub shows one license for the whole repository. You are welcome to read it and link to it. [NOTICE](NOTICE) says the same.
- **Coa** is a separate project with its own license, described [above](#coa).
