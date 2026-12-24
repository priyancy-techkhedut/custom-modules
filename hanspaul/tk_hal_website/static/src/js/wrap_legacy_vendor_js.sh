#!/usr/bin/env bash
# Run this from inside static/src/js/ (or edit JS_DIR below).
# Wraps each listed legacy vendor file so its own `typeof define` check
# always sees `undefined`, regardless of what Odoo's module_loader.js
# does with the global `define` elsewhere on the page -- fixes the
# "url.indexOf is not a function" / "Cannot read properties of
# undefined (reading 'prototype')" family of errors for good, no matter
# whether the file is loaded via the manifest or via loadJS(). Safe to
# run more than once -- it skips files already wrapped.

set -euo pipefail
JS_DIR="."

FILES=(
  isotope.js
  scrollbar.js
  jquery.bootstrap_touchspin.js
  jquery.fancybox.js
  jquery.nice_select.min.js
  owl.js
  wow.js
  appear.js
  parallax_scroll.js
  nav_tool.js
  product_filter.js
  progresscircle.js
  time_count.js
  validation.js
)

MARKER="/* __define_shadowed__ */"

for f in "${FILES[@]}"; do
  path="$JS_DIR/$f"
  if [ ! -f "$path" ]; then
    echo "SKIP (not found): $f"
    continue
  fi
  if head -c 200 "$path" | grep -qF "$MARKER"; then
    echo "SKIP (already wrapped): $f"
    continue
  fi
  tmp="$(mktemp)"
  {
    echo "$MARKER"
    echo "(function(){"
    echo "var define; // local shadow, see comment at top of this file"
    cat "$path"
    echo ""
    echo "})();"
  } > "$tmp"
  mv "$tmp" "$path"
  echo "WRAPPED: $f"
done

echo "Done."
