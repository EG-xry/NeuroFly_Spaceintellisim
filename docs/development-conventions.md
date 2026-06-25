# FruitFly Project Development Conventions

> This document captures the **standard development workflow** distilled from the hands-on work on M1-M11, ready to apply directly in future development.

---

## 1. Adding a Biologically-Aligned Module (Standard 7 Steps)

The complete implementation flow for each Mxx module, **strictly in this order**:

### Step 1 · Write the export script

```
scripts/export_xxx.py
```

- Extract the target neurons and synapses from `data/connectome/walk_small.pt` (or the whole-brain `connections.csv`)
- Output `sis-pc/app/xxx_data.js` in the format `window.XXX = { ... };`
- Include: a neuron array (with `root_id`/`cell_type`/`side`/`phase`, etc.) plus an edge array `[src, dst, w]`
- Print a summary before exporting (neuron count / synapse count / grouping) to ease acceptance

```bash
.venv/bin/python scripts/export_xxx.py
```

### Step 2 · Syntax-check the data file

```bash
node --check sis-pc/app/xxx_data.js && echo "OK"
```

### Step 3 · Implement the class in core.js

```
sis-pc/app/core.js
```

- Class name: `ConnectomeXxx`
- Constructor: `constructor(data)` → parse `data.neurons` / `data.edges` → build a sparse table
- Core methods: depending on module function (e.g. `encode()` / `drive()` / `update()` / `summary()`)
- Software fallback: if no data, set `this.ok = false`; the caller checks `if (xxx.ok)`
- At the end, add the new class name to both the `window.SIS` object and `module.exports`

```bash
node --check sis-pc/app/core.js && echo "OK"
```

### Step 4 · Integrate into app.js

```
sis-pc/app/app.js
```

- Instantiate in the initialization section (near the top `let state = {...}`):
  ```js
  const xxx = window.XXX ? new SIS.ConnectomeXxx(window.XXX) : null;
  ```
- Call it inside `tick()` or `updateGraphActivation()` (inserted at the correct location for the module's function)
- Add a status line in `initConnectomeCard()`: `cnXxx.textContent = ...`

### Step 5 · Update index.html

```
sis-pc/app/index.html
```

- `<script>` load order: data file → core.js → other modules
  ```html
  <script src="xxx_data.js?v=<ts>"></script>
  ```
- Add a status line to the connectome card in the sidebar:
  ```html
  <div>Mxx name: <span id="cnXxx">-</span></div>
  ```
- If a new top-bar button is needed, follow the existing styling

### Step 6 · Verify the golden guard (must pass)

```bash
node scripts/verify_golden.js
```

The output must be: `golden verification passed: current implementation matches the frozen gold standard within tolerance`, with **5/5** all green.

> **Principle**: A new module must be an additive branch and must not modify the dynamics parameters of the CX/MB/PFL3 main path.

### Step 7 · git commit + update the development log

```bash
git add <all changed files>
git commit -m "feat: Mxx module-name brief description (core data scale)"
```

Add a new HEAD entry at the **top** of [`docs/development-log.md`](development-log.md), in the format:

```markdown
## HEAD · YYYY-MM-DD HH:MM · feat: Mxx module-name description

- **Biological basis**: ... (neuron types / synaptic pathway)
- **Data**: export_xxx.py → N neurons / E synapses → xxx_data.js
- **[`core.js ConnectomeXxx`](../sis-pc/app/core.js)**: core method description
- **Integration**: how it is integrated in app.js
- **Does not break golden**: verify **5/5 guard** passes
- **Files**: X changed (list of file names)
```

---

## 2. Golden Reference Management

### When to Re-Freeze the Golden

**Re-run `gen_golden_reference.js` only in the following cases**:
- You intentionally modified the core dynamics parameters of CX/MB/PFL3 (e.g. PEN gain, MB learning rate)
- You fixed a known dynamics bug and accept the new behavior

```bash
node scripts/gen_golden_reference.js # re-freeze, overwriting data/golden/cx_golden.json
node scripts/verify_golden.js # immediately verify self-consistency
```

### Must Verify After Every Change

Before any PR/commit that modifies `core.js`:
```bash
node scripts/verify_golden.js
# exit code 0 = pass, 1 = fail (needs investigation)
```

### Tolerance Standards (Gate 0 exit)

| Metric | Tolerance |
|---|---|
| CX heading | < 1.0° |
| CX coherence | < 0.02 |
| CX bump16 | < 0.05 |
| MB valence | < 0.02 |
| PFL3 steer_cmd | < 0.02 |

---

## 3. Python Export Script Conventions

### Environment

```bash
.venv/bin/python scripts/export_xxx.py # always use .venv (includes torch/numpy/scipy)
```

### Script Structure Template

```python
#!/usr/bin/env python3
"""
export_xxx.py - Mxx module-name
Extract data from walk_small.pt / connections.csv → xxx_data.js
"""
import sys, json, math
from pathlib import Path

ROOT = Path(__file__).parent.parent
DATA = ROOT / "data/connectome"
OUT_JS = ROOT / "sis-pc/app/xxx_data.js"
OUT_JSON = ROOT / "sis-pc/app/xxx.json"

try:
    import torch
    HAVE_TORCH = True
except ImportError:
    HAVE_TORCH = False

def main():
    # 1. Load data
    # 2. Filter target neurons
    # 3. Build edge array
    # 4. Print summary
    # 5. Write out JS + JSON
    data = { "neurons": [...], "edges": [...], "meta": {...} }
    with open(OUT_JS, "w") as f:
        f.write(f"window.XXX = {json.dumps(data)};\n")
    with open(OUT_JSON, "w") as f:
        json.dump(data, f)
    print(f"export complete: {len(neurons)} neurons / {len(edges)} edges")

if __name__ == "__main__":
    main()
```

### Notes
- `root_id` must be stored as a **string** (18-digit integers exceed the JS safe-integer range)
- Weight normalization (`wmax = max(|w|)`) goes in the export, not in core.js
- Phase (`phase`) is in radians, range `[-π, π]`

---

## 4. JS Dynamics Class Conventions (core.js)

### Class Structure Template

```javascript
// ============================================================
// ConnectomeXxx -- real v783 Xxx circuit (brief description)
// ============================================================
class ConnectomeXxx {
  constructor(data) {
    this.ok = !!(data && data.neurons && data.edges);
    if (!this.ok) return;
    // Parse neurons
    this.n = data.neurons.length;
    // Build sparse edge table (aggregated by dst)
    this.inEdges = Array.from({length: this.n}, () => []);
    let wmax = 1e-6;
    for (const [s, d, w] of data.edges) {
      this.inEdges[d].push([s, w]);
      wmax = Math.max(wmax, Math.abs(w));
    }
    this.wscale = 1 / wmax;
    // State arrays
    this.act = new Float32Array(this.n);
  }

  // Core method
  update(input) {
    if (!this.ok) return;
    // ...
  }

  summary() {
    return { /* debug info */ };
  }
}
```

### Key Conventions
- `this.ok` guard: every method checks `if (!this.ok) return;` on its first line
- Weights are normalized via `this.wscale` (stable dynamics)
- State arrays use `Float32Array` (memory efficiency)
- **Do not modify** the main path of existing classes (keep golden unchanged)

---

## 5. Documentation Update Conventions

### Must Update at the End of Every Development Session

| File | Update content |
|---|---|
| [`docs/development-log.md`](development-log.md) | HEAD entry (steps, files, verification results) |
| [`docs/MEMORY.md`](MEMORY.md) | Most recent git-history entries + status changes |

### Update at Major Milestones

| File | Trigger condition |
|---|---|
| [`README.md`](../README.md) | New runnable feature / module completed |
| [`sis-pc/app/README.md`](../sis-pc/app/README.md) | New module / file-structure change |
| [`scripts/README.md`](../scripts/README.md) | New script |
| [`SpaceIntelliSim/README.md`](../SpaceIntelliSim/README.md) | Roadmap node completed |

---

## 6. Commit Message Conventions

```
type: brief description (core quantitative info)

types:
  feat - new feature / new module
  fix - bug fix
  docs - documentation update
  chore - build/cleanup (rename/delete/dependency)
  refact - refactor (no functional change)
```

Examples:
```
feat: M9 SelfMotion PFN self-motion velocity encoding layer (real PFN→hΔ 710 edges)
fix: fix spectral-embedding phase nondeterminism (fixed ARPACK initial vector)
docs: update README ×2 - M1-M11 all complete, file structure/module table synced
chore: rename rebuild/ → rebuild-flygm/ (clearly identify the FlyGM reproduction branch)
```

---

## 7. Pre-Development Checklist

Before starting any new feature, run:

```bash
# 1. Confirm the repo is clean
git status

# 2. Confirm golden currently passes
node scripts/verify_golden.js

# 3. Confirm core.js syntax is correct
node --check sis-pc/app/core.js

# 4. Review current status
cat docs/MEMORY.md
```

---

## 8. Common Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `verify_golden` heading deviation 179° | Modified CX/MB/PFL3 main-path parameters | Roll back, or re-freeze golden |
| `ConnectomeDynamics` has no bump | Spectral-embedding phase nondeterminism | In `export_cx_dynamics.py`, fix ARPACK `v0 + sign` |
| New module `this.ok = false` | Data file not loaded | Check the `<script>` order in index.html |
| JS integer precision loss | 18-digit `root_id` exceeds the safe range | Store as a string on export |
| CX fixed-point quantization collapse | Recursive accumulation of firing-rate noise | CX state registers must use float32 |
