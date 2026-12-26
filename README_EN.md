English | [中文](README.md)

# Systematic UI, Art Direction & Frontend Craft Diagnosis Skill (`bruce-ui-diagnosis` v2.0)

A comprehensive UI/UX critique, art-direction calibration, accessibility auditing, and frontend craft refinement skill for AI coding agents — compatible with Antigravity, Claude Code, Codex, Cursor, zcode, workbuddy, OpenClaw, and other agent runtimes.

Version 2.0 pairs **Dual Profiling (`P1–P4` Functional Profiles × `A1–A4` Aesthetic Archetypes)**, an orthogonal **4-Layer × 12-Axis model**, and a **2D Severity Calibration Matrix** with two zero-dependency measurement engines: a **WCAG 2.x + APCA ($L_c$) dual-track contrast & brand-tinted neutral generator** (`contrast.py`) and a **CSS Color 4 / occlusion / media-distortion / macro-grid browser auditor** (`dom_audit.js`).

## Installation

Send the following prompt to your AI coding agent:

```text
Help me install this skill: https://github.com/bruc3van/bruce-ui-diagnosis
```

Or clone directly into your agent's `skills` directory (zero build steps, zero `pip` or `npm` packages required):

| Agent Client | Skills Directory |
| --- | --- |
| Claude Code | `~/.claude/skills/` |
| Antigravity / Codex / zcode / workbuddy / OpenClaw | `~/.agents/skills/` |

```bash
# Claude Code
git clone https://github.com/bruc3van/bruce-ui-diagnosis ~/.claude/skills/bruce-ui-diagnosis

# Antigravity / Codex / other agents
git clone https://github.com/bruc3van/bruce-ui-diagnosis ~/.agents/skills/bruce-ui-diagnosis
```

On Windows, replace `~` with `$HOME` (PowerShell) or `%USERPROFILE%` (CMD).

## v2.0 Architecture

### 1. Dual Pre-Audit Calibration: Functional Profiles × Aesthetic Archetypes

Locking both dimensions prevents dogmatic false positives across product categories and preserves distinct brand personalities instead of flattening every UI into generic minimalist SaaS:

| Dimension | Categories | Calibration Role |
| --- | --- | --- |
| **Functional Profiles**<br>*(Density & Ergonomics)* | **P1** Marketing & Brand · **P2** High-Density Productivity & Admin (permits structured `11–16px` `1px`-step type ladder) · **P3** Long-Form Reading & Docs (`40ic`/`65ch`) · **P4** Mobile Touch Native & Web (bottom-third thumb zone, `44pt`, safe areas, `≥16px` inputs) | Adapts density, hit-target, and leading baselines |
| **Aesthetic Archetypes**<br>*(Art Direction)* | **A1** Rational Minimalist · **A2** Editorial & Typographic (high-contrast serifs, asymmetric left-hanging rails) · **A3** Expressive & Consumer (`60-30-10` dual/analogous palettes, tactile radii) · **A4** Technical / Avant-Garde (exposed modular grid rules, monospace metadata contrast) | Protects intentional art direction while enforcing L1 accessibility floors |

### 2. The Orthogonal 4-Layer × 12-Axis Matrix

| Layer | Theoretical Basis | 12 Orthogonal Axes | Scoring & Gate Rule |
| --- | --- | --- | --- |
| **L1 Accessibility & Usability Floor** | Visual physiology, Fitts's Law, assistive semantic tree | **L1.1** Dual-Track Contrast (WCAG + APCA, worst gradient stop, `≥3:1` UI boundaries)<br>**L1.2** Target Reachability, Zero Z-Index Occlusion & Error Prevention<br>**L1.3** Keyboard Focus & Semantic Outline | **Non-negotiable floor**: no brand exemption; severe core-path blockers trigger P0 and cap total score at `2.5` |
| **L2 Hierarchy & Interaction Cost** | Interaction-cost minimization, Gestalt proximity, Hick's Law | **L2.1** Single Primary CTA & **Flow/Field Subtraction (Progressive Disclosure)**<br>**L2.2** Micro Proximity & **Macro Vertical Alignment Rails**<br>**L2.3** Narrative Flow, Cross-Page Promise Continuity & Microcopy | **Structural core**: primary locus for Top 1 root causes |
| **L3 Visual Craft & System Order** | Typographic physics, optical compensation, perceptual color harmony | **L3.1** Modular Type Scales, Line Breaking, x-Height & CJK-Latin Mixing<br>**L3.2** **Brand-Tinted Neutrals**, `60-30-10` Balance, Dark Elevation & $r=R-p$<br>**L3.3** Optical Centering, **Zero Media Aspect-Ratio Distortion** & `4px` Grid | **Craft layer**: separates functional UIs from refined systems |
| **L4 Dynamic States & Engineering** | State-machine completeness, response-time psychology, rendering pipeline | **L4.1** 10-State Interactive Completeness & 3-Way Empty States<br>**L4.2** Purposeful Motion, Core Web Vitals & Font `size-adjust` CLS Protection<br>**L4.3** Responsive Structural Reflow & i18n/RTL Expansion | **Resilience layer**: governs runtime & edge-case stability |

### 3. 2D Severity Matrix (Eliminating Cliff-Edge False Caps)

Issues are graded along **Business Criticality (Core Task Path vs. Auxiliary Zone) × Deviation Magnitude (Severe Failure vs. Marginal Drift)**: a `2.5:1` hero subtitle or occluded checkout CTA is **P0** (`≤ 2.5` cap), whereas a `3.8:1` footer copyright line is graded **P2** craft refinement without artificially tanking an otherwise `4.5`-rated design.

## Standalone Measurement Engines (Zero Dependencies)

### 1. WCAG 2.x + APCA Dual-Track Contrast & Tinted-Neutral CLI (`scripts/contrast.py`)

Natively parses `#hex`, `rgb()/rgba()`, `hsl()/hsla()`, `oklab()`, and `oklch()`, outputs both WCAG 2.x ratios and polarity-aware APCA $L_c$ values, recommends hue-preserving OKLCH/Hex colors, and generates 11-step brand-tinted neutral scales:

```bash
# Dual-track check (WCAG >= 4.5 & APCA |Lc| >= 60) + OKLCH hue-preserving recommendation
python scripts/contrast.py "oklch(0.72 0.04 255)" "#FFFFFF" --suggest --target 4.5 --apca-target 60

# Composite translucent foreground + element opacity over backdrop
python scripts/contrast.py "rgba(15, 23, 42, 0.55)" "#F8FAFC" --opacity 0.9 --suggest

# Generate an 11-step (50-950) OKLCH brand-tinted neutral palette with light/dark dual-track ratios
python scripts/contrast.py --tinted-neutrals "oklch(0.55 0.18 255)"

# Batch check multiple pairs (use | between foreground and background)
python scripts/contrast.py --batch "#9CA3AF|#FFFFFF" "#6B7280|#FFFFFF" "hsl(220 15% 38%)|#121212" --suggest

# Emit structured JSON
python scripts/contrast.py "#8E95A2" "#FFFFFF" --target 3.0 --suggest --json
```

### 2. Browser DOM, Occlusion, Media & Macro-Grid Auditor (`scripts/dom_audit.js`)

Inject via Playwright `page.evaluate`, Chrome DevTools MCP `evaluate_script`, or browser DevTools console:

- **CSS Color 4 & Gradient Extremes**: Offscreen `1×1 <canvas>` normalizes `oklch`, `color-mix`, and `display-p3`; extracts all CSS gradient stops to evaluate **worst-stop contrast** alongside APCA $L_c$.
- **Visual Accident Detections**:
  - `occlusionIssues`: Hit-tests interactive control centers via `document.elementFromPoint` to catch fixed headers, chat widgets, or z-index collisions blocking clicks;
  - `mediaIssues`: Detects stretched/squashed `<img>` elements (`naturalWidth/naturalHeight` vs. rendered ratio without `object-fit: cover`) and upscaled low-res bitmaps on high-DPR screens;
  - `nearMissAlignments`: Clusters macro vertical alignment rails and flags `3–14px` near-miss left-edge offsets;
  - Also covers `< 3.0:1` control boundaries (WCAG 1.4.11), `.sr-only` filtering, dark root canvas inference, hit-target sizes, inverted heading margins, Latin descender clipping, unscaled inline `<code>`, and non-concentric nested border radii.

### 3. Zero-Mock Integration Tests & Packaging

```bash
# Run zero-mock E2E tests (CLI dual-track/tinted-neutrals + doc commands + local HTTP server + headless browser)
python tests/run_integration_tests.py

# Validate frontmatter/links and build .skill and .zip release archives
python scripts/package_skill.py
```

## Project Structure

```text
bruce-ui-diagnosis/
├── SKILL.md                              # v2.0 main instructions, dual-profile router, 2D severity & 4×12 matrix
├── skill.json                            # Skill metadata (v2.0.0)
├── LICENSE                               # MIT License
├── README.md                             # Chinese documentation
├── README_EN.md                          # English documentation
├── references/
│   ├── core-framework-4x12.md            # Dual profiling, 2D severity matrix, 4×12 rules & Brand Intent Protocol
│   ├── art-direction-and-grids.md        # A1-A4 archetypes, macro alignment rails, modular scales & tinted neutrals
│   ├── typography-craft.md               # Typographic physics, CJK-Latin mixing, line breaking & font CLS
│   ├── anti-patterns.md                  # 4 generative degradation mechanisms & engineering anti-patterns
│   ├── patterns-forms-data.md            # Form field subtraction, data tables, KPIs & Okabe-Ito colorblind-safe palette
│   ├── calibration-benchmarks.md         # Non-issue exemptions & 9 multi-scenario/marginal benchmark cases
│   ├── workflows-and-templates.md        # Codebase dual-path loop, multi-page funnel continuity & report template
│   └── award-evaluation.md               # Creative award evaluation (Awwwards / Webby / FWA)
├── scripts/
│   ├── contrast.py                       # WCAG + APCA dual-track contrast, OKLCH recommender & tinted-neutral CLI
│   ├── dom_audit.js                      # Browser DOM, gradient-stop, occlusion, media & macro-grid auditor
│   └── package_skill.py                  # Link/metadata validator & archive builder
├── evals/
│   └── evals.json                        # 12 standardized cross-scenario evaluation prompts
└── tests/
    ├── fixtures/                         # Real HTML fixtures (visual-accident page & refined dark baseline)
    └── run_integration_tests.py          # Zero-mock end-to-end integration test suite
```

## Standards & Acknowledgments

- **Web & Accessibility Standards**: W3C WCAG 2.2, APCA (Accessible Perceptual Contrast Algorithm 0.0.98G-4g), W3C Requirements for Chinese Text Layout (`clreq`), W3C CSS Color 4 / Text 4 / Fonts 4.
- **Platform Guidelines & Usability Research**: Apple Human Interface Guidelines (HIG), Google Material Design 3, Jakob Nielsen's 10 Usability Heuristics, NN/g Response Time Limits, Core Web Vitals.
- **Color Science, Visualization & Typography Literature**: Björn Ottosson (*OKLab / OKLCH*), Masataka Okabe & Kei Ito (*Color Universal Design*), Matthew Butterick (*Practical Typography*), Oliver Reichenstein (*Web Design is 95% Typography*), Cuvii (*Notes on UI Typography*).

## License

[MIT License](LICENSE) © 2026 bruc3van
