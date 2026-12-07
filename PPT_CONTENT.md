# IntentOS — SNH'26 WD-05

## 1. The idea
An intent-native operations workspace: users state an outcome instead of navigating a maze of pages.

## 2. Problem
Conventional websites expose menus and forms. Users must translate goals into clicks, searches, filters and navigation.

## 3. Solution
IntentOS interprets a goal, identifies relevant records, constructs a workflow, checks permissions, asks for approval, executes against app data and verifies the outcome.

## 4. Architecture
Browser UI → Flask API → intent interpreter → workflow planner → permission gate → application data services → SQLite → verification and audit log.

## 5. Demonstrations
Product comparison; failed-payment investigation; previous-month report; order hold/release with persisted-state verification.

## 6. Safety
Read-only and state-changing steps are distinguished. Every step is permission-checked. Mutations require approval. Order state is re-read after update. Unsupported requests and blocked actions are visible and logged.

## 7. Technology
Python, Flask, SQLite, HTML, CSS and JavaScript. The prototype uses transparent rule-based intent parsing; it does not claim a trained AI model.

## 8. Scope and next steps
The prototype demonstrates the full intent-to-execution loop on seeded records. Production integration would connect authenticated users and real catalogue, payment, reporting and order APIs with hardened security and audit retention.
