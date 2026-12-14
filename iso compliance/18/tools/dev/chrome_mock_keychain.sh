#!/bin/bash
# Headless Chrome for Odoo tours on macOS, without the Keychain (use: ODOO_BROWSER_BIN=<this file>).
# A fresh test profile reads its cookie key ("Chrome Safe Storage") from the Keychain on the first Network.setCookie;
# that read can stall for longer than Odoo's 10 s timeout and fail a tour before its first step.
exec "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --use-mock-keychain "$@"
