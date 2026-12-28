from pathlib import Path
import hashlib

path = Path("web/app.js")
s = path.read_text(encoding="utf-8")
replacements = [
    (
        "  async function refresh() {\n    const state = await apiGet('/api/state');",
        "  async function refresh(opts) {\n    const state = await apiGet('/api/state');",
    ),
    (
        "    pruneState();\n    render();\n  }",
        "    pruneState();\n    if (!opts || !opts.deferRender) render();\n  }",
    ),
    (
        "  async function boot() {\n    try { await refresh(); }\n    catch (e) {\n      $('#app').innerHTML = `<div class=\"boot-screen\"><div class=\"boot-mark\">!</div><div class=\"boot-text\" style=\"max-width:420px;text-align:center;line-height:1.6\"><b>OpenCPS could not load.</b><br>${esc(e.message)}<br><br>Start the server with <code>python3 app.py</code> and reload this page.</div></div>`;\n      return;\n    }\n    try {",
        "  async function boot() {\n    // Keep the opening splash on screen for at least 4 seconds while the app loads.\n    const minSplash = new Promise((resolve) => setTimeout(resolve, Math.max(0, 4000 - performance.now())));\n    let loadError = null;\n    try { await Promise.all([refresh({ deferRender: true }), minSplash]); }\n    catch (e) { loadError = e; await minSplash; }\n    if (loadError) {\n      $('#app').innerHTML = `<div class=\"boot-screen\"><div class=\"boot-mark\">!</div><div class=\"boot-text\" style=\"max-width:420px;text-align:center;line-height:1.6\"><b>OpenCPS could not load.</b><br>${esc(loadError.message)}<br><br>Start the server with <code>python3 app.py</code> and reload this page.</div></div>`;\n      return;\n    }\n    render();\n    try {",
    ),
]
for old, new in replacements:
    if old not in s:
        raise SystemExit("Patch target not found: " + old[:70])
    s = s.replace(old, new, 1)
path.write_text(s, encoding="utf-8")
expected = "1377ddfcce06f4037282cc52e5199e7dad3e9ad2ad130db518f45e69323b183b"
actual = hashlib.sha256(path.read_bytes()).hexdigest()
if actual != expected:
    raise SystemExit(f"app.js hash mismatch: {actual}")
print("Patched web/app.js:", actual)
