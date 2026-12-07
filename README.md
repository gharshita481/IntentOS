# IntentOS — SNH'26 WD-05

IntentOS is an intent-driven operations workspace, not a chatbot overlay. A user states an outcome; the application interprets it, creates an ordered workflow, checks permissions, waits for approval, executes against application records, verifies the resulting state and records an audit trail.

## Run on Windows
1. Extract this ZIP.
2. Open the extracted `WebIntentOS_WD05` folder in VS Code. `app.py` and `requirements.txt` must be visible directly in the Explorer.
3. Open Terminal and run:
   ```powershell
   py -m pip install -r requirements.txt
   py app.py
   ```
4. Visit http://127.0.0.1:5000
5. Stop with Ctrl+C.

If requirements.txt is not found, run `dir`. If you see a nested `WebIntentOS_WD05` folder, run `cd WebIntentOS_WD05` and retry.

## Demonstrations
- Compare the Field Notes Backpack, Weekender Carryall and Metro Daypack
- Find why payment PAY-24081 failed
- Prepare a report using last month's data
- Put order ORD-7106 on hold
- Release order ORD-7106 to processing

## WD-05 mapping
- Intent interpretation: supported natural-language goals and reference extraction.
- Workflow generation: ordered, human-readable action plan.
- Permission validation: role matrix checked for every action.
- Execution: Flask endpoints read/update SQLite application records.
- Failure handling: unsupported intent clarification, missing record warnings and permission blocks.
- State verification: fresh database read after order changes.
- Audit trail: persistent workflow runs and individual step events.

## Roles
Operations Manager, Finance Analyst, Sales Associate, Viewer. Switch roles in the top-right to test blocked actions. A Sales Associate cannot access payment operations; Viewer is read-only.

## Honest scope
Intent parsing is transparent rule-based logic, not a trained ML model or external LLM. Payment retry is simulated and recorded locally; no real payment provider or money movement is connected. The role switcher is a demo mechanism, not production authentication. Production use would require authenticated identity, managed roles, CSRF protection, secure secrets and real service integrations. Sample records are seeded into SQLite and persist locally.
