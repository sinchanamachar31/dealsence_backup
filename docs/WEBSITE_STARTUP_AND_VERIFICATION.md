# Website startup and verification

Verified 16 December 2026 on feature/multi-account-demo in D:\sinchu\dealsence-integration.

## Start or check the website

From any Windows PowerShell directory run:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "D:\sinchu\dealsence-integration\scripts\start-dealsense-complete.ps1"
```

Open [DealSense](http://localhost:3001/login), [creator collaborations](http://localhost:3001/creator/collaborations), [simulated Instagram](http://localhost:3000/), [API documentation](http://127.0.0.1:8000/docs) or [health](http://127.0.0.1:8000/health). Use localhost consistently for the two browser sites.

The launcher uses the project virtual environment, starts npm run start:dealsense and npm run start:social from frontend, and binds to loopback. It checks dependencies, existing files, expected schema, ports including bound sockets, OpenAPI, docs, database health and the two compiled React site identifiers. A repeated invocation from a different working directory verified the same three processes. The launcher exits with the servers running. Conflicting services are left alone. Logs are in the owner-only ignored directory .local/startup-private. The launcher supports DEALSENSE_AUDIENCE_SECRET and provisions a persistent local random key when absent. This machine had no configured secret in the launch environment. Earlier cookies may require signing in again. Keep that directory private.

## Failure and repair

With neither a .env nor database overrides, the original simulation engine used `sqlite:///./.local/dealsense-data/dealsense_sim.dev.db` and core used `sqlite:///./.local/dealsense-data/dealsense_core.dev.db`. SQLAlchemy resolved them against the shell working directory. From the project root their parent D:\sinchu\dealsence-integration\.local\dealsense-data did not exist. Both engine connections reproduced sqlite3.OperationalError, unable to open database file. FastAPI entered the legacy initialization path because the audience runtime was not configured. Two failed reloaders for this exact worktree remained, one holding port 8000 in Bound state. After confirming their command lines, project paths, lack of workers and absence of a listener, I stopped those reloaders. Node deprecation notices were unrelated.

The new web defaults use the existing prepared pair below. Both files and their parent exist and accepted SQLite read/write opens and writer reservations. Paths resolve relative to the project module before engine creation.

- D:\sinchu\dealsence-integration\.local\audience-development\integration\sim.sqlite (1,032,192 bytes at backup)
- D:\sinchu\dealsence-integration\.local\audience-development\integration\core.sqlite (9,175,040 bytes at backup)

The integration path checks for missing, empty, mismatched or unusable databases. No empty replacement, seed, migration or global AI weight change was needed. The two root .db snapshots remain separate. Direct FastAPI lifespan startup from another directory returned healthy with the same absolute paths. The managed server runs without reload.

## Files changed in this repair

- backend/core/web_startup.py resolves local web configuration, validates the existing SQLite pair and loads signing configuration.
- backend/main.py selects web configuration before router imports and checks both database connections in /health.
- backend/tests/test_web_startup.py covers directory independence, missing and invalid databases, defaults and mismatches.
- scripts/start-dealsense-complete.ps1 starts, reuses and verifies services.
- docs/WEBSITE_STARTUP_AND_VERIFICATION.md records these results.

The existing Phase 5.25 working changes and untracked export were retained. No Git commit or push.

## Backup and preservation

The verified snapshot and per-table count files are in `D:\sinchu\dealsence-integration\.local\startup-20261216-104101`. Both writers were reserved before SQLite backup. Source and destination inventories matched, including integrity and foreign key checks.

The final comparison matched every core table and schema object. All simulation data matched except session and rate-limit tables. My browser test interception missed the three demo sign-ins, so ananya_b, ishita_h and megha_s signed into the live API. This added two core sessions and one social session and updated rate limits. Every prior session remained present. No passwords or business records changed. The promotion and engagement writes used a separate snapshot.

Baseline and final business counts include 136 creators, 394 posts, 938 legacy comments, 60 native comments, 16 enterprises, 116 listings, 18 promotions, 21 saved matches with 2,091 results, 16 campaigns, 16 invitations, 10 assignments and 10 deliverables. StudyNest Campus Launch, DealSense Partner Brands, yashaswi_g and sinchana_m (121) remain intact. Invitation 1 is SENT, unread and unassigned.

## Verification results

- HTTP 200 on all three roots, /docs, /openapi.json and /health. The backend reported both databases connected and audience_runtime true. The 103 OpenAPI paths include platform login, promotions, AI, campaigns, inbox, demand and analytics.
- Headless Edge loaded the running npm sites. Enterprise login reached the dashboard, promotion form, saved matching, Campaign Manager, Audience Demand Intelligence, analytics and report center. Creator login showed RoomLeaf and its submitted deliverable. The creator workspace opened Ishita's profile. Creator requests for enterprise ownership returned the expected 403. Simulated Instagram signed in and rendered Megha's three posts, 8,400 followers and three thumbnails.
- On an isolated copy, the linked core and social accounts both identified creator 122. The marketplace listed megha_s, two comments loaded for post 350, a like succeeded and a disposable promotion was created. The tests exercised invitation and deliverable transitions. No live invitation was changed.
- Live recommendation requests evaluated 116 active profiles. Hybrid returned semantic similarity 0.4541 and TF-IDF 0.3642 on the first result with an explanation. Explicit TF-IDF returned 0.3642 without a semantic score. The regression suite exercises embedding cache refresh, forced inference failure, fallback and recovery. Saved run 7 returned a leading score of 78.0 on the snapshot.
- The authorized demand summary for run 16 returned 14.62. All 105 persisted intent signals across the initial and follow-up analyses use monitoring. All 938 legacy comments remain excluded. The creator-links endpoint reports a static monitoring flag. Use the separate monitoring grant workflow and demand authorization checks for consent status.
- DewMint analytics matched one promotion, one campaign, one pending invitation, one run, 116 results and 18 eligible candidates. Cross-enterprise and creator analytics access returned 403. Financial and reporting regression tests passed. No payments or revenue were synthesized.

## Tests and remaining limitations

The backend suite ran on disposable SQLite files with PHASE1_TEST_PAIR and PHASE525_BACKUP configured. The first run passed 159 of 160. One temporary SQLite CREATE TABLE failed with a disk-full error on the system temporary volume. After setting TEMP and TMP to the protected D: work folder, all 17 Instagram integration tests and three startup tests passed, including one added after the full run. These results are from separate runs. Free space on C: was about 393 MiB when checked. The issue can recur for tools using that volume.

React passed 39 tests in 13 suites using npm test -- --watchAll=false --runInBand --testTimeout=30000 with CI enabled. The production DealSense build compiled successfully into .local/startup-build. Development logs include nonblocking Node, webpack and Browserslist warnings. The launcher checks the current Create React App development bundle format. A change of bundler may require updating the site check.
