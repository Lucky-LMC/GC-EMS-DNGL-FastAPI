# Project Map

## Source Documents

- `需求文档.md`: requirement specification and acceptance criteria.
- `开发文档.md`: implementation conventions and delivery phases.

## Technology Defaults

- Python 3.11+
- FastAPI
- SQLAlchemy
- Pydantic
- SQLite for development
- MySQL 8.0+ for production or integration
- uv for dependency and command execution
- Static HTML/CSS/JavaScript for the initial management UI

## Phase Defaults

- P0: project scaffold, auth, database models, equipment, tags, mock EMS data, dashboard, static pages.
- P1: ranking, demand analysis, equipment details, energy rates, CSV export, MySQL compatibility.
- P2: spotcheck, inspection, submission order workflows.
- P3: PV monitoring, energy-saving analysis, stronger permissions, deployment optimization.

## Module Map

- `auth`: login, JWT, users, roles.
- `base`: spaces, energy types, energy rates, electricity fee parameters.
- `tpm`: equipment tree, equipment archive, equipment tags.
- `ems`: current, voltage, power, demand, electricity, statistics.
- `cmms`: inspection plans, inspection orders, feedback, spotcheck items, submission orders.
