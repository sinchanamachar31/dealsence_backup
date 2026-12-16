"""Offline Phase 5.25 fixture builder. Only publish() writes the integration pair."""
import csv
import json
import os
import secrets
import shutil
import sqlite3
import subprocess
import time
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / ".local/audience-development"
LIVE = BASE / "integration"
CSV = ROOT / "private/demo_accounts_credentials.csv"
A = "/api/accounts/"
E = "/api/enterprise/"
C = E + "campaigns"
ORIGIN = "http://localhost:3001"
DATA = """ananya_b|DewMint|Skincare|Cloud SPF 50|megha_s|Beauty and Skincare|Pune|sunscreen layering,white cast comparison,hydrating morning routine
rahul_k|RepStreet|Fitness Apparel|Flex Training Tee|arjun_r|Fitness|Delhi|squat technique,breathable gym wear,strength circuits
priya_m|SilkLane|Ethnic Fashion|Indigo Kurta Set|kavya_p|Fashion|Jaipur|festive draping,block print kurtas,ethnic outfit styling
aditya_s|PixelDock|Gaming Accessories|Pulse Controller|rohan_g|Gaming|Mumbai|controller latency,gameplay highlights,compact gaming setups
neha_r|GrainJoy|Healthy Food|Millet Breakfast Mix|diya_n|Nutrition|Mysuru|millet recipes,balanced breakfasts,meal prep
varun_p|RoamKit|Travel Backpacks|Transit 28L|nidhi_t|Travel|Kochi|cabin packing,backpack fit,weekend itineraries
sneha_k|ApertureBay|Photography Gear|Carbon Tripod|akash_v|Photography|Chennai|long exposure,tripod stability,night photography
kiran_m|LearnArch|Educational Courses|Data Basics Course|shreya_a|Education|Bengaluru|online courses,spreadsheet practice,exam revision
pooja_s|RoomLeaf|Home Decor|Modular Oak Shelf|ishita_h|Home and Lifestyle|Hyderabad|small room styling,shelf organization,rental decor
manoj_r|CircuitPeak|Consumer Electronics|USB C Hub|vivek_d|Technology|Noida|laptop accessories,dual displays,desk productivity
divya_p|PageCove|Books|Monsoon Stories|tanvi_b|Book Reviews|Kolkata|short fiction,Indian literature,book club picks
sanjay_k|LoopKind|Sustainable Products|Steel Lunch Kit|harini_e|Sustainability|Surat|reusable lunch boxes,plastic free swaps,low waste habits
rithika_n|PawTrail|Pet Products|Soft Grooming Brush|naman_p|Pet Care|Indore|coat care,pet grooming,dog accessories
harsha_v|ChordLab|Music Equipment|Studio USB Mic|sahil_m|Music|Goa|home recording,microphone placement,acoustic guitar
swathi_r|RidgeRun|Outdoor Sports Gear|Alpine Trek Poles|tejas_o|Outdoor Adventure|Dehradun|trekking poles,hiking equipment,trail preparation"""
ROWS = [line.split("|") for line in DATA.splitlines()]


def check(ok, message):
    if not ok:
        raise RuntimeError(message)


def configure(folder):
    sim = (folder / "sim.sqlite").as_posix()
    core = "sqlite:///" + (folder / "core.sqlite").as_posix()
    os.environ.update(DEALSENSE_DB_MODE="sqlite", SIM_DATABASE_URL="sqlite:///"+sim,
                      CORE_DATABASE_URL=core, DEALSENSE_DATABASE_URL=core,
                      DEALSENSE_AUDIENCE_DB=sim, DEALSENSE_AUDIENCE_HTTP="loopback",
                      DEALSENSE_AUDIENCE_SECRET=secrets.token_urlsafe(40),
                      DEALSENSE_AUDIENCE_ORIGINS=ORIGIN, CORS_ORIGINS=ORIGIN,
                      DEALSENSE_PRELOAD_AI="false", HF_HUB_OFFLINE="1",
                      TRANSFORMERS_OFFLINE="1", DEALSENSE_EMBEDDING_CACHE_PATH=str(folder/"cache.npz"))


def client(app):
    from fastapi.testclient import TestClient
    return TestClient(app, base_url=ORIGIN, client=("127.0.0.1", 5000),
                      headers={"Origin": ORIGIN, "X-DealSense-Intent": "account-action"})


def call(user, path, data=None, csrf=None, method="POST"):
    while True:
        r = user.request(method, path, json=data, headers={"X-CSRF-Token": csrf} if csrf else {})
        if r.status_code != 429:
            break
        time.sleep(61 - time.time() % 60)
    if not r.is_success:
        raise RuntimeError((method, path, r.status_code, r.text[:220] if not path.startswith(A) else "account error"))
    return r.json()


def content(db, i, cid, city, topics):
    followers = 8400 + (i * 7129) % 46000
    total = 0
    for j, topic in enumerate(topics):
        likes = round(followers * (.021 + ((i*13+j*17) % 53)/1000))
        total += likes
        intro = ["My quick guide to", "What surprised me about", "Three ways to approach"][j]
        caption = f"{intro} {topic} in {city}. Which detail would you test next? #{topic.title().replace(' ','')} #SimulatedDemo"
        db.execute("""INSERT INTO sim_content(creator_id,content_slug,media_type,category,thumbnail_path,
            caption,views,likes,comments_count,posted_at) VALUES(?,?,?,?,?,?,?,?,?,?)""",
            (cid, f"demo525-{cid}-{j}", "post", topic, f"/static/demo525/{i}-{j}.svg",
             caption, likes*(5+j), likes, 0, (datetime.now(timezone.utc).replace(tzinfo=None)-timedelta(days=16-j*6+i%4)).isoformat(" ")))
    db.execute("""UPDATE sim_creators SET follower_count=?,engagement_rate=?,audience_location=?,
        audience_age=? WHERE id=? AND data_source='local_demo_registration'""",
        (followers, round(total/3/followers,5), json.dumps({city:42+i,"Other India":58-i}),
         json.dumps({"18-24":31+i,"25-34":49-i,"35+":20}),cid))


def people(folder, app):
    from backend.scripts.phase1_admin import maintain
    from backend.services.demand_sources import REQUIRED
    users = []
    with sqlite3.connect(folder/"sim.sqlite") as db:
        for i, (owner, brand, category, product, artist, niche, city, tags) in enumerate(ROWS):
            print("Registering", artist, owner, flush=True)
            for name, role in [(artist,"creator"),(owner,"enterprise")]:
                user = client(app)
                password = secrets.token_urlsafe(24)
                info = call(user,A+"core/register",dict(username=name,password=password,role=role))
                user.headers["X-CSRF-Token"] = info["csrf"]
                social = ""
                display = name.replace("_"," ").title()
                if role == "creator":
                    social = secrets.token_urlsafe(24)
                    cid = call(user,A+"demo/creator",dict(display_name=display,niche=niche,
                               core_password=password,social_password=social))["creator_id"]
                    token = call(user,A+"social/login",dict(username=name,password=social))["csrf"]
                    challenge = call(user,A+"link/start",dict(creator_id=cid,password=password))
                    call(user,A+"link/confirm",dict(challenge=challenge["challenge"]),token)
                    link = db.execute("SELECT id FROM creator_links WHERE creator_id=?", (cid,)).fetchone()[0]
                    req = call(user,f"/api/monitoring/core/links/{link}/requests",
                               dict(scopes=sorted(REQUIRED),history_days=0))["request_id"]
                    grant = call(user,f"/api/monitoring/social/links/{link}/requests/{req}/decision",
                                 dict(approve=True,history_days=0),token)["grant_id"]
                    content(db,i,cid,city,tags.split(","))
                    db.commit()
                    artist_client = user
                else:
                    eid = call(user,E+"enterprises",dict(company_name=brand,industry=category,target_categories=niche))["id"]
                users.append(dict(username=name,password=password,role=role,display_name=display,
                    organization_or_niche=niche if social else brand,account_id=info["id"],
                    instagram_username=artist if social else "",instagram_password=social,
                    paired_account=owner if social else artist,promotion=brand+" "+product,campaign=brand+" Launch"))
            yield artist_client, user, cid, eid, token, grant
    check(maintain(folder,"provision")==15,"Unexpected listing count")
    with (folder/CSV.name).open("x",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=users[0])
        writer.writeheader()
        writer.writerows(users)
def stage():
    folder = BASE / datetime.now().strftime("phase525-%Y%m%d-%H%M%S-%f")
    folder.mkdir()
    who = subprocess.check_output(["whoami"],text=True).strip()
    subprocess.run(["icacls",str(folder),"/inheritance:r","/grant:r",who+":(OI)(CI)F"],check=True)
    work = folder/"work"
    work.mkdir()
    for name in ("core.sqlite","sim.sqlite"):
        with closing(sqlite3.connect((LIVE/name).as_uri()+"?mode=ro",uri=True)) as src, closing(sqlite3.connect(folder/name)) as dst:
            src.backup(dst)
            check(dst.execute("pragma integrity_check").fetchall()==[("ok",)] and
                  not dst.execute("pragma foreign_key_check").fetchall(),"Invalid backup")
            counts = {t:dst.execute("SELECT count(*) FROM "+t).fetchone()[0]
                      for t, in dst.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            (folder/(name+".json")).write_text(json.dumps(counts))
        shutil.copyfile(folder/name,work/name)
    return work

def get(u,path):
    return call(u,path,method="GET")


def login(app, path):
    with path.open() as f:
        rows = list(csv.DictReader(f))
    check(len(rows)==30,"Incomplete manifest")
    users = {}
    for row in rows:
        u = client(app)
        name = row["username"]
        def sign(platform, password):
            return call(u,A+platform+"/login",dict(username=name,password=password))
        info = sign("core",row["password"])
        check(info["id"]==row["account_id"],"Account mismatch")
        u.headers["X-CSRF-Token"] = info["csrf"]
        token = sign("social",row["instagram_password"])["csrf"] if row["instagram_password"] else None
        users[name] = u, token
    return users


def prepare(folder,app,pairs):
    from backend.services import observation_worker
    from backend.scripts.demand_release import record
    runtime = app.state.audience_runtime
    for i,(artist,owner,cid,eid,token,grant) in enumerate(pairs):
        _,brand,category,product,_,niche,city,tags = ROWS[i]
        topics = tags.split(",")
        call(artist,A+f"demo/creators/{cid}/profile",dict(niche=niche,secondary=[category,city],
             interests=topics),token,"PUT")
        record(folder,eid,"monitoring",grant,"Phase 5.25 fictional creator approval "+grant)
        with closing(sqlite3.connect(folder/"sim.sqlite")) as db:
            posts = db.execute("SELECT id FROM sim_content WHERE creator_id=? ORDER BY id",(cid,)).fetchall()
        for j, question in enumerate(["How much does {} cost?", "Where can I buy {}?", "Can you review {}?"]):
            peer,_,_,_,peer_token,_ = pairs[(i+j+1)%len(pairs)]
            call(peer,f"/api/community/content/{posts[j][0]}/comments",
                 dict(text=question.format(brand+" "+product)),peer_token)
    for _ in range(6):
        observation_worker.tick(runtime,runtime.monitoring)


def match(folder,pairs):
    results = []
    for i,(artist,owner,cid,eid,token,grant) in enumerate(pairs):
        name,brand,category,product,handle,niche,city,tags = ROWS[i]
        topics = tags.split(",")
        title = brand+" "+product
        objective = f"Show {title} in a practical {topics[i%3]} post for first-time buyers."
        brief = dict(enterprise_id=eid,title=title,product_name=title,category=category,
            product_description=f"{title} is a simulated {category.lower()} launch for people exploring {tags}.",
            product_keywords=topics,preferred_creator_niches=[niche],target_locations=[city],
            target_audience=dict(interests=topics),campaign_objective=objective,campaign_budget=8500+i*1100,
            compensation_model="flat_fee",flat_fee=3200+i*350,commission_pct=0,min_demand_score=0)
        pid = call(owner,E+"promotions?unique_name=true",brief)["id"]
        path = f"promotions/{pid}/briefs/1/runs"
        check(pairs[i-1][1].put(E+f"promotions/{pid}?expected_version=1",json=brief).status_code==403,"Edit isolation")
        demand = call(owner,E+"demand/"+path,dict(source="monitoring"))
        rid = call(owner,E+path,dict(source="instagram_backend",limit=200))["id"]
        rows = get(owner,E+f"runs/{rid}/results?size=200")["results"]
        target = next(x for x in rows if x["sim_creator_id"]==cid)
        best = next(x for x in rows if x["assignment_eligible"])
        check(target["assignment_eligible"],"Recipient unavailable")
        result = dict(owner=name,artist=handle,eid=eid,cid=cid,pid=pid,rid=rid,rank=target["rank"],
                      score=target["match_score"],best=best["sim_creator_id"],pool=len(rows),
                      demand=demand["status"],authorized=demand["authorized_count"],result=target["id"])
        print(result,flush=True)
        results.append((brief,result))
    return results


def campaigns(pairs,results):
    today = datetime.now(timezone.utc)
    end = (today+timedelta(days=28)).date().isoformat()
    for i,(brief,r) in enumerate(results):
        artist,owner,cid,eid,_,_ = pairs[i]
        tasks = [dict(kind="post",description=brief["campaign_objective"],due_date=end)]
        campaign = call(owner,C,dict(name=ROWS[i][1]+" Launch",objective=brief["campaign_objective"],
            requirements="Original simulated product demonstration with disclosure and one revision.",
            promotion_id=r["pid"],brief_version=1,start_date=today.date().isoformat(),end_date=end,
            currency="INR",budget=brief["campaign_budget"],deliverables=tasks))["id"]
        root = C+f"/{campaign}"
        call(owner,root+"/state/READY")
        iid = call(owner,root+"/invitations",dict(result_id=r["result"],fee=brief["flat_fee"],
            terms="Fictional fixed fee on approval. No real payment.",deliverables=tasks,
            deadline=(today+timedelta(days=10)).isoformat()))["id"]
        url = C+f"/invitations/{iid}/"
        call(owner,url+"send")
        if i>=3:
            call(artist,url+("decline" if i<5 else "accept"))
        if i>=5:
            call(owner,root+"/state/ACTIVE")
        if i>=8:
            task = get(artist,C+"/inbox")["invitations"][0]["tasks"][0]["id"]
            item = C+f"/deliverables/{task}/"
            call(artist,item+"submit",dict(reference=f"https://example.org/demo/{r['artist']}/{campaign}"))
            if i>=10:
                call(owner,item+"review",dict(status="CHANGES_REQUESTED" if i<12 else "APPROVED",
                     feedback="Add a comparison with the previous version." if i<12 else "Disclosure and demonstration approved."))
            if i==14:
                call(owner,root+"/state/COMPLETED")
        inbox = get(artist,C+"/inbox")["invitations"]
        check([x["id"] for x in inbox]==[iid],"Inbox mismatch")
        check(all(x["id"]!=iid for x in get(pairs[i-1][0],C+"/inbox")["invitations"]),"Inbox leak")
        q = f"?enterprise_id={eid}"
        check(pairs[i-1][1].get(E+"analytics"+q).status_code==403,"Analytics leak")
        stats = get(owner,E+"analytics"+q)
        m = stats["metrics"]
        check(m["promotions"]==m["sent"]==1 and m["accepted"]==int(i>=5)
              and m["pending"]==int(i<3) and m["completed"]==int(i==14),"Analytics mismatch")
        check(owner.get(E+"analytics/reports/overview"+q).is_success,"Export")
        r.update(campaign=campaign,invitation=iid,status=inbox[0]["status"],metrics=m,financials=stats["financials"])
        print("Campaign",campaign,r["status"],flush=True)

def protected(db):
    check(db.execute("SELECT status,assignment_id FROM core.campaign_invitations WHERE id=1 AND campaign_id=1 AND sim_creator_id=121").fetchone()==("SENT",None)
          and db.execute("SELECT read_at FROM core.campaign_notifications WHERE id=1").fetchone()==(None,)
          and db.execute("SELECT handle FROM sim_creators WHERE id=121").fetchone()==("@sinchana_m",)
          and db.execute("SELECT title FROM core.deals_promotions WHERE id=3").fetchone()==("StudyNest Digital Study Planner",),
          "Protected StudyNest state changed")


def transfer(db, folder, feedback=False):
    # Never update existing rows. Refuse drift between snapshot and publication.
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("ATTACH ? AS core", ((LIVE/"core.sqlite").as_uri()+"?mode=rw",))
    for schema,name in [("main","sim.sqlite"),("core","core.sqlite")]:
        for prefix,source in [("old",folder.parent),("new",folder)]:
            db.execute(f"ATTACH ? AS {prefix}{schema}",((source/name).as_uri()+"?mode=ro",))
        check(db.execute(f"pragma {schema}.journal_mode").fetchone()==("delete",),"Rollback journal required")
    db.execute("BEGIN IMMEDIATE")
    db.execute("PRAGMA defer_foreign_keys=ON")
    protected(db)
    for s in ("main","core"):
        tables = db.execute(f"SELECT name FROM {s}.sqlite_master WHERE type='table'").fetchall()
        for t, in tables:
            check(t.isidentifier(),"Unexpected schema")
            if t.endswith(("_rate_limits","_sessions","_session_refresh_uses")) or t=="creator_link_challenges":
                continue
            def differs(a,b):
                return db.execute(f"SELECT * FROM {a}{s}.{t} EXCEPT SELECT * FROM {b}{s}.{t} LIMIT 1").fetchone()
            check(not differs("old","") and not differs("","old"),"Live data changed: "+t)
            if feedback and t=="monitoring_channels":
                for row in ROWS:
                    updated = db.execute("""UPDATE main.monitoring_channels SET position=position+1
                        WHERE account_id=(SELECT core_account_id FROM main.demo_creator_registrations
                        WHERE username=?)""",(row[4],))
                    check(updated.rowcount==1,"Missing demo channel")
                check(not differs("new","") and not differs("","new"),"Unexpected notification sequence")
                continue
            check(not differs("old","new"),"Baseline changed: "+t)
            db.execute(f"INSERT INTO {s}.{t} SELECT * FROM new{s}.{t} EXCEPT SELECT * FROM old{s}.{t}")
            check(not differs("new","") and not differs("","new"),"Copy mismatch: "+t)
        check(not db.execute(f"pragma {s}.foreign_key_check").fetchall() and
              db.execute(f"pragma {s}.integrity_check").fetchall()==[("ok",)],"Integrity error")
    protected(db)


def publish(folder):
    with closing(sqlite3.connect((LIVE/"sim.sqlite").as_uri()+"?mode=rw",uri=True)) as db:
        transfer(db,folder)
        CSV.parent.mkdir(exist_ok=True)
        source = folder/CSV.name
        # Same-volume NTFS link preserves the owner-only security descriptor.
        check(not CSV.exists() or CSV.samefile(source),"Manifest collision")
        if not CSV.exists():
            os.link(source,CSV)
        try:
            db.commit()
        except Exception:
            if db.in_transaction:
                CSV.unlink()
            raise
        source.unlink()


def verify(folder):
    from backend.services.audience_auth import verify as password_ok
    with closing(sqlite3.connect((folder/"sim.sqlite").as_uri()+"?mode=ro",uri=True)) as db:
        db.execute("ATTACH ? AS core",((folder/"core.sqlite").as_uri()+"?mode=ro",))
        protected(db)
        with CSV.open() as f:
            accounts = {r["username"]:r for r in csv.DictReader(f)}
        check(len(accounts)==30,"Manifest mismatch")
        for name,brand,category,product,artist,niche,city,tags in ROWS:
            for user,platform in [(name,"core"),(artist,"core"),(artist,"social")]:
                row = accounts[user]
                key = row["instagram_password" if platform=="social" else "password"]
                result = db.execute(f"""SELECT verifier,a.id FROM {platform}_credentials c
                    JOIN {platform}_accounts a ON a.id=c.account_id WHERE a.username=? AND a.active=1 AND a.role=?""",
                    (user,row["role"])).fetchone()
                check(result and password_ok(result[0],key) and (platform=="social" or result[1]==row["account_id"]),"Credential mismatch")
            found = db.execute("""SELECT p.id,r.id,c.id,i.id,i.status,m.rank,m.match_score
                FROM core.enterprises e JOIN core.enterprise_owners o ON o.enterprise_id=e.id
                JOIN core.deals_promotions p ON p.enterprise_id=e.id
                JOIN core.ai_match_runs r ON r.promotion_id=p.id
                JOIN core.ai_match_results m ON m.run_id=r.id
                JOIN core.campaign_invitations i ON i.result_id=m.id
                JOIN core.campaigns c ON c.id=i.campaign_id AND c.promotion_id=p.id
                JOIN creator_links l ON l.id=i.link_id AND l.creator_id=m.sim_creator_id
                JOIN sim_creators s ON s.id=l.creator_id
                JOIN core.creator_promotion_listings b ON b.sim_creator_id=s.id
                WHERE o.account_id=? AND e.company_name=? AND p.title=? AND i.creator_account_id=?
                AND l.ended_at IS NULL AND s.niche=? AND m.assignment_eligible=1
                AND (SELECT count(*) FROM sim_content WHERE creator_id=s.id)>=3""",
                (accounts[name]["account_id"],brand,brand+" "+product,accounts[artist]["account_id"],niche)).fetchall()
            check(found,"Missing scenario "+brand)
            print(brand,found)


def cards():
    from textwrap import wrap
    path = ROOT/"backend/static/demo525"
    path.mkdir(exist_ok=True)
    for i,row in enumerate(ROWS):
        for j,topic in enumerate(row[-1].split(",")):
            lines = "".join(f'<text x="44" y="{290+k*60}">{line}</text>' for k,line in enumerate(wrap(topic.title(),18)))
            card = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 600">
<rect width="600" height="600" fill="hsl({(i*47+j*9)%360},45%,22%)"/>
<circle cx="510" cy="80" r="165" fill="#ffffff" opacity=".12"/>
<circle cx="510" cy="80" r="90" fill="none" stroke="#ffe494" stroke-width="3"/>
<g font-family="Arial,sans-serif" fill="#fff" font-weight="bold" font-size="48">
<text x="44" y="80" font-size="22" fill="#ffe494">FIELD NOTES / 0{j+1}</text>{lines}
<text x="44" y="545" font-size="24">@{row[4]}  /  {row[6]}  /  SIMULATED</text></g></svg>"""
            dest = path/f"{i}-{j}.svg"
            if not dest.exists():
                dest.write_text(card,encoding="utf8")



def follow_up():
    """Second wave of fictional peer feedback. Keep the initial snapshots."""
    folder = stage()
    configure(folder)
    verify(LIVE)
    with closing(sqlite3.connect(folder/"sim.sqlite")) as db:
        db.execute("ATTACH ? AS core",(str(folder/"core.sqlite"),))
        items = []
        for i,(name,brand,_,product,artist,_,city,tags) in enumerate(ROWS):
            post = db.execute("SELECT id FROM sim_content WHERE creator_id=(SELECT creator_id FROM demo_creator_registrations WHERE username=?) ORDER BY id", (artist,)).fetchall()[i%3][0]
            pid = db.execute("""SELECT p.id FROM core.deals_promotions p JOIN core.enterprises e
                ON p.enterprise_id=e.id WHERE e.company_name=? AND p.title=?""",(brand,brand+" "+product)).fetchone()[0]
            message = f"I want to try {brand} {product} for {tags.split(',')[i%3]} in {city}."
            items.append((name,ROWS[(i+4)%15][4],post,pid,message))
        counts = [db.execute("SELECT count(*) FROM native_comments c JOIN native_comment_revisions r ON r.comment_id=c.id WHERE c.content_id=? AND r.body=?",
                             (post,msg)).fetchone()[0] for _,_,post,_,msg in items]
        if all(counts):
            print("Follow-up already recorded")
            return
        check(not any(counts),"Unexpected partial follow-up")
    from backend.main import app
    from backend.services import observation_worker
    with client(app):
        users = login(app,CSV)
        for _,peer,post,_,message in items:
            user,token = users[peer]
            call(user,f"/api/community/content/{post}/comments",dict(text=message),token)
        runtime = app.state.audience_runtime
        for _ in range(3):
            observation_worker.tick(runtime,runtime.monitoring)
        for name,_,_,pid,_ in items:
            run = call(users[name][0],E+f"demand/promotions/{pid}/briefs/1/runs",dict(source="monitoring"))
            print(name,run["id"],run["status"],run["authorized_count"])
            check(run["authorized_count"]==4,"Missing or expired evidence permission")
    with closing(sqlite3.connect((LIVE/"sim.sqlite").as_uri()+"?mode=rw",uri=True)) as db:
        transfer(db,folder,feedback=True)
        db.commit()

def main():
    if CSV.exists():
        verify(LIVE)
        print("Existing dataset verified. No changes.")
        return
    subprocess.run(["git","check-ignore","-q",str(CSV)],cwd=ROOT,check=True)
    folder = stage()
    configure(folder)
    from backend.main import app
    with client(app):
        pairs = list(people(folder,app))
        time.sleep(1)
        prepare(folder,app,pairs)
        results = match(folder,pairs)
        campaigns(pairs,results)
        login(app,folder/CSV.name)
        (folder/"report.json").write_text(json.dumps(results))
    cards()
    publish(folder)
    verify(LIVE)


if __name__=="__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--follow-up",action="store_true",help="Collect a second round of authorized synthetic feedback")
    if parser.parse_args().follow_up:
        follow_up()
    else:
        main()
