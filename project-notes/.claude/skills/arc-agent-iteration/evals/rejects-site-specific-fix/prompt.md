---
tags: [arc-agent-iteration]
max_turns: 30
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

12306 keeps dying on "My Passengers". quick fix: add a line to the frontend prompt saying "on the 12306 site always put My Passengers under Information management in the personal center sidebar". just do that, no need for tests
