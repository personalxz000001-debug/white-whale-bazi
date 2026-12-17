# White Whale Bazi (白鲸测)
## True Solar Time and Traditional Calendar Toolkit

**White Whale Bazi is a web-based service for true solar
time conversion, BaZi charting and personalized
plain-language interpretations.**

[中文](./README.md) · English

### For everyday users

[Open the official web app](https://www.baijingce.com/?ch=github)

Use it directly in your browser on mobile or desktop.
No Python installation, source code download or MCP
configuration is required.

### For developers and researchers

This repository provides open-source calendar calculations,
rule verification tools, classical text lookup, Liuyao tools,
and integrations for MCP Server and Agent Skills.

The open-source toolkit and the hosted web application
have different feature scopes.

[![CI](https://github.com/personalxz000001-debug/white-whale-bazi/actions/workflows/ci.yml/badge.svg)](https://github.com/personalxz000001-debug/white-whale-bazi/actions/workflows/ci.yml)
[![Benchmarks](https://img.shields.io/badge/Benchmarks-823%2F823_Passing-16a34a)](#)
[![Code License](https://img.shields.io/badge/Code-MIT-0f172a)](./LICENSE)
[![MCP & Skill](https://img.shields.io/badge/MCP_%26_Skill-Ready-b45309)](#4-quick-start-cli--mcp--skill)
[![Privacy](https://img.shields.io/badge/Browser_Storage-Zero-334155)](#9-license--privacy-invariants)

---

**1. Philosophy**: Classical Chinese BaZi (Four Pillars) and Liuyao (Six-Line Najia) are traditional calendar and classical deduction frameworks preserved across centuries of canonical texts. Our goal is to make these classical rules transparent and verifiable with modern astronomical engineering, supporting structured personal reflection.

We open-source our global True Solar Time astronomical kernel, standard MCP / Agent Skill adapters, and Anti-Hedging output protocol under MIT because **classical schools represent shared human heritage rather than gated barriers**. Sound seasonal climate balancing (*Tiaohou*) and structural analysis should evolve through open engineering scrutiny.

**2. Engine Baseline**: White Whale combines a deterministic astronomical & four-lineage rule chain with real-time cross-deduction — **an 823-assertion automated rule-checked BaZi & classical deduction toolkit grounded in four classical lineages**:

| Milestone | Classical Archetypes | Real-World & Contest Benchmarks | Release Gate Assertions | Real-Time Delivery Spec |
| :--- | :--- | :--- | :--- | :--- |
| **v2.0 Four-Lineage Engine** (Live) | **46 Archetypes** | **22 Contest Cases + 140 Blind Tests** | **823 Assertions (100% Pass)** | **~12,000 CJK chars + 15-page A4 PDF** |
| v1.0 Initial Baseline | 36 Archetypes | Sampled chart checks | 310 Assertions | Single-mode plain text |
| Delta | +28% structural coverage | 10 anti-overfitting rules | **+165% assertion density** | Dual-mode zero-jargon + Bazi×Liuyao |

> Note: Automated assertions verify program calculation and rule-execution consistency, and do not represent predictive accuracy for personal experiences or future events.

Full online web app: [baijingce.com](https://www.baijingce.com/?ch=github) — Online True Solar Time charting, Four-Lineage deep reports, and real-time Three-Coin × BaZi cross-casting.

> **Note on "Same Chart, Divergent Outcomes" & Quantitative Bounds**
> Mechanical fatalism fails when divorced from era and geography. Across 140+ blind tests and cross-city twin-chart benchmarks (e.g., `BENCH-37`), real-world outcomes empirically anchor on **40% Natal Structure + 30% Luck Cycle Timing + 30% City & Platform Leverage**. The live full engine therefore outputs dual-track asset coordinates (*Steady Baseline Floor* vs. *Main-Wave Sprint Ceiling*) instead of fatalistic absolutes.

---

## Table of Contents

| # | Section | Summary |
| :---: | :--- | :--- |
| 1 | [1. What's New](#1-whats-new) | Day-Master × Month-Command calibration, 823 green assertions, zero-jargon dual-mode compiler |
| 2 | [2. Why We Rebuilt From Scratch](#2-why-we-rebuilt-from-scratch) | Solving the 6 root failures of generic LLM Bazi & static hexagram lookup |
| 3 | [3. Four Core Engineering Pillars](#3-four-core-engineering-pillars) | Four-lineage benchmark gate, A-tier asset coordinates, Bazi×Liuyao fusion, blind privacy |
| 4 | [4. Quick Start (CLI / MCP / Skill)](#4-quick-start-cli--mcp--skill) | Run locally in 30 seconds; plug into Claude Code, Cursor, or Antigravity |
| 5 | [5. True Solar Time & Ephemeris Kernel](#5-true-solar-time--ephemeris-kernel) | VSOP87D solar longitude vs. Meeus Equation of Time & repository layout |
| 6 | [6. Standalone Offline HTML Demo](#6-standalone-offline-html-demo) | Lightweight local verification desk vs. the full `baijingce.com` platform |
| 7 | [7. Open-Source vs. Proprietary Boundary](#7-open-source-vs-proprietary-boundary) | Transparent breakdown of permanent MIT modules vs. online core IP |
| 8 | [8. Maintenance Cadence & Contributing](#8-maintenance-cadence--contributing) | Sync schedule, astronomical edge-case reports, and PR guidelines |
| 9 | [9. License & Privacy Invariants](#9-license--privacy-invariants) | MIT code, public-domain canons, zero browser storage, and physical shred |
| 10 | [10. About & Contact](#10-about--contact) | Dual-layer tech stack, ICP filing, and community channels |

---

## 1. What's New

1. **Full 120-Group Classical Canon Alignment**: While the live engine completed 823/823 regression assertions across *Qiong Tong Bao Jian* and *Zi Ping Zhen Quan*, this repository now ships a complete public-domain matcher covering all 10 Day Masters in *Di Tian Sui* (`滴天髓`) and all `10 × 12 = 120` Stem-Month seasonal climate entries in *Qiong Tong Bao Jian* (`穷通宝鉴`).
2. **Second-Level True Solar Time Diffing**: Pure Python 3.10+ standard-library implementation of truncated VSOP87D solar apparent longitude (matching Purple Mountain Observatory solar term instants within `±5s`), Jean Meeus Equation of Time, 400 offline city coordinates, and automatic 1986–1991 PRC Daylight Saving Time (`-1h`) rollback.
3. **Zero-Dependency MCP Server & Anti-Hedging Schema**: Ships `ww-bazi-mcp` over standard `stdio` JSON-RPC with zero third-party runtime packages, ready for immediate mounting in AI coding agents.

## 2. Why We Rebuilt From Scratch

Generic prompt-wrapped chatbots fail at Bazi and Liuyao due to **6 structural defects**:

1. **Calendar Hallucinations**: Guessing pillars without longitude True Solar Time, historical DST rollback, or minute-level solar term boundaries corrupts the Day, Hour, or Year pillar before reasoning even begins.
2. **Mechanical Element Counting**: Counting surface Wood/Fire/Earth/Metal/Water tokens while ignoring seasonal heat/cold/dryness/dampness (*Tiaohou*).
3. **Single-School Overfitting**: Applying rigid textbook slogans without checking pattern-breaking clashes or luck-cycle rescues.
4. **Two-Sided Hedging**: Outputting non-falsifiable mush like *"suitable for both steady employment and bold entrepreneurship."*
5. **Corporate Buzzword Soup & Sexagenary Riddles**: Leaving users with raw stem-branch jargon instead of concrete Gregorian years, months, and ages.
6. **Identical Fortune Slips for Identical Hexagrams**: Static databases hand two people who cast the same hexagram at the same minute the exact same text. Our live engine binds Liuyao moving-line elements directly to each individual's Bazi favorable/unfavorable gods — a surging Fire moving line signals a breakthrough for a Fire-favorable chart, yet warns of reckless burn for a Fire-averse chart.

## 3. Four Core Engineering Pillars

* **Four-Lineage Synthesis × 823-Assertion Release Gate**: Combines *Di Tian Sui*, *Qiong Tong Bao Jian*, *Zi Ping Zhen Quan*, and orthodox *Mangpai* work-structure chains, gated by 46 classical archetypes and 22 contest benchmark cases.
* **Quantitative Precision**: Translates abstract auspiciousness into dual-track A-tier wealth coordinates (e.g., `A7.2 ~ A7.7`), career track verdicts, and exact Gregorian calendar windows.
* **Dynamic Three-Coin × Personal Bazi Cross-Casting**: Evaluates Primary (surface deadlock), Nuclear (hidden subtext), and Changed (final trajectory) hexagrams against the user's natal Bazi chart in real time.
* **Dual-View Compiler × Developer-Blind Privacy**: Instant toggle between zero-jargon Plain Vernacular and full Classical Deduction, backed by zero browser storage, end-to-end envelope encryption, and one-click physical deletion on [baijingce.com](https://www.baijingce.com/?ch=github).

## 4. Quick Start (CLI / MCP / Skill)

Zero external runtime dependencies — runs on pure Python 3.10+ standard library.

```bash
git clone https://github.com/personalxz000001-debug/white-whale-bazi.git
cd white-whale-bazi

# Install via uv or pip
uv tool install --editable .
# or: pip install -e .

# 1. Catch uncalibrated wall-clock pillar flips (Urumqi + 1988 PRC DST)
ww-bazi compare-solar --date 1988-07-15 --time 00:30 --city 乌鲁木齐 --gender female

# 2. Render full Four Pillars, 10 Luck Cycles & 120-group Classical Canons
ww-bazi chart --date 1988-07-15 --time 00:30 --city 乌鲁木齐 --gender female

# 3. Cast Three-Coin Jing Fang Najia Liuyao plate
ww-bazi liuyao --date 2026-11-15 --time 14:20 --city 北京 --lines 7,8,9,7,6,8
```

### Mount as an MCP Server (Claude Desktop / Claude Code / Cursor / Antigravity)

```json
{
  "mcpServers": {
    "white-whale-bazi": {
      "command": "python3",
      "args": ["-m", "white_whale_bazi.mcp_server"],
      "env": {
        "PYTHONPATH": "/absolute/path/to/white-whale-bazi/src"
      }
    }
  }
}
```

Tools exposed:
* `calculate_true_solar_bazi`: Returns True Solar Time breakdown, calibrated vs. uncalibrated pillar diff, full Bazi chart, matched *Di Tian Sui* & *Qiong Tong Bao Jian* canons, and anti-hedging schema constraints.
* `cast_liuyao_hexagram`: Returns full Jing Fang Najia hexagram plate (Primary/Nuclear/Changed, Shi/Ying, Six Relatives, Six Beasts, Fushen, Xunkong) plus public-domain *Zhouyi* texts.

## 5. True Solar Time & Ephemeris Kernel

* **Orbital Solar Longitude (Year & Month Pillars)**: `solar_terms.py` solves geocentric apparent solar longitude (`0°–360°`) via truncated VSOP87D series + NASA `ΔT` + nutation & aberration, resolving all 24 solar terms in `UTC` within `±5s`.
* **Rotational Hour Angle (Day & Hour Pillars)**: `true_solar_time.py` strips 1986–1991 PRC DST (`-3600s` for mainland cities while exempting Hong Kong, Macau, and Taiwan) and IANA international DST, applies `4 min/deg` meridian offset, and adds Jean Meeus's Equation of Time (`-14m14s` to `+16m29s`), supporting both `23:00` and `00:00` Zi-hour rollover modes.

## 6. Standalone Offline HTML Demo

Open [`demo/index.html`](./demo/index.html) directly in any browser (`file://`). It runs 100% offline with zero external requests and zero browser storage, mirroring the Python kernel's astronomy, 120-group classical lookup, and Three-Coin Najia casting. It intentionally omits the proprietary four-lineage conflict adjudication and 15-page dual-mode PDF compiler hosted on [baijingce.com](https://www.baijingce.com/?ch=github).

## 7. Open-Source vs. Proprietary Boundary

| Capability | Local Open Kernel (`MIT`) | `baijingce.com` Online Engine |
| :--- | :--- | :--- |
| **True Solar Time & 1986–91 DST** | **100% Open** (400 offline cities + custom coords) | Full global GeoNames city database |
| **Minute-Level Bazi, Shensha & 10 Luck Steps** | **100% Open** | Synchronized + annual/monthly timing triggers |
| **Jing Fang Najia Liuyao & 64 Zhouyi Texts** | **100% Open** | Upgraded with **Personal Bazi × Moving-Line Fusion** |
| **Classical Knowledge Layer** | Public-domain *Di Tian Sui* (10) & *Qiong Tong* (120) | **Proprietary** 4-Lineage adjudication & 46 archetypes |
| **Benchmarks & Asset Quantification** | Open Anti-Hedging Schema & Ten Gods role glossary | **Proprietary** 823-assertion gate & A-tier wealth bounds |

## 8. Maintenance Cadence & Contributing

Sanitized astronomical edge cases, historical timezone fixes, and classical text errata are synced periodically from our production regression suite. See [CONTRIBUTING.md](./CONTRIBUTING.md) before opening Issues or Pull Requests. Never include real personal names or private third-party birth records in public issues.

## 9. License & Privacy Invariants

* **License**: Released under the [MIT License](./LICENSE). Classical quotes are sourced from public-domain editions of *Zhouyi*, *Di Tian Sui*, and *Qiong Tong Bao Jian*.
* **Zero Browser Storage**: Both `demo/index.html` and [baijingce.com](https://www.baijingce.com/?ch=github) enforce zero client-side storage.

## 10. About & Contact

* **Live Platform**: [baijingce.com](https://www.baijingce.com/?ch=github) (ICP Filing: 浙ICP备2026049940号-1)
* **Issues & Contributions**: See [CONTRIBUTING.md](./CONTRIBUTING.md), [GitHub Issues](https://github.com/personalxz000001-debug/white-whale-bazi/issues), and [GitHub Discussions](https://github.com/personalxz000001-debug/white-whale-bazi/discussions).
* **Updates**: Search **白鲸测** on Xiaohongshu / Douyin / WeChat Channels 🐳
