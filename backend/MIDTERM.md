# evma • Backend demonstration

Use a local PostgreSQL development database only. From backend with the project's Python environment run:

    python -m scripts.setup_local
    python -m pytest -q
    python -m scripts.create_organizer
    python -m uvicorn app.main:app --reload

Create the organizer once. Choose a private test password. No existing account is promoted. In a second terminal in backend run:

    python -m scripts.demo

This calls the actual localhost API. It leaves a new published event, two synthetic accounts and two decisions per run. Only use synthetic data. The example chooses the highest score in the demo script. The API always requires an explicit organizer decision. For interactive review use http://127.0.0.1:8000/docs and authorize with a login token. Switch accounts via Swagger Logout and Authorize. All dates need explicit offsets. Event and role PATCH expect all form fields. Use catalog IDs from /api/skills and /api/interests. Demo assumes original seed IDs 1 and 2.

## Evidence to collect

| Requirements | Evidence | Boundary |
|---|---|---|
| FR-01, FR-02 | Registration, login, profile updates, refreshed skill-based scores | Domain check only, no mailbox confirmation |
| FR-03, FR-04 | Draft visibility, publication, owner edits, capacity, cancellation | Edit roles before publication. Endpoints expose remaining seats |
| FR-05 | Two pending applications, duplicate prevention, owner decisions, volunteer status | One submission per person per role, even after rejection. Cancellation preserves historical decisions and removes active assignment |
| FR-06 | Compare scores and filter candidates in tests/test_matching.py | Proof of concept on pending applicants only |
| FR-07, FR-12 | Accepted applications appear as assignments. Only the event owner reviews | Partial. Cross-event scheduling, reassignment and administrator UI are outside this release |

This is backend evidence. Compare each original acceptance criterion to your own results before claiming any percentage. Record date, commit, expected and actual status and evidence link. Keep the original project scope in the denominator. For PA2 disclose AI-assisted implementation and tests, and document your review and any changes.

## Matching assumptions

The organizer calls GET /api/roles/{rid}/matches before deciding. A candidate must have all mandatory skills and a single weekly availability interval covering the complete single-day role in campus time (UTC+05). All applicants remain visible for manual review. Rank by percentage descending then application ID ascending. Matching uses the current profile.

- 60 points times fraction of required and preferred skills held.
- 25 points times fraction of role interests shared.
- 15 points for case-insensitive keyword presence in free-text experience.
- Omit empty criteria and divide by active possible points. With no criteria eligible applicants tie at 100.

These provisional weights are unvalidated. The demo uses skill 1 required and 2 preferred, interest 1 and keyword campus. Dana gets 60 + 25 + 15. Sam gets 30 + 25 + 15. A match percentage measures rule fit, not model accuracy. Evaluate later against a skills-only baseline and human rankings. Do not use real personal records in a presentation.
