# Documentation Standard — Per-folder README.md

<!-- Purpose: defines the mandatory README.md template and contribution rules
     that apply to every folder in this repository. -->

## Purpose

Every folder in `spsems-backend` must contain a `README.md` following the four-section template defined in this document. The goal is to make every folder self-describing: a reader arriving at any folder can immediately understand what it does, which HTTP endpoints it owns, which client screens it serves, and where to find related material.

---

## Mandatory folders

A `README.md` is required in every folder listed below. This list grows as phases introduce new folders; the phase that creates the folder is responsible for adding its `README.md`.

```
spsems-backend/
├── apps/
│   ├── README.md
│   └── <domain>/                     # e.g. accounts, institutions, projects
│       ├── README.md
│       ├── services/
│       │   └── README.md
│       ├── selectors/
│       │   └── README.md
│       ├── api/
│       │   └── README.md
│       ├── migrations/
│       │   └── README.md
│       ├── tests/
│       │   └── README.md
│       ├── auth/                      # where applicable
│       │   └── README.md
│       └── templates/                 # where applicable
│           └── README.md
├── config/
│   ├── README.md
│   ├── settings/
│   │   └── README.md
│   └── tests/
│       └── README.md
├── docs/
│   ├── README.md
│   ├── api/
│   │   └── README.md
│   └── runbooks/
│       └── README.md
├── scripts/
│   ├── README.md
│   ├── db/
│   │   └── README.md
│   ├── load/
│   │   └── README.md
│   └── backup/
│       └── README.md
└── .github/
    └── workflows/
        └── README.md
```

---

## Mandatory template

Every `README.md` must contain the following four sections in this order. Do not omit or rename sections; add sub-sections under `## Others` as needed.

```markdown
# <folder-name>/

## Purpose

<One or two sentences describing what this folder contains and what it is
responsible for. State its boundaries clearly — what it does NOT own.>

---

## Endpoints

<List every HTTP endpoint owned by code in this folder using the table below.
Write "None" if the folder contains no views or URL patterns.>

| Method | Path | Description |
|--------|------|-------------|
| GET    | /api/v1/example/ | Short description |

---

## Related screens

<Map each endpoint or feature to the client screen(s) that consume it.
Use the sub-tables below. Write "None" if no client screens apply.>

### Next.js web

| Screen | Route | Endpoints used |
|--------|-------|----------------|
| Example screen | `/example` | `GET /api/v1/example/` |

### Flutter mobile

| Screen | Endpoints used |
|--------|----------------|
| Example screen | `GET /api/v1/example/` |

---

## Others

<Non-HTTP modules, background tasks, management commands, signals, settings
keys, related folders, and anything else a reader needs to understand this
folder's role in the system.>
```

---

## Contribution rules

1. **New folder:** the commit that creates the folder must also add a `README.md` following the template above.
2. **New or changed endpoint:** update the `## Endpoints` table in the folder's `README.md` and in the parent app `README.md` in the same commit.
3. **New or changed model, setting, task, or screen integration:** update the `## Others` section (and `## Related screens` if applicable) in the same commit.
4. **Folder rename or deletion:** update every `README.md` that references the old path in the same commit.
5. **Parent app `README.md`:** the app-level `README.md` (e.g. `apps/accounts/README.md`) must summarise all endpoints and screens owned by that app, aggregating across its sub-folders.

Non-compliance blocks PR approval; reviewers must check that every folder introduced or modified in a PR has an up-to-date `README.md`.
