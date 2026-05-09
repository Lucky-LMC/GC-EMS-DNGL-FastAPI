---
name: gc-ems-ui-builder
description: Build or modify static HTML/CSS/JavaScript management pages for GC-EMS-DNGL-FastAPI. Use for OpenClaw-oriented data display, login pages, dashboard pages, equipment/tag CRUD screens, monitoring parameter pages, energy ranking, fee-rate pages, API integration from browser JavaScript, and frontend verification.
---

# GC EMS UI Builder

## Required Context

Before UI work, read:

- `需求文档.md` section 10 for page requirements.
- `开发文档.md` sections 7, 9, and 12 for API conventions, page priorities, and development phases.
- `references/ui-map.md` for page-level guidance.

## UI Rules

1. Build the actual OpenClaw-oriented data display and CRUD management experience first; do not create a marketing landing page.
2. Keep the first phase lightweight: static HTML/CSS/JavaScript served by FastAPI.
3. Use dense, utilitarian dashboard layouts suitable for repeated operational use.
4. Every table page must support pagination, query reset, loading state, and error display.
5. Every mutation action must show success or failure feedback.
6. Dashboard and chart pages must expose date range and equipment/space filters when relevant.
7. Use the API response format documented in `开发文档.md`.
8. Keep text from overflowing buttons, cards, tables, and narrow mobile layouts.

## Page Priority

P0:

- Login
- Home dashboard
- Equipment archive
- Equipment tags
- Monitoring parameters

P1:

- Energy ranking
- Demand analysis
- Fee-rate management
- Data export

P2:

- Inspection management
- Spotcheck management
- Submission orders

## Verification

- Start the FastAPI app when UI routes or static assets change.
- Use browser screenshots or DOM checks for important layout changes.
- Verify API errors are visible in the UI.
