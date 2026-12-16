# DealSense Phase 5.25 local demo

Verified 16 December 2026 in D:\sinchu\dealsence-integration on feature/multi-account-demo, based on 66d690c.

## Start the three processes

Run each command in a separate PowerShell terminal from the integration root.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\start-audience-api.ps1
npm.cmd --prefix frontend run start:dealsense
npm.cmd --prefix frontend run start:social
```

The backend at localhost:8000 prompts for the existing local audience signing secret when DEALSENSE_AUDIENCE_SECRET is absent. The integration pair lives in `.local/audience-development/integration`. Keep the other startup script for its separate live-demo databases.

Open [enterprise login](http://localhost:3001/login), [creator collaborations](http://localhost:3001/creator/collaborations) and [simulated Instagram](http://localhost:3000). Use separate private browser contexts for simultaneous roles. The local file `private/demo_accounts_credentials.csv` contains 30 DealSense passwords and 15 independent Instagram passwords. The NTFS ACL allows only the workstation user. Keep the file private.

## Provisioning and recovery

From the integration root, with other database writers stopped during initial creation, run the following in order.

```powershell
.\.venv\Scripts\python.exe -m backend.scripts.multi_demo
.\.venv\Scripts\python.exe -m backend.scripts.multi_demo --follow-up
```

The first command verifies an existing installation without changing its rows. The second checks for the optional fourth comment on each account and skips an already recorded round. A missing or mismatched identity, manifest conflict or partial feedback set stops publication. Investigate conflicting rows and retain the original protected CSV. Never reset the pair to retry. Failures before publication leave disposable work folders under the protected timestamped directories. A machine crash between linking the CSV and committing SQLite can require operator reconciliation of that CSV against the staged pair.

The operator script builds isolated copies, exercises FastAPI through TestClient with local sessions and CSRF, and uses the existing creator provisioning and monitoring worker services. Passwords use the application's Argon2 verifier. Synthetic profile statistics, three posts per creator and their SVG title cards are local fixtures. Likes and followers are simulated counters. Engagement derives from mean post likes divided by followers. Native comments use authenticated fictional peer accounts. The API checks listing, ownership, links, saved results, offer budgets and state transitions. The SQL publication step compares all original business rows under a paired rollback-journal transaction, imports new rows and checks integrity and foreign keys. It omits temporary sessions, link challenges and rate limits. The follow-up advances one notification position per new creator. No migration, schema, scoring or authentication changes. The React entry route now recognizes direct creator collaboration links.

The initial verified backup and per-table counts are under `.local/audience-development/phase525-20261216-094707`. The publication baseline is `.local/audience-development/phase525-20261216-094917-912802`. The pre-follow-up backup is `.local/audience-development/phase525-20261216-100936-184279`. Each directory holds core.sqlite and sim.sqlite. The original 121 profiles, 349 posts, 938 legacy comments, three promotions, six runs and StudyNest campaign were retained. Invitation 1 remains SENT, unread, with no assignment.

## Saved scenarios

Each organization owns one promotion with brief version 1 and a campaign named after the brand followed by Launch. The campaign and invitation share the numeric ID shown below. Each creator has a matching Instagram username, three posts and four native comments across those posts. All active and completed rows have accepted invitations. The creator shown is the highest eligible result and recipient in every row.

| Owner | Org ID and brand | Creator (ID) | Niche | Promotion ID and title | Run | Rank / score | Campaign and invite ID | State |
|---|---|---|---|---|---|---|---|---|
| ananya_b | 2 DewMint | megha_s (122) | Beauty and Skincare | 4 DewMint Cloud SPF 50 | 7 | 1 / 78.0 | 2 | Ready, sent |
| rahul_k | 3 RepStreet | arjun_r (123) | Fitness | 5 RepStreet Flex Training Tee | 8 | 1 / 68.0 | 3 | Ready, sent |
| priya_m | 4 SilkLane | kavya_p (124) | Fashion | 6 SilkLane Indigo Kurta Set | 9 | 1 / 81.1 | 4 | Ready, sent |
| aditya_s | 5 PixelDock | rohan_g (125) | Gaming | 7 PixelDock Pulse Controller | 10 | 1 / 63.7 | 5 | Ready, declined |
| neha_r | 6 GrainJoy | diya_n (126) | Nutrition | 8 GrainJoy Millet Breakfast Mix | 11 | 1 / 78.1 | 6 | Ready, declined |
| varun_p | 7 RoamKit | nidhi_t (127) | Travel | 9 RoamKit Transit 28L | 12 | 1 / 74.6 | 7 | Active, pending task |
| sneha_k | 8 ApertureBay | akash_v (128) | Photography | 10 ApertureBay Carbon Tripod | 13 | 1 / 75.5 | 8 | Active, pending task |
| kiran_m | 9 LearnArch | shreya_a (129) | Education | 11 LearnArch Data Basics Course | 14 | 1 / 71.7 | 9 | Active, pending task |
| pooja_s | 10 RoomLeaf | ishita_h (130) | Home and Lifestyle | 12 RoomLeaf Modular Oak Shelf | 15 | 4 / 72.1 | 10 | Active, submitted |
| manoj_r | 11 CircuitPeak | vivek_d (131) | Technology | 13 CircuitPeak USB C Hub | 16 | 1 / 66.3 | 11 | Active, submitted |
| divya_p | 12 PageCove | tanvi_b (132) | Book Reviews | 14 PageCove Monsoon Stories | 17 | 1 / 66.1 | 12 | Active, changes requested |
| sanjay_k | 13 LoopKind | harini_e (133) | Sustainability | 15 LoopKind Steel Lunch Kit | 18 | 1 / 70.7 | 13 | Active, changes requested |
| rithika_n | 14 PawTrail | naman_p (134) | Pet Care | 16 PawTrail Soft Grooming Brush | 19 | 1 / 68.6 | 14 | Active, approved |
| harsha_v | 15 ChordLab | sahil_m (135) | Music | 17 ChordLab Studio USB Mic | 20 | 1 / 74.4 | 15 | Active, approved |
| swathi_r | 16 RidgeRun | tejas_o (136) | Outdoor Adventure | 18 RidgeRun Alpine Trek Poles | 21 | 1 / 75.6 | 16 | Completed, approved |

All 15 runs used MiniLM and TF-IDF on the full 116-profile active Instagram pool before assignments. Each had 18 eligible results. RoomLeaf's top three overall were IDs 100, 83 and 91 with scores 74.9, 74.0 and 72.3. Their niche components exceeded Ishita's 50.9 but all three lacked a matching live connection. Ishita ranked fourth overall and first eligible. Subsequent availability and new briefs may change rankings.

## Analytics and evidence

There are 15 campaigns, five ready, nine active and one completed. The three pending offers reserve INR 10,650. Two were declined. Ten accepted offers commit INR 65,250 against INR 243,000 in total budgets. INR 167,100 remains unallocated. The ten tasks comprise three pending, two submitted, two awaiting revision and three approved including the completed collaboration. Submitted references are simulated example.org URLs. No actual payments, revenue or ROI are represented.

The monitoring workflow used zero history, explicit simulated creator approval, a separate seven-day enterprise release per grant and the existing worker. Runs 1 through 15 returned insufficient evidence. Each had two relevant signals and an uncertain review question. Runs 16 through 30 each processed four authorized observations, including a further interest comment. All reached the minimum of three relevant signals. All returned 14.62 because the fictional intent mix was identical. This is a workflow demonstration with limited evidence. Legacy comments remain excluded. Expired or revoked access may prevent later snapshot reads. Invitations also have real ten-day response deadlines.

## Verification

The three new backend tests passed, including full provisioning and a byte-identical second run on disposable copies. The original backend suite passed 155 tests using a populated disposable simulator and PHASE1_TEST_PAIR. The first unconfigured creator-pool test returned 500. The React suite passed 39 tests across 13 suites with a 30-second timeout after earlier timeouts. The optimized React build succeeded. Edge verified ananya_b's analytics and megha_s's direct inbox on a restarted copy. Fresh snapshot checks covered all 45 logins, owner and inbox isolation, creator comparisons and all five exports per enterprise. Cross-owner edits and analytics reads returned 403. Browser checks sampled two accounts. The existing live server was offline during provisioning.

```powershell
$env:PHASE525_BACKUP = (Resolve-Path .local/audience-development/phase525-20261216-094917-912802).Path
.\.venv\Scripts\python.exe -m pytest backend/tests/test_multi_demo.py -q
$env:CI = 'true'
npm.cmd --prefix frontend test -- --watchAll=false --runInBand --testTimeout=30000
```

## Twelve-minute walkthrough

1. Spend two minutes signing in as ananya_b and opening the DewMint brief and saved run 7.
2. Spend two minutes comparing candidate scores, evidence and eligibility. Switch to pooja_s for the fourth-ranked overall and first eligible recipient in run 15.
3. Spend two minutes viewing megha_s's simulated posts and pending invitation in a separate creator window. Leave the offer pending.
4. Spend three minutes comparing ishita_h's submission, tanvi_b's revision request and tejas_o's completed collaboration.
5. Spend three minutes with swathi_r reviewing budget allocation, the two demand snapshots and the overview export. Keep StudyNest untouched.
