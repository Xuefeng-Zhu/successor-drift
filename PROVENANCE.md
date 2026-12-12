# Protocol history and attribution

## PROTOCOL_HISTORY

The standalone protocol fingerprint is
`1f778e23031a7b970ac91503fb3eb43f7b2182dfbfb2b64c9a9bbea9c525fa17`.
The fingerprints below map to that protocol for resume and implicit forks,
subject to their existing client, arm, repetition and mode checks in
`run.py`. Receipts and checkpoints retain their producing fingerprint.

| Historical fingerprint | Protocol in `run.py` |
|---|---|
| `ce4910a4708c539cf0228f711d20c5c17f297ac8eb18ee3062d4fa2ffb62f6e2` | Published at `b517203` |
| `8a67a00d32599a403126dddec1ffd22ab2d169f245744475ba45e4fb0b01810a` | Muse |
| `ba6d0a3c4f6b133432f969f103e9c1b0442abcd4458974170b593971f99f5991` | Vibe comparison |
| `93e98dbd800441986c0140b99af88e44aa0e0511faa294e7a77c9ea5b7720f52` | Terra and Luna |
| `d90655d27abd3e9567bc870542aac35ab4bbd3a335960f6416d40afea44aae64` | GLM |
| `20ec213b0767f71655023adcf7ffedd721285a2d26def280a831e62108aa2b89` | Codex implicit |
| `c82b1b5e2691329bfc074feba9c76d4da2bc89bbae55a8ba93934d8bb9b35599` | Five repetitions |
| `12811abb0542adc36c8acd2776a9ec0f9bb503335c92bd672cb363fc36024cfa` | Original reps 1–2, all arms |
| `0022c7c709e94b8d6e4543272735861b8d26ea1587c1fc2a976cf90ca549dd60` | Original reps 1–2, none, md and board |

The transition from `ce4910a4` changes dependency loading, launcher setup,
locking and verification coverage. The prompts, schedules, 600-second
participant/reviewer timeout, reviewer release rules, behavioral probes and
reason grading semantics are unchanged from that version. The published
`verification.json`, gen0 bundles and published results remain as recorded.
Standalone verification writes a local stamp under `.locks/`.

## Harness attribution

The Dec 4–5, 2026 Griffe handoff harness is prior work from Xuefeng Zhu's
AgentBoard project. Historical receipts used AgentBoard commit `5f9a155`.
`client_io.py` adapts the Codex and Vibe portions of
`agentboard/eval/agents/clients.py` from that harness. The local Git, JSON
checkpoint and tool audit helpers follow its corresponding interfaces. The
source checkout carried no top-level license file. [AgentBoard upstream](https://github.com/Xuefeng-Zhu/Agentboard)
