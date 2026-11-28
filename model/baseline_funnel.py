import openpyxl, collections as C, datetime as dt
D="/media/korak/workspace/5. HACKATHON/RISA Labs/dataset/Attendee Dataset.xlsx"
wb=openpyxl.load_workbook(D,data_only=True,read_only=True); S={}
for ws in wb.worksheets:
    it=ws.iter_rows(values_only=True); h=next(it); S[ws.title]=[dict(zip(h,r)) for r in it if any(v is not None for v in r)]
def dd(s,k): return list({r[k]:r for r in S[s]}.values())
dm=dd("Daily Marketing","activity_id"); ie=dd("Interest and Engagement","interaction_id")
rh=dd("Registration History","history_id"); ch=dd("Check-ins","event_id")
pt={p["person_id"]:p["person_type"] for p in S["People"]}
ext=lambda pid: pt.get(pid)=="external"
camps={c["campaign_id"]:c["campaign_name"] for c in S["Campaigns"]}
print("engagement event types",C.Counter(r["event_type"] for r in ie))
print("first_touch_source",C.Counter((p["first_touch_source"],p["first_campaign_id"]) for p in S["People"] if ext(p["person_id"])))
last={}
for r in sorted(rh,key=lambda r:r["effective_at"]): last[r["registration_id"]]=r
att={c["person_id"] for c in ch if c["result"]=="admitted" and c["verification"]=="verified" and ext(c["person_id"])}
rows=[]
for cid,name in sorted(camps.items())+[(None,"(no campaign)")]:
    m=[r for r in dm if r["campaign_id"]==cid]
    sp=sum(r["marketing_spend_inr"] for r in m); imp=sum(r["impressions"] for r in m); clk=sum(r["clicks"] for r in m); ses=sum(r["landing_page_sessions"] for r in m); rs=sum(r["registration_starts"] for r in m)
    ident={p["person_id"] for p in S["People"] if ext(p["person_id"]) and p["first_campaign_id"]==cid}
    eng={r["person_id"] for r in ie if r["campaign_id"]==cid and ext(r["person_id"])}
    reg={r["person_id"] for r in S["Registrations"] if r["campaign_id"]==cid and ext(r["person_id"])}
    st=C.Counter(v["status"] for v in last.values() if v["campaign_id"]==cid and ext(v["person_id"]))
    a=len(att&ident)
    rows.append((name,sp,imp,clk,ses,rs,len(ident),len(eng),len(reg),dict(st),a))
    print(f"{name:22} spend {sp:>7.0f} imp {imp:>7.0f} clk {clk:>5.0f} ses {ses:>5.0f} rstart {rs:>5.0f} | ident {len(ident):>4} eng {len(eng):>4} reg {len(reg):>4} {dict(st)} att {a:>4} | reg/ident {len(reg)/max(1,len(ident)):.2f} att/reg {a/max(1,len(reg)):.2f} ₹/att {sp/max(1,a):.0f}")
# timeline
wk=C.Counter(); 
for r in S["Registrations"]:
    if ext(r["person_id"]): wk[r["registered_at"].isocalendar()[1]]+=1
print("regs by ISO week",sorted(wk.items()))
# show rate by registration lead time
regd={r["person_id"]:r["registered_at"] for r in S["Registrations"] if ext(r["person_id"])}
b=C.defaultdict(lambda:[0,0])
for pid,t in regd.items():
    d=(dt.datetime(2025,4,12)-t).days; k="0-7" if d<=7 else "8-21" if d<=21 else "22-45" if d<=45 else "46+"
    b[k][0]+=1; b[k][1]+= pid in att
print("show by lead days",{k:(v[0],round(v[1]/v[0],2)) for k,v in b.items()})
# show rate by latest status
sb=C.defaultdict(lambda:[0,0])
for v in last.values():
    if ext(v["person_id"]): sb[v["status"]][0]+=1; sb[v["status"]][1]+=v["person_id"] in att
print("show by status",{k:(v[0],v[1]) for k,v in sb.items()})
# day concurrency
day=C.defaultdict(set)
for c in ch:
    if c["result"]=="admitted" and c["verification"]=="verified": day[c["occurred_at"].date()].add(c["person_id"])
print("distinct admitted per day (all types)",{str(k):len(v) for k,v in day.items()})
hr=C.Counter((c["occurred_at"].date(),c["occurred_at"].hour) for c in ch if c["result"]=="admitted")
print("peak hourly admits",hr.most_common(4))
# confound: show rate (confirmed->attended) by channel x lead bucket
g=C.defaultdict(lambda:[0,0])
for v in last.values():
    pid=v["person_id"]
    if not ext(pid) or v["status"]!="confirmed": continue
    d=(dt.datetime(2025,4,12)-regd[pid]).days; k="0-21" if d<=21 else "22-45" if d<=45 else "46+"
    g[(camps[v["campaign_id"]],k)][0]+=1; g[(camps[v["campaign_id"]],k)][1]+= pid in att
for c in camps.values():
    print(f"{c:22}",{k:(g[(c,k)][0], round(g[(c,k)][1]/g[(c,k)][0],2) if g[(c,k)][0] else None) for k in ("0-21","22-45","46+")})
# nurture email effect on show (confirmed regs)
clicked={r["person_id"] for r in ie if r["event_type"]=="nurture_email_clicked"}
opened={r["person_id"] for r in ie if r["event_type"]=="nurture_email_opened"}
conf=[v["person_id"] for v in last.values() if ext(v["person_id"]) and v["status"]=="confirmed"]
for lab,s in (("clicked",clicked),("opened",opened)):
    a=[p for p in conf if p in s]; b=[p for p in conf if p not in s]
    print(lab, len(a), round(sum(p in att for p in a)/max(1,len(a)),2), "| not", len(b), round(sum(p in att for p in b)/len(b),2))
