# Memory Log

---
id: 1
type: feature
title: "Implement REST API authentication"
session_id: ""
timestamp: "2026-05-09T10:59:16"
facts:
  - "Using JWT tokens with 24h expiry"
  - "Token refresh endpoint at /auth/refresh"
concepts:
  - "authentication"
  - "JWT"
files_read:
  []
files_modified:
  []
---

Added JWT-based authentication to the REST API. Tokens expire after 24 hours and can be refreshed via /auth/refresh endpoint.

---
id: 2
type: bugfix
title: "Fix null pointer in user profile endpoint"
session_id: ""
timestamp: "2026-05-09T10:59:29"
facts:
  - "Root cause: missing null check on optional fields"
concepts:
  []
files_read:
  []
files_modified:
  []
---

User profile endpoint crashed when optional fields were null. Added null-safe access patterns and defensive defaults.

---
id: 3
type: feature
title: "Add pagination to list endpoints"
session_id: ""
timestamp: "2026-05-09T11:17:44"
facts:
  - "Default page size: 20"
  - "Max page size: 100"
concepts:
  - "pagination"
  - "API design"
files_read:
  []
files_modified:
  []
---

Implemented cursor-based pagination for all list endpoints. Returns Link headers for previous/next pages.

---
id: 4
type: decision
title: "Choose PostgreSQL over MongoDB"
session_id: ""
timestamp: "2026-05-09T13:22:34"
facts:
  - "Need relational integrity for user-data associations"
  - "Team has more SQL experience"
concepts:
  []
files_read:
  []
files_modified:
  []
---

Decided to use PostgreSQL as the primary database. Relational integrity and team expertise were the deciding factors.

---
id: 5
type: feature
title: "File-based test"
session_id: ""
timestamp: "2026-05-09T14:54:35"
facts:
  []
concepts:
  []
files_read:
  []
files_modified:
  []
---

Verified file-based storage works correctly without ChromaDB.
