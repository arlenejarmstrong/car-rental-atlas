#!/usr/bin/env python3
"""Car Rental Atlas static site generator.  python3 build.py [--ping]"""
import csv, os, json, random, datetime, sys, urllib.request

SITE_URL = "https://car-rental-atlas.netlify.app"
INDEXNOW_KEY = "8e3ce05883da491994ee94584ac8fb3a"
SITE_NAME = "Car Rental Atlas"
PRICE_VALID_UNTIL = "2026-12-31"
OUT = "dist"
STATE = "lastmod.json"  # commit this file so <lastmod> only moves when content changes
TODAY = datetime.date.today().isoformat()
COLS = """slug title h1_heading meta_description category sub_category location_name iata_code country_name
continent_region local_currency vehicle_category rental_days insurance_package transmission_type
passenger_luggage_cap counter_walkup_total partner_base_total partner_discounted_total savings_amount
savings_percent effective_daily_rate security_deposit_usd mileage_policy fuel_policy free_cancellation_window
top_rental_suppliers idp_license_required minimum_driver_age rating review_count daily_check_count
unique_data_insight faq_q1 faq_a1 faq_q2 faq_a2 faq_q3 faq_a3 faq_q4 faq_a4 affiliate_deep_link""".split()


def esc(v):
    return str(v).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;").replace("'", "&#39;")


def js(v):
    return json.dumps(v, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


def num(v):
    try:
        return float("".join(c for c in str(v) if c in "0123456789.-"))
    except ValueError:
        return 0.0


def money(v):
    return "${:,.2f}".format(num(v))


def slugify(v):
    s = "".join(c if c.isalnum() else "-" for c in v.lower())
    return "-".join(p for p in s.split("-") if p) or "other"


def write(name, text):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        f.write(text)


def load():
    with open("data.csv", newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames or []
        if sorted(fields) != sorted(COLS):
            sys.exit("Column mismatch. Missing: %s | Extra: %s" % (set(COLS) - set(fields), set(fields) - set(COLS)))
        rows = [{k: (v or "").strip() for k, v in r.items() if k} for r in reader]
    if not rows:
        sys.exit("data.csv has no rows")
    seen = {"index", "about", "methodology", "privacy", "contact", "ai-index", "404"}
    for n, r in enumerate(rows, 2):
        s = r["slug"]
        if not s or s != slugify(s) or s in seen or s.startswith(("category-", "continent-")):
            sys.exit("Row %d: invalid, reserved or duplicate slug %r" % (n, s))
        if not r["affiliate_deep_link"].startswith(("https://", "http://")):
            sys.exit("Row %d: affiliate_deep_link must be an http(s) URL" % n)
        seen.add(s)
    if len(rows) != 10000:
        print("Note: expected 10,000 rows, found %d" % len(rows))
    return rows


CSS = """:root{--ink:#14233b;--road:#075e45;--sig:#ff8a00;--paper:#f3f6f8;--card:#fff;--mut:#52627a;--line:#d5dee7}
*{box-sizing:border-box}body{margin:0;font:16px/1.55 system-ui,sans-serif;color:var(--ink);background:var(--paper);padding-bottom:84px}
a{color:var(--road)}main,header,footer{max-width:900px;margin:auto;padding:12px 16px}
h1{font-size:clamp(1.7rem,5vw,2.6rem);line-height:1.12;margin:.4em 0}h2{margin-top:1.6em}
.bar{background:var(--road);color:#fff;text-align:center;padding:7px 12px;font-size:.9rem}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px;margin:14px 0}
.deal{border:3px solid var(--road)}s{color:var(--mut);margin-right:12px}
.price{display:block;font-size:2.5rem;font-weight:800;color:var(--road)}
.badge{display:inline-block;background:var(--ink);color:#fff;border-radius:4px;padding:3px 9px}
.cta{display:block;background:var(--sig);color:#111;font-weight:800;text-align:center;text-decoration:none;padding:15px;border-radius:8px;margin:12px 0;animation:p 1.8s infinite}
@keyframes p{50%{box-shadow:0 0 0 8px #ff8a0040}}
@media(prefers-reduced-motion:reduce){.cta{animation:none}}
input,select,button{font:inherit;padding:10px;width:100%;border:1px solid var(--mut);border-radius:6px;margin:4px 0 10px}
input[type=range]{padding:0}table{width:100%;border-collapse:collapse}th,td{text-align:left;vertical-align:top;padding:9px 4px;border-bottom:1px solid var(--line);overflow-wrap:anywhere}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:10px}.grid .card{margin:0}
.sticky{position:fixed;bottom:0;left:0;right:0;background:var(--card);border-top:1px solid var(--line);padding:6px 14px calc(6px + env(safe-area-inset-bottom))}
.sticky .cta{margin:0;max-width:600px;margin:auto}
dialog{border:0;border-radius:12px;max-width:380px;width:90%}small,footer{color:var(--mut)}
@media(min-width:800px){.sticky{display:none}body{padding-bottom:0}}"""


def page(name, title, desc, body, modified=TODAY, schema=None, extra="", noindex=False):
    url = SITE_URL + "/" + ("" if name == "index.html" else name)
    robots = "noindex, follow" if noindex else "index, follow, max-snippet:-1, max-image-preview:large"
    ld = '<script type="application/ld+json">%s</script>' % js(schema) if schema else ""
    write(name, f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{url}"><meta name="robots" content="{robots}"><meta name="last-modified" content="{modified}">
<meta property="og:type" content="website"><meta property="og:site_name" content="{SITE_NAME}"><meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}"><meta property="og:url" content="{url}">
<meta name="twitter:card" content="summary"><meta name="twitter:title" content="{esc(title)}"><meta name="twitter:description" content="{esc(desc)}">
<style>{CSS}</style>{ld}</head><body>
<div class="bar">🟢 2026 car rental rates · data updated {modified}</div>
<header><a href="/"><b>{SITE_NAME}</b></a></header><main>{body}</main>
<footer><p>{SITE_NAME} compares rental rate data. We may earn a commission from partner links, at no extra cost to you. Confirm final price and terms with the partner.</p>
<a href="/about.html">About</a> · <a href="/methodology.html">Methodology</a> · <a href="/privacy.html">Privacy</a> · <a href="/contact.html">Contact</a></footer>{extra}</body></html>""")


def link(r):
    return '<a href="/%s.html">%s</a>' % (r["slug"], esc(r["h1_heading"]))


def cards(items):
    return '<div class="grid">%s</div>' % "".join(
        '<div class="card">%s<br><b>%s</b> <small>%s days</small></div>' %
        (link(r), money(r["partner_discounted_total"]), esc(r["rental_days"])) for r in items)


def vkey(r):
    return tuple(r[k] for k in ("location_name", "iata_code", "vehicle_category", "transmission_type"))


SCRIPT = """<script>(()=>{const D=%s,$=i=>document.getElementById(i),f=n=>'$'+n.toFixed(2);
const t=new Date();t.setDate(t.getDate()+1);const iso=new Date(t-t.getTimezoneOffset()*6e4).toISOString().slice(0,10);$('pick').value=$('pick').min=iso;
function calc(){const d=+$('days').value,o=D.v[$('cover').value],x=o[d];$('dv').textContent=d;
const b=o[D.d]||Object.values(o)[0],bd=o[D.d]?D.d:+Object.keys(o)[0],p=x||b.map(n=>n/bd*d);
$('total').textContent=f(p[1]);$('save').textContent=f(Math.max(0,p[0]-p[1]));
$('note').textContent=x?'Listed rate for this length and cover.':'Estimate scaled from the '+bd+'-day rate. Check the live price with the partner.';
$('go').href=x?x[2]:b[2]}
$('days').oninput=$('cover').onchange=calc;calc();
const m=$('exit');let seen=0;document.addEventListener('mouseout',e=>{if(!seen&&!e.relatedTarget&&e.clientY<1&&m.showModal){seen=1;m.showModal()}})})()</script>"""


def deal(r, variants, related, modified):
    days = max(1, int(num(r["rental_days"])))
    price, save = num(r["partner_discounted_total"]), num(r["savings_amount"])
    url = "%s/%s.html" % (SITE_URL, r["slug"])
    cat = "category-%s.html" % slugify(r["category"])
    aff = 'href="%s" target="_blank" rel="nofollow sponsored noopener"' % esc(r["affiliate_deep_link"])
    cta = "Lock Online Partner Rate &amp; Reserve Car →"
    own = [num(r["counter_walkup_total"]), price, r["affiliate_deep_link"]]
    options = {r["insurance_package"]: {days: own}}
    for cover, by_days in variants.items():
        options.setdefault(cover, {}).update({d: v for d, v in by_days.items() if cover != r["insurance_package"] or d != days})
    faqs = [(r["faq_q%d" % i], r["faq_a%d" % i]) for i in range(1, 5) if r["faq_q%d" % i] and r["faq_a%d" % i]]
    product = {"@type": "Product", "@id": url + "#product", "name": r["h1_heading"], "description": r["meta_description"],
               "category": r["vehicle_category"], "offers": {"@type": "Offer", "url": url, "priceCurrency": "USD",
               "price": "%.2f" % price, "priceValidUntil": PRICE_VALID_UNTIL}}
    rating, reviews = num(r["rating"]), int(num(r["review_count"]))
    rated = 0 < rating <= 5 and reviews > 0
    if rated:
        product["aggregateRating"] = {"@type": "AggregateRating", "ratingValue": rating, "reviewCount": reviews, "bestRating": 5}
    crumbs = [(SITE_NAME, SITE_URL + "/"), (r["category"], SITE_URL + "/" + cat), (r["h1_heading"], url)]
    graph = [product, {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i, "name": n, "item": u} for i, (n, u) in enumerate(crumbs, 1)]}]
    if faqs:
        graph.append({"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q,
                      "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs]})
    specs = "".join("<tr><th>%s</th><td>%s</td></tr>" % (label, esc(money(r[k]) if k in ("effective_daily_rate", "security_deposit_usd") else r[k]))
                    for label, k in [("Suppliers", "top_rental_suppliers"), ("Transmission", "transmission_type"),
                    ("Passengers and luggage", "passenger_luggage_cap"), ("Daily rate", "effective_daily_rate"),
                    ("Security deposit", "security_deposit_usd"), ("Mileage", "mileage_policy"), ("Fuel", "fuel_policy"),
                    ("Free cancellation", "free_cancellation_window"), ("International Driving Permit", "idp_license_required"),
                    ("Minimum driver age", "minimum_driver_age")])
    opts = "".join("<option%s>%s</option>" % (" selected" if c == r["insurance_package"] else "", esc(c)) for c in options)
    checks = int(num(r["daily_check_count"]))
    body = f"""<nav><a href="/">Home</a> / <a href="/{cat}">{esc(r['category'])}</a></nav>
<h1>{esc(r['h1_heading'])}</h1>
<p>{esc(r['location_name'])} ({esc(r['iata_code'])}), {esc(r['country_name'])} · {esc(r['vehicle_category'])} · {esc(r['sub_category'])}</p>
{f'<p>⭐ {rating:g}/5 from {reviews:,} reviews</p>' if rated else ''}
<section class="card"><h2 style="margin:0">Rental and protection calculator</h2>
<label for="cover">Protection</label><select id="cover">{opts}</select>
<label for="days">Rental days: <b id="dv">{days}</b></label><input id="days" type="range" min="1" max="{max(30, days)}" value="{days}">
<label for="pick">Pick-up date</label><input id="pick" type="date">
<p>Trip total <b class="price" id="total">{money(price)}</b>You save <b id="save">{money(save)}</b> vs counter</p><small id="note"></small></section>
<section class="card deal"><p>{days} days, {esc(r['insurance_package'])}</p>
<small>Counter</small> <s>{money(r['counter_walkup_total'])}</s><small>Partner base</small> <s>{money(r['partner_base_total'])}</s>
<b class="price">{money(price)}</b><span class="badge">Save {num(r['savings_percent']):g}% ({money(save)})</span>
<a class="cta" id="go" {aff}>{cta}</a><small>Partner link: we may earn a commission. Prices in USD; local currency is {esc(r['local_currency'])}.</small>
{f'<p>🔥 {checks:,} daily rate checks recorded</p>' if checks > 0 else ''}</section>
<h2>Fleet and rental policies</h2><table>{specs}</table>
<h2>What the data shows</h2><p>{esc(r['unique_data_insight'])}</p>
<h2>Questions</h2>{''.join('<details class="card"><summary>%s</summary><p>%s</p></details>' % (esc(q), esc(a)) for q, a in faqs)}
<h2>Related rental guides</h2><ul>{''.join('<li>%s</li>' % link(x) for x in related)}</ul>"""
    extra = f"""<div class="sticky"><a class="cta" {aff}>Reserve {days} days from {money(price)} →</a></div>
<dialog id="exit"><h2>Before you go</h2><p>The listed partner rate is {money(price)} for {days} days, {money(save)} below the counter price.</p>
<a class="cta" {aff}>View partner rate →</a><form method="dialog"><button>Close</button></form></dialog>""" + SCRIPT % js({"d": days, "v": options})
    page(r["slug"] + ".html", r["title"], r["meta_description"], body, modified,
         {"@context": "https://schema.org", "@graph": graph}, extra)


def related_for(i, rows, groups):
    """Exactly 10 unique links (or all other pages on tiny sites); neighbours prevent orphans."""
    r, n, picked = rows[i], len(rows), []

    def add(j):
        if j != i and j not in picked and len(picked) < 10:
            picked.append(j)

    add((i + 1) % n)
    add((i - 1) % n)
    for kind, quota in (("location_name", 6), ("category", 10)):
        members, pos = groups[kind][r[kind]]
        for step in range(1, min(len(members), 12)):
            if len(picked) >= quota:
                break
            add(members[(pos[i] + step) % len(members)])
    rng = random.Random(r["slug"])
    while len(picked) < min(10, n - 1):
        add(rng.randrange(n))
    return [rows[j] for j in picked]


def build():
    rows = load()
    os.makedirs(OUT, exist_ok=True)
    try:
        with open(STATE, encoding="utf-8") as f:
            old = json.load(f)
    except (OSError, ValueError):
        old = {}
    state, variants, groups = {}, {}, {"location_name": {}, "category": {}}
    for i, r in enumerate(rows):
        sig = random.Random(js(r)).getrandbits(64)
        prev = old.get(r["slug"])
        state[r["slug"]] = prev if prev and prev[0] == sig else [sig, TODAY]
        variants.setdefault(vkey(r), {}).setdefault(r["insurance_package"], {})[max(1, int(num(r["rental_days"])))] = [
            num(r["counter_walkup_total"]), num(r["partner_discounted_total"]), r["affiliate_deep_link"]]
        for kind, g in groups.items():
            members, pos = g.setdefault(r[kind], ([], {}))
            pos[i] = len(members)
            members.append(i)
    urls = []  # (filename, lastmod)
    for i, r in enumerate(rows):
        mod = state[r["slug"]][1]
        deal(r, variants[vkey(r)], related_for(i, rows, groups), mod)
        urls.append((r["slug"] + ".html", mod))

    cats = {}
    for r in rows:
        cats.setdefault(slugify(r["category"]), []).append(r)
    for cs, items in sorted(cats.items()):
        names = ["category-%s%s.html" % (cs, "" if p == 0 else "-%d" % (p + 1)) for p in range((len(items) + 199) // 200)]
        if any(x in {u[0] for u in urls[len(rows):]} for x in names):
            sys.exit("Category names collide: " + cs)
        pager = " ".join('<a href="/%s">%d</a>' % (x, p + 1) for p, x in enumerate(names))
        for p, name in enumerate(names):
            title = "%s car rental guides, page %d" % (items[0]["category"], p + 1)
            page(name, title, "Compare %s rental rates, policies and suppliers. Page %d." % (items[0]["category"], p + 1),
                 "<h1>%s</h1><p>Pages: %s</p>%s" % (esc(title), pager, cards(items[p * 200:(p + 1) * 200])))
            urls.append((name, TODAY))

    conts = {}
    for r in rows:
        conts.setdefault(r["continent_region"], {})[slugify(r["category"])] = r["category"]
    hub = ""
    for cont, found in sorted(conts.items()):
        name = "continent-%s.html" % slugify(cont)
        lis = "".join('<li><a href="/category-%s.html">%s</a></li>' % (k, esc(v)) for k, v in sorted(found.items()))
        page(name, cont + " car rentals", "Browse car rental categories available in %s." % cont,
             "<h1>%s car rentals</h1><ul>%s</ul>" % (esc(cont), lis))
        urls.append((name, TODAY))
        hub += '<div class="card"><h3><a href="/%s">%s</a></h3>%d categories</div>' % (name, esc(cont), len(found))

    locs = {}
    for r in rows:
        locs.setdefault((r["location_name"], r["iata_code"]),
                        [r["location_name"], r["iata_code"], r["country_name"], r["slug"]])
    write("search.json", js(list(locs.values())))
    popular = sorted(rows, key=lambda r: -num(r["daily_check_count"]))[:90]
    catlinks = " · ".join('<a href="/category-%s.html">%s</a>' % (k, esc(v[0]["category"])) for k, v in sorted(cats.items()))
    search = """<script>(()=>{const q=document.getElementById('q'),o=document.getElementById('res');let d;
q.oninput=async()=>{try{d=d||fetch('/search.json').then(r=>r.json());const L=await d,v=q.value.trim().toLowerCase();o.textContent='';
if(v.length<2)return;const hits=L.filter(x=>x.slice(0,3).join(' ').toLowerCase().includes(v)).slice(0,20);
for(const x of hits){const a=document.createElement('a');a.href='/'+x[3]+'.html';a.textContent=x[0]+' ('+x[1]+'), '+x[2];const p=document.createElement('p');p.append(a);o.append(p)}
if(!hits.length)o.textContent='No match. Try a city name or 3-letter airport code.'}catch(e){d=0;o.textContent='Search failed to load. Try again.'}}})()</script>"""
    page("index.html", SITE_NAME + ": compare 2026 car rental rates", "Compare car rental rates, deposits and policies by city and airport.",
         f"""<h1>Find your rental car rate</h1><input id="q" type="search" aria-label="Search city or airport" placeholder="City or airport code"><div id="res"></div>
<h2>Browse by region</h2><div class="grid">{hub}</div><h2>Categories</h2><p>{catlinks}</p><h2>Popular rental deals</h2>{cards(popular)}""",
         schema={"@context": "https://schema.org", "@type": "WebSite", "name": SITE_NAME, "url": SITE_URL + "/"}, extra=search)
    urls.append(("", TODAY))

    # Edit these to match your real business details before launch.
    static = {
        "about": ("About", "Car Rental Atlas is an independent rental rate comparison site. We are not a rental company; bookings are completed with partners."),
        "methodology": ("Methodology", "Prices, savings, policies and ratings come from our rental dataset. Savings compare the partner rate with the listed counter price. Calculator values marked as estimates scale a listed rate by days. Always confirm the final price before booking."),
        "privacy": ("Privacy", "This site has no analytics scripts and stores no form data. Our host may keep server logs. Partner sites set their own cookies and follow their own privacy policies."),
        "contact": ("Contact", "To report a pricing or policy error, contact the site publisher. Add your real contact email here before launch."),
    }
    for k, (t, text) in static.items():
        page(k + ".html", "%s | %s" % (t, SITE_NAME), text[:155], "<h1>%s</h1><p>%s</p>" % (t, text))
        urls.append((k + ".html", TODAY))
    guides = "".join("<article class='card'><h2>%s</h2><p>%s</p><p>%s days from %s. %s</p></article>" % (
        link(r), esc(r["meta_description"]), esc(r["rental_days"]), money(r["partner_discounted_total"]),
        esc(r["unique_data_insight"])) for r in sorted(rows, key=lambda r: -num(r["daily_check_count"]))[:500])
    page("ai-index.html", "Top car rental guides", "Structured summaries of top car rental guides.", "<h1>Top car rental guides</h1>" + guides)
    urls.append(("ai-index.html", TODAY))
    page("404.html", "Page not found", "Page not found.", '<h1>Page not found</h1><p><a href="/">Search rental rates</a></p>', noindex=True)

    maps = []
    for n in range((len(urls) + 999) // 1000):
        chunk = urls[n * 1000:(n + 1) * 1000]
        name = "sitemap-%d.xml" % (n + 1)
        write(name, '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">%s</urlset>' %
              "".join("<url><loc>%s/%s</loc><lastmod>%s</lastmod></url>" % (SITE_URL, u, m) for u, m in chunk))
        maps.append("<sitemap><loc>%s/%s</loc><lastmod>%s</lastmod></sitemap>" % (SITE_URL, name, max(m for _, m in chunk)))
    write("sitemap_index.xml", '<?xml version="1.0" encoding="UTF-8"?><sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">%s</sitemapindex>' % "".join(maps))
    write(INDEXNOW_KEY + ".txt", INDEXNOW_KEY)
    write("robots.txt", "".join("User-agent: %s\nAllow: /\n\n" % a for a in ("Googlebot", "Bingbot", "GPTBot", "PerplexityBot", "*")) +
          "Sitemap: %s/sitemap_index.xml\n" % SITE_URL)
    write("llms.txt", "# %s\n\n> Car rental rates, deposits and policies by location.\n\n- [Top guides](%s/ai-index.html)\n- [Methodology](%s/methodology.html)\n- [Sitemap](%s/sitemap_index.xml)\n" % (SITE_NAME, SITE_URL, SITE_URL, SITE_URL))
    write("_headers", "/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n")
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump(state, f)
    print("Built %d URLs, %d sitemaps into %s/" % (len(urls), len(maps), OUT))
    return [SITE_URL + "/" + u for u, _ in urls]


def ping(urls):
    """Run only after the same build is deployed, so the key file and pages are live."""
    for i in range(0, len(urls), 1000):
        data = json.dumps({"host": SITE_URL.split("//")[1], "key": INDEXNOW_KEY,
                           "keyLocation": "%s/%s.txt" % (SITE_URL, INDEXNOW_KEY), "urlList": urls[i:i + 1000]}).encode()
        req = urllib.request.Request("https://api.indexnow.org/indexnow", data=data,
                                     headers={"Content-Type": "application/json; charset=utf-8"})
        try:
            with urllib.request.urlopen(req, timeout=30) as res:
                print("IndexNow batch %d: HTTP %d" % (i // 1000 + 1, res.status))
        except OSError as e:
            sys.exit("IndexNow batch %d failed: %s" % (i // 1000 + 1, e))


if __name__ == "__main__":
    all_urls = build()
    if "--ping" in sys.argv:
        ping(all_urls)
