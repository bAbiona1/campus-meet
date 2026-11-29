# Collaborative guest planning

Create a normal plan, name the participant cards, then use **Invite** or **Save shared draft**. The creator occupies slot 0 as organiser. Other slots remain unassigned until their invitation is explicitly accepted. Display names are not identities. Sharing from a loaded saved result creates a separate draft after confirmation; it does not assign historical participants or alter that snapshot.

Copy the participant-specific link. It uses a random token in the URL fragment; SQLite stores its hash. Links expire after seven days. Replacement revokes the previous link; unclaimed links can also be revoked. Preview GET requests never claim a slot. An existing/new guest must press Accept invitation. A guest can occupy only one slot in a meeting, and an already-claimed slot cannot be reassigned by opening another invitation.

Each person edits and applies only their own name/start/availability/modes. Ready means valid personal inputs have been saved. The organiser controls shared options, invitations and explicit calculation. Ordinary non-invited planning remains available. Members can read only joined shared meetings and their journeys; unrelated organiser history stays private. Permission checks, cookie expiry, Origin/CSRF checks and version checks are enforced on the server.

Edits before tracking preserve the published result and mark it stale. Only the organiser can explicitly recalculate, creating a new stored publication. Stale or historical publications cannot start tracking as the current plan. Once anyone starts, all planning inputs lock server-side; different requirements need a new plan. Conflicts retain local fields for review and retry.

Track uses server-derived itinerary stages: consecutive walking/access steps together, waiting with its scheduled ride. Each endpoint confirmation records **one genuine stage event** plus its idempotency/coverage receipt. Intermediate timestamps are not invented. Original checkpoint events remain historical events; a partially reported legacy stage stays partial until its remaining endpoint is reported. Original/Leave later selection stays separate and locks for that person at start. Subsequent forecasts use the existing projection rules from the reported endpoint; no replacement vehicle is invented. Final actual arrival remains frozen. Technical details show the original steps, sources and genuine events.

Visible Plan/Meet/Track pages refresh compact status approximately every 15 seconds; hidden tabs and unrelated screens do not poll. Status reads neither calculate routes nor write state. Selected transit snapshots are retained and fetched only when the timing choice changes. Changed tracking cards are patched while retaining focus, open details, scroll and unsaved personal inputs. Full technical histories are fetched only for explicit detail inspection.

## Storage and API

`collaboration.py` implements membership, draft versions and stage definitions; `database/collaboration.sql` adds five tables. `store.initialize` backs up an existing database before the one-time additive migration. No inventory import/reset is performed. All 19 existing sessions, 27 progress records, the guest record and every original table were verified unchanged. Ownerless records remain private. See `output/review/collaboration-20261129/migration.json` for the exact backup.

- `GET/POST /api/shared`: joined meeting list / explicit draft creation.
- `GET /api/shared/{id}` and `/status`: member state / compact status.
- `POST /api/shared/{id}/{personal|options|members|invitations|calculate|delete}`: role-checked writes using the current `version`.
- `GET /api/invitations/{token}` previews; `POST .../accept` explicitly binds the guest.
- Existing session reads support membership; `/api/sessions/{id}/status` is compact. Progress adds `action: stage` plus the server-issued `stage_id`; client-supplied ranges/timestamps are ignored. Duplicate stage delivery is idempotent.

The solver, objectives, calendars, network, costs and original route reconstruction are unchanged. Verification: **36 focused backend tests passed**, four paired desktop/mobile collaboration groups, six affected existing usability groups, and three final state checks. Existing SQLite ResourceWarnings remain recorded. No unrelated routing suite or production calculation was run.

Restart the old server with Ctrl+C, run `py -3 -B server.py` in this Copilot folder, then Ctrl+F5. The working migration is already complete; do not import/reseed. Invitees must reach the same running server: localhost/loopback links are local-only. Hosting/network configuration was not performed. Guest access still has no recovery or cross-device account. No Supabase or deployment was introduced.
