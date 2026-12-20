# FALTU Browser Bridge

Say a command to the companion; it reads and fills the form in **the Chrome tab you are on**.
No debug port, no special Chrome launch, no separate profile. Your normal logins just work.

```
Companion (PyQt6) ──ws://127.0.0.1:8765──> Chrome extension ──> active tab only
   scan / validate / review                  scan + 4 allowlisted actions
```

## One-time setup (about 2 minutes)

1. `pip install "websockets>=13"`
2. Chrome → `chrome://extensions` → turn on **Developer mode** → **Load unpacked** → choose the `extension/` folder.
3. Run `python bridge/browser_bridge.py --pair` once. The extension connects and is paired
   (saved to `~/.faltu/bridge_pair.json`; only that extension can connect afterwards).
4. From now on, start the bridge with the backend (see below). Chrome needs no restart, ever.

## Wire it into the companion's "Fill Form"

```python
bridge = BrowserBridge(on_event=audit_chain_append)      # reuse contracts/audit_chain.py
asyncio.create_task(bridge.serve_forever())               # in FastAPI lifespan

scan    = await bridge.scan()                             # 1. read active tab
actions = await map_fields_with_profile(scan, profile)    # 2. your Dot/LLM: fields -> profile values
actions.append(make_upload_action(resume_fid, resume_path, APPROVED_RESUME_DIR))
results = await bridge.apply(scan, actions)               # 3. validated + allowlisted fill
verify  = await bridge.scan()                             # 4. re-read, compare, build review modal
```

The review modal then shows the values read back in step 4 (not the values you intended to send).

## Safety built in

- **No Submit.** There is no click, navigate or submit action in the extension or the bridge.
- **Active tab only**, and `apply` refuses if the tab or site changed since the scan.
- **Localhost only**; only the paired extension's origin may connect (web pages cannot).
- Passwords, hidden fields and payment-style fields are never read or written.
- Consent / declaration checkboxes need `user_approved: true` from you.
- Uploads only from the approved resume folder, type-checked against the field's `accept`.
- Page text is untrusted data; the bridge returns it as data and never executes it.
- `stop` cancels between actions. Audit events contain no field values.

## Known limits (v0.1)

- Custom dropdowns (React-Select style, `role=combobox`) are reported as `custom_widgets` but not filled yet.
- Forms inside iframes or shadow DOM are not scanned yet.
- Sites that rebuild the form after each keystroke may reject set values; `apply` reports `ok: false` rather than pretending.
- Needs Chrome (or an Edge/Brave browser) with the extension loaded; Firefox is not supported.

## Next steps

1. Add the actions to your `computer_use/policy.py` allowlist (`browser.fill`, `browser.upload`) so the existing policy, StopSignal and audit chain govern them.
2. Custom-dropdown support, then iframe support.
3. Post-submit monitor: after you click Submit, call `scan()` and report success only on a confirmation message.
