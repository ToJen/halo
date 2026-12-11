"""Structured records for the retrieval benchmark: six neutral domains, typed attributes, deterministic labels.

Everything here is code: records, hard negatives, query needs and relevance. LLMs only word documents and queries.
Value grids keep labels unambiguous: thresholds sit on a coarse grid (money multiples of 5/100/1,000, dates on the
1st or 15th, times on the hour) and record values never fall on it, so "under", "before" and "after" never tie.
"""

import datetime as dt
import hashlib
import random

YEAR = 2027
CURRENCY = "CA$"
CITY = "Calder Bay"
NEIGHBOURHOODS = ["Harbourfront", "Old Mill", "Northgate", "Cedar Hill", "Riverbend", "Eastmarket", "Westbrook",
                  "Lantern Quarter", "Fairhaven Heights", "Southpoint", "Maple Flats", "Kingsway Junction"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

# ----------------------------------------------------------------------------------------------- name pools
_SYL1 = ["Tal", "Bren", "Cor", "Vel", "Mar", "Quin", "Ost", "Har", "Lin", "Fen", "Dro", "Kes", "Al", "Ru", "Sel",
         "Tor", "Wyn", "Ev", "Nor", "Pell", "Gar", "Ims", "Jor", "Lau", "Mev", "Ob", "Pra", "Ster", "Ul", "Yar"]
_SYL2 = ["bury", "ton", "wick", "more", "dale", "ford", "ley", "vane", "ric", "stead", "holm", "ridge", "ward",
         "ven", "sby"]
_BRAND2 = ["ix", "ora", "eon", "ara", "exa", "ion", "yx", "ova", "ent", "ane"]


def _split_of(name: str) -> str:
    h = int(hashlib.sha256(name.encode()).hexdigest(), 16) % 10
    return "test" if h < 3 else ("dev" if h < 4 else "train")


def name_pool(split: str, kind: str) -> list[str]:
    """Split-disjoint proper names, so no venue, organisation or brand name is shared across splits."""
    if kind == "brand":
        names = [a + b for a in _SYL1 for b in _BRAND2]
    else:
        names = [a + b for a in _SYL1 for b in _SYL2]
    return sorted(n for n in names if _split_of(kind + ":" + n) == split)


# ----------------------------------------------------------------------------------------------- formatting
def fmt_money(v) -> str:
    if isinstance(v, float) and v != int(v):
        return f"{CURRENCY}{v:,.2f}"
    return f"{CURRENCY}{int(v):,}"


def fmt_date(iso: str, weekday=True) -> str:
    d = dt.date.fromisoformat(iso)
    s = f"{MONTHS[d.month - 1]} {d.day}, {d.year}"
    return f"{WEEKDAYS[d.weekday()]}, {s}" if weekday else s


def fmt_time(hhmm: str) -> str:
    h, m = map(int, hhmm.split(":"))
    ap = "am" if h < 12 else "pm"
    h12 = h % 12 or 12
    return f"{h12}:{m:02d} {ap}"


def weekday_of(iso: str) -> str:
    return WEEKDAYS[dt.date.fromisoformat(iso).weekday()]


# ----------------------------------------------------------------------------------------------- value samplers
def rand_date(rng, lo=(2, 1), hi=(11, 30)) -> str:
    a = dt.date(YEAR, *lo)
    b = dt.date(YEAR, *hi)
    while True:
        d = a + dt.timedelta(days=rng.randrange((b - a).days + 1))
        if d.day not in (1, 15):
            return d.isoformat()


def off_grid(rng, lo, hi, step, grid):
    """Random multiple of `step` in [lo, hi] that is not a multiple of `grid`."""
    while True:
        v = rng.randrange(lo // step, hi // step + 1) * step
        if v % grid:
            return v


def rand_time(rng, lo=8, hi=20) -> str:
    return f"{rng.randrange(lo, hi + 1):02d}:{rng.choice([15, 30, 45])}"


# ----------------------------------------------------------------------------------------------- domains
# Each subtype: key -> (label, family, options). Family members are "siblings" (sibling hard negatives).
DOMAINS = {
    "events": {
        "pottery_wheel": ("wheel-throwing pottery class", "arts", {}),
        "watercolour": ("watercolour painting workshop", "arts", {}),
        "life_drawing": ("life drawing session", "arts", {}),
        "printmaking": ("printmaking workshop", "arts", {}),
        "salsa": ("salsa dance class", "dance", {}),
        "swing": ("swing dance class", "dance", {}),
        "guitar": ("group guitar lesson", "music", {}),
        "choir": ("community choir rehearsal open to newcomers", "music", {}),
        "yoga": ("yoga class", "fitness", {}),
        "climbing": ("indoor rock climbing introduction", "fitness", {}),
        "run_club": ("trail running group run", "fitness", {}),
        "swim": ("adult swimming lesson", "fitness", {}),
        "spanish": ("conversational Spanish class", "learning", {}),
        "first_aid": ("first aid certification course", "learning", {}),
        "coding": ("intro to programming workshop", "learning", {}),
        "astronomy": ("public astronomy talk", "learning", {"no_level": True}),
        "board_games": ("board game night", "social", {"no_level": True}),
        "trivia": ("pub-style trivia night", "social", {"no_level": True}),
        "knitting": ("knitting circle", "making", {}),
        "woodworking": ("woodworking workshop", "making", {}),
        "bread": ("bread baking class", "making", {}),
    },
    "jobs": {
        "line_cook": ("line cook job", "food", {"pay": "hourly"}),
        "sous_chef": ("sous chef job", "food", {"pay": "annual"}),
        "barista": ("barista job", "food", {"pay": "hourly"}),
        "baker": ("bakery baker job", "food", {"pay": "hourly"}),
        "warehouse": ("warehouse associate job", "logistics", {"pay": "hourly"}),
        "driver": ("delivery driver job", "logistics", {"pay": "hourly"}),
        "forklift": ("forklift operator job", "logistics", {"pay": "hourly"}),
        "nurse": ("registered nurse job", "health", {"pay": "annual"}),
        "hygienist": ("dental hygienist job", "health", {"pay": "annual"}),
        "pharm_asst": ("pharmacy assistant job", "health", {"pay": "hourly"}),
        "data_analyst": ("data analyst job", "tech", {"pay": "annual", "remote": True}),
        "frontend_dev": ("frontend web developer job", "tech", {"pay": "annual", "remote": True}),
        "it_support": ("IT support technician job", "tech", {"pay": "annual", "remote": True}),
        "bookkeeper": ("bookkeeper job", "finance", {"pay": "annual", "remote": True}),
        "payroll": ("payroll administrator job", "finance", {"pay": "annual", "remote": True}),
        "preschool": ("preschool teacher job", "education", {"pay": "annual"}),
        "tutor": ("math tutor job", "education", {"pay": "hourly", "remote": True}),
        "designer": ("graphic designer job", "creative", {"pay": "annual", "remote": True}),
        "copywriter": ("copywriter job", "creative", {"pay": "annual", "remote": True}),
        "support_rep": ("customer support representative job", "service", {"pay": "hourly", "remote": True}),
        "receptionist": ("front desk receptionist job", "service", {"pay": "hourly"}),
    },
    "rentals": {
        "studio": ("studio apartment for rent", "urban", {"beds": (0, 0)}),
        "apartment": ("apartment for rent", "urban", {"beds": (1, 3)}),
        "loft": ("loft for rent", "urban", {"beds": (0, 2)}),
        "duplex": ("duplex unit for rent", "house", {"beds": (2, 4)}),
        "townhouse": ("townhouse for rent", "house", {"beds": (2, 4)}),
        "house": ("detached house for rent", "house", {"beds": (2, 5)}),
        "laneway": ("laneway house for rent", "house", {"beds": (1, 2)}),
        "basement": ("basement suite for rent", "suite", {"beds": (1, 2)}),
        "room": ("room for rent in a shared house", "suite", {"beds": (1, 1)}),
        "houseboat": ("houseboat for rent", "water", {"beds": (1, 2)}),
        "floathome": ("floating home for rent", "water", {"beds": (1, 3)}),
    },
    "products": {
        "ultralight": ("ultralight laptop", "laptop", {}),
        "gaming_laptop": ("gaming laptop", "laptop", {}),
        "convertible": ("2-in-1 convertible laptop", "laptop", {}),
        "student_laptop": ("budget student laptop", "laptop", {}),
        "workstation": ("mobile workstation laptop", "laptop", {}),
        "business_laptop": ("business laptop", "laptop", {}),
        "budget_phone": ("budget smartphone", "phone", {}),
        "flagship_phone": ("flagship smartphone", "phone", {}),
        "rugged_phone": ("rugged smartphone", "phone", {}),
        "foldable": ("foldable smartphone", "phone", {}),
        "compact_phone": ("compact smartphone", "phone", {}),
        "camera_phone": ("camera-focused smartphone", "phone", {}),
    },
    "recipes": {
        "lentil_soup": ("lentil soup recipe", "soup", {}),
        "minestrone": ("minestrone soup recipe", "soup", {}),
        "tomato_soup": ("tomato soup recipe", "soup", {}),
        "chickpea_curry": ("chickpea curry recipe", "curry", {}),
        "green_curry": ("green curry recipe", "curry", {}),
        "dal": ("dal recipe", "curry", {}),
        "banana_bread": ("banana bread recipe", "baking", {}),
        "cookies": ("chocolate chip cookie recipe", "baking", {}),
        "focaccia": ("focaccia recipe", "baking", {}),
        "muffins": ("blueberry muffin recipe", "baking", {}),
        "lasagna": ("lasagna recipe", "mains", {}),
        "chili": ("chili recipe", "mains", {}),
        "fried_rice": ("fried rice recipe", "mains", {}),
        "stir_fry": ("noodle stir-fry recipe", "mains", {}),
        "risotto": ("mushroom risotto recipe", "mains", {}),
        "tacos": ("tacos recipe", "mains", {}),
        "pancakes": ("pancake recipe", "breakfast", {}),
        "granola": ("homemade granola recipe", "breakfast", {}),
        "oats": ("overnight oats recipe", "breakfast", {}),
        "quinoa_salad": ("quinoa salad recipe", "salad", {}),
        "potato_salad": ("potato salad recipe", "salad", {}),
    },
    "grants": {
        "arts_project": ("arts project grant", "arts", {"elig": ["individual artists", "non-profit organizations"],
                                                         "stage": True}),
        "music_recording": ("music recording grant", "arts", {"elig": ["individual artists"], "stage": True}),
        "film_fund": ("short film production fund", "arts", {"elig": ["individual artists", "small businesses"],
                                                             "stage": True}),
        "residency": ("artist residency call for applications", "arts", {"elig": ["individual artists"],
                                                                         "stage": True}),
        "event_microgrant": ("community event micro-grant", "community",
                             {"elig": ["non-profit organizations", "resident groups"]}),
        "beautification": ("neighbourhood beautification grant", "community",
                           {"elig": ["resident groups", "non-profit organizations"]}),
        "accessibility": ("accessibility improvement grant", "community",
                          {"elig": ["non-profit organizations", "small businesses"]}),
        "heritage": ("heritage building preservation grant", "community",
                     {"elig": ["non-profit organizations", "property owners"]}),
        "seed_grant": ("small business seed grant", "business", {"elig": ["small businesses"]}),
        "social_enterprise": ("social enterprise grant", "business",
                              {"elig": ["small businesses", "non-profit organizations"]}),
        "fellowship": ("research fellowship", "research", {"elig": ["graduate students", "researchers"],
                                                           "stage": True}),
        "travel_award": ("conference travel award", "research", {"elig": ["graduate students", "researchers"],
                                                                  "stage": True}),
        "restoration": ("environmental restoration grant", "environment",
                        {"elig": ["non-profit organizations", "resident groups"]}),
        "tree_planting": ("urban tree planting grant", "environment",
                          {"elig": ["resident groups", "property owners"]}),
        "youth_sports": ("youth sports program grant", "youth", {"elig": ["non-profit organizations"]}),
        "youth_leadership": ("youth leadership program call for applicants", "youth",
                             {"elig": ["students"]}),
    },
}

STYLES = {
    "events": ["community flyer", "notice-board post", "email snippet from the organiser", "newsletter blurb",
               "event calendar listing"],
    "jobs": ["job board listing", "recruiter email snippet", "short hiring notice", "careers-page posting"],
    "rentals": ["classified listing", "email snippet from the landlord", "rental website listing",
                "notice-board post"],
    "products": ["online store product blurb", "marketplace listing", "spec card with a short intro",
                 "store newsletter snippet"],
    "recipes": ["recipe card", "food blog intro snippet", "cookbook margin note", "community cookbook entry"],
    "grants": ["call for applications", "funding notice", "newsletter blurb", "email snippet from the program officer"],
}

LEVELS = ["beginner", "intermediate", "advanced"]
JOB_LEVELS = ["entry-level", "mid-level", "senior"]
STAGES = ["emerging", "mid-career", "established"]
CONDITIONS = ["new", "refurbished", "open-box"]


def subtype_family(domain, sub):
    return DOMAINS[domain][sub][1]


def siblings(domain, sub):
    fam = subtype_family(domain, sub)
    return sorted(k for k, v in DOMAINS[domain].items() if v[1] == fam and k != sub)


# ----------------------------------------------------------------------------------------------- attribute sampling
def sample_attrs(rng: random.Random, domain: str, sub: str, names: dict) -> dict:
    opt = DOMAINS[domain][sub][2]
    a = {}
    if domain == "events":
        a["date"] = rand_date(rng)
        a["start_time"] = rand_time(rng, 8, 20)
        a["duration_minutes"] = rng.choice([45, 60, 75, 90, 120, 150, 180])
        a["price"] = 0 if rng.random() < 0.12 else off_grid(rng, 8, 95, 1, 5)
        if not opt.get("no_level"):
            a["level"] = rng.choice(LEVELS)
        a["neighbourhood"] = rng.choice(NEIGHBOURHOODS)
        a["venue"] = f"{rng.choice(names['place'])} {rng.choice(['Community Hall', 'Studio', 'Arts Centre', 'Library Room', 'Recreation Centre', 'Workshop', 'Hall'])}"
        a["wheelchair_accessible"] = rng.random() < 0.6
        a["all_ages"] = rng.random() < 0.4
    elif domain == "jobs":
        if opt["pay"] == "hourly":
            a["pay_hourly"] = round(rng.randrange(17 * 4, 46 * 4) / 4 + 0.0, 2)
            while a["pay_hourly"] == int(a["pay_hourly"]):
                a["pay_hourly"] = round(rng.randrange(17 * 4, 46 * 4) / 4, 2)
        else:
            a["pay_annual"] = off_grid(rng, 42000, 145000, 100, 1000)
        a["employment_type"] = rng.choice(["full-time", "full-time", "part-time", "contract"])
        modes = ["on-site", "hybrid", "remote"] if opt.get("remote") else ["on-site"]
        a["work_mode"] = rng.choice(modes)
        a["level"] = rng.choice(JOB_LEVELS)
        a["neighbourhood"] = rng.choice(NEIGHBOURHOODS)
        a["employer"] = f"{rng.choice(names['place'])} {rng.choice(['Group', 'Co-op', 'Services', 'Collective', 'Partners', 'Works'])}"
        a["application_deadline"] = rand_date(rng, (1, 20), (11, 30))
        a["health_benefits"] = rng.random() < 0.55
    elif domain == "rentals":
        lo, hi = opt["beds"]
        a["bedrooms"] = rng.randint(lo, hi)
        base = {"studio": 1300, "room": 850, "basement": 1500, "laneway": 2300, "houseboat": 2000}.get(sub, 1700)
        a["rent_monthly"] = off_grid(rng, base + 450 * max(a["bedrooms"] - 1, 0) - 250,
                                     base + 450 * max(a["bedrooms"] - 1, 0) + 900, 25, 100)
        a["bathrooms"] = 1 if a["bedrooms"] <= 1 else rng.choice([1, 1.5, 2, 2.5])
        a["size_sqft"] = rng.randrange(300 + 250 * a["bedrooms"], 600 + 400 * a["bedrooms"], 10)
        a["available_from"] = rand_date(rng, (1, 10), (10, 30))
        a["pets_allowed"] = rng.random() < 0.45
        a["furnished"] = rng.random() < 0.35
        a["parking"] = rng.random() < 0.5
        a["in_suite_laundry"] = rng.random() < 0.55
        a["neighbourhood"] = rng.choice(NEIGHBOURHOODS)
        a["lease_months"] = rng.choice([6, 12, 12])
    elif domain == "products":
        a["brand"] = rng.choice(names["brand"])
        a["model"] = f"{rng.choice(['Air', 'Pro', 'Flex', 'Go', 'Max', 'One', 'Edge', 'Core', 'Neo', 'Plus'])} {rng.randint(2, 9)}{rng.choice(['', 's', 'X', 'e'])}"
        a["condition"] = rng.choices(CONDITIONS, [0.6, 0.25, 0.15])[0]
        a["warranty_years"] = rng.choice([1, 1, 2, 3])
        if subtype_family(domain, sub) == "laptop":
            a["ram_gb"] = rng.choice([8, 16, 16, 32, 64] if sub in ("gaming_laptop", "workstation") else [8, 8, 16, 16, 32])
            a["storage_gb"] = rng.choice([256, 512, 512, 1024, 2048])
            a["screen_in"] = rng.choice([13.3, 14.0, 15.6, 16.0, 17.3] if sub != "ultralight" else [13.3, 13.3, 14.0, 15.6])
            a["battery_hours"] = rng.randint(5, 22)
            a["price"] = off_grid(rng, 449, 3499, 10, 100) - 1
            a["touchscreen"] = rng.random() < (0.9 if sub == "convertible" else 0.35)
            a["backlit_keyboard"] = rng.random() < 0.6
        else:
            a["ram_gb"] = rng.choice([4, 6, 8, 8, 12, 16])
            a["storage_gb"] = rng.choice([64, 128, 128, 256, 512])
            a["screen_in"] = rng.choice([7.6, 8.0] if sub == "foldable" else ([5.4, 5.8, 6.1] if sub == "compact_phone" else [6.1, 6.4, 6.7, 6.9]))
            a["battery_hours"] = rng.randint(14, 40)
            a["price"] = off_grid(rng, 149, 2199, 10, 100) - 1
            a["has_5g"] = rng.random() < 0.7
            a["headphone_jack"] = rng.random() < 0.4
            a["expandable_storage"] = rng.random() < 0.4
    elif domain == "recipes":
        while True:
            m = rng.randrange(10, 181, 5)
            if m % 15:
                break
        a["total_minutes"] = m
        a["servings"] = rng.randint(1, 12)
        a["level"] = rng.choice(LEVELS)
        a["vegan"] = rng.random() < 0.35
        a["gluten_free"] = rng.random() < 0.35
        a["nut_free"] = rng.random() < 0.6
        a["calories_per_serving"] = off_grid(rng, 150, 980, 10, 100)
        a["author"] = f"{rng.choice(names['place'])} Kitchen"
    elif domain == "grants":
        a["max_award"] = off_grid(rng, 1000, 60000, 250, 1000)
        a["deadline"] = rand_date(rng, (1, 20), (11, 30))
        a["eligible_applicants"] = rng.choice(opt["elig"])
        if opt.get("stage"):
            a["career_stage"] = rng.choice(STAGES)
        a["matching_funds_required"] = rng.random() < 0.4
        a["free_to_apply"] = rng.random() < 0.7
        a["duration_months"] = rng.choice([3, 6, 12, 12, 18, 24])
        a["funder"] = f"{rng.choice(names['place'])} {rng.choice(['Foundation', 'Fund', 'Trust', 'Council', 'Alliance'])}"
    return a


# ----------------------------------------------------------------------------------------------- fact sheets
BOOL_TEXT = {
    "wheelchair_accessible": ("wheelchair accessible", "not wheelchair accessible"),
    "all_ages": ("all ages welcome, children included", "adults only (18+)"),
    "health_benefits": ("health benefits included", "no health benefits"),
    "pets_allowed": ("pets allowed", "no pets allowed"),
    "furnished": ("furnished", "unfurnished"),
    "parking": ("parking spot included", "no parking included"),
    "in_suite_laundry": ("in-suite laundry", "no in-suite laundry (shared or none)"),
    "touchscreen": ("touchscreen", "no touchscreen"),
    "backlit_keyboard": ("backlit keyboard", "keyboard is not backlit"),
    "has_5g": ("supports 5G", "no 5G (4G only)"),
    "headphone_jack": ("has a 3.5 mm headphone jack", "no headphone jack"),
    "expandable_storage": ("expandable storage via memory card slot", "no memory card slot"),
    "vegan": ("vegan", "not vegan (contains animal products)"),
    "gluten_free": ("gluten-free", "contains gluten"),
    "nut_free": ("nut-free", "contains nuts"),
    "matching_funds_required": ("applicants must provide matching funds", "no matching funds required"),
    "free_to_apply": ("no application fee", "application fee of CA$35"),
}


def fmt_value(attr, v):
    if isinstance(v, bool):
        return BOOL_TEXT[attr][0 if v else 1]
    if attr in ("date",):
        return fmt_date(v)
    if attr in ("application_deadline", "deadline", "available_from"):
        return fmt_date(v)
    if attr == "start_time":
        return fmt_time(v)
    if attr in ("price", "rent_monthly", "pay_annual", "max_award", "pay_hourly"):
        if attr == "price" and v == 0:
            return "free (no charge)"
        s = fmt_money(v)
        return {"rent_monthly": s + " per month", "pay_annual": s + " per year", "pay_hourly": s + " per hour"}.get(attr, s)
    return str(v)


LABELS = {
    "date": "Date", "start_time": "Start time", "duration_minutes": "Duration (minutes)", "price": "Price",
    "level": "Level", "neighbourhood": f"Neighbourhood ({CITY})", "venue": "Venue",
    "wheelchair_accessible": "Accessibility", "all_ages": "Ages", "pay_hourly": "Pay", "pay_annual": "Salary",
    "employment_type": "Employment type", "work_mode": "Work arrangement", "employer": "Employer",
    "application_deadline": "Application deadline", "health_benefits": "Benefits", "bedrooms": "Bedrooms",
    "rent_monthly": "Rent", "bathrooms": "Bathrooms", "size_sqft": "Size (sq ft)", "available_from": "Available from",
    "pets_allowed": "Pets", "furnished": "Furnishing", "parking": "Parking", "in_suite_laundry": "Laundry",
    "lease_months": "Minimum lease (months)", "brand": "Brand", "model": "Model", "condition": "Condition",
    "warranty_years": "Warranty (years)", "ram_gb": "RAM (GB)", "storage_gb": "Storage (GB)",
    "screen_in": "Screen size (inches)", "battery_hours": "Battery life (hours)", "touchscreen": "Touchscreen",
    "backlit_keyboard": "Keyboard", "has_5g": "Network", "headphone_jack": "Headphone jack",
    "expandable_storage": "Memory card", "total_minutes": "Total time (minutes, prep + cook)",
    "servings": "Servings", "vegan": "Vegan", "gluten_free": "Gluten", "nut_free": "Nuts",
    "calories_per_serving": "Calories per serving", "author": "From", "max_award": "Maximum award",
    "deadline": "Application deadline", "eligible_applicants": "Who can apply", "career_stage": "Career stage",
    "matching_funds_required": "Matching funds", "free_to_apply": "Application fee",
    "duration_months": "Project length (months)", "funder": "Funder",
}


def fact_sheet(rec: dict) -> str:
    lines = [f"Item: {DOMAINS[rec['domain']][rec['subtype']][0]}"]
    a = rec["attrs"]
    corr = rec.get("correction")
    for k, v in a.items():
        if corr and k == corr["attr"]:
            continue
        lines.append(f"{LABELS[k]}: {fmt_value(k, v)}")
    if corr:
        k = corr["attr"]
        lines.append(f"{LABELS[k]} - CORRECTION (must be written as an update/correction): first announced as "
                     f"{fmt_value(k, corr['original'])}; now changed to {fmt_value(k, a[k])}. The new value is the "
                     f"current one.")
    return "\n".join(lines)


# ----------------------------------------------------------------------------------------------- constraints
def holds(c: dict, a: dict) -> bool:
    if c["attr"] not in a:
        return False
    v = a[c["attr"]]
    op, x = c["op"], c["value"]
    if op == "<":
        return v < x
    if op == "<=":
        return v <= x
    if op == ">":
        return v > x
    if op == ">=":
        return v >= x
    if op == "==":
        return v == x
    if op == "weekday":
        return weekday_of(v) == x
    if op == "month":
        return v[:7] == x
    raise ValueError(op)


def describe(c: dict) -> str:
    a, op, x = c["attr"], c["op"], c["value"]
    if op == "weekday":
        return {"date": f"takes place on a {x}"}[a]
    if op == "month":
        mname = MONTHS[int(x[5:7]) - 1] + " " + x[:4]
        return {"date": f"takes place in {mname}", "application_deadline": f"application deadline falls in {mname}",
                "deadline": f"application deadline falls in {mname}",
                "available_from": f"becomes available in {mname}"}[a]
    if a in ("date",):
        return f"takes place {'before' if op == '<' else 'after'} {fmt_date(x, False)}"
    if a in ("application_deadline", "deadline"):
        return (f"application deadline is before {fmt_date(x, False)}" if op == "<"
                else f"application deadline is after {fmt_date(x, False)} (still open then)")
    if a == "available_from":
        return f"available to move in before {fmt_date(x, False)}" if op == "<" else f"available from after {fmt_date(x, False)}"
    if a == "start_time":
        return f"starts at {fmt_time(x)} or later" if op == ">=" else f"starts before {fmt_time(x)}"
    if a == "price":
        return f"costs less than {fmt_money(x)}"
    if a == "rent_monthly":
        return f"rent is under {fmt_money(x)} per month"
    if a == "pay_hourly":
        return f"pays at least {fmt_money(x)} per hour"
    if a == "pay_annual":
        return f"salary is at least {fmt_money(x)} per year"
    if a == "max_award":
        return f"its maximum award is at least {fmt_money(x)}"
    if a == "calories_per_serving":
        return f"under {x} calories per serving"
    if a == "total_minutes":
        return f"ready in under {x} minutes total"
    if a == "servings":
        return f"serves at least {x}"
    if a == "bedrooms":
        return f"has at least {x} bedrooms"
    if a == "ram_gb":
        return f"has at least {x} GB of RAM"
    if a == "storage_gb":
        return f"has at least {x} GB of storage" if x < 1024 else f"has at least {x // 1024} TB of storage"
    if a == "screen_in":
        return f"screen is at least {x} inches" if op == ">=" else f"screen is smaller than {x} inches"
    if a == "battery_hours":
        return f"battery life of at least {x} hours"
    if a == "warranty_years":
        return f"comes with at least {x} years of warranty"
    if a == "level":
        return f"is {x} level" if x in LEVELS else f"is {'an' if x[0] in 'aeiou' else 'a'} {x} position"
    if a == "career_stage":
        return f"is for {x} applicants (career stage)"
    if a == "neighbourhood":
        return f"is in the {x} neighbourhood"
    if a == "employment_type":
        return f"is {x}"
    if a == "work_mode":
        return "is fully remote" if x == "remote" else f"is {x}"
    if a == "condition":
        return "is brand-new (not refurbished or open-box)" if x == "new" else f"is in {x} condition"
    if a == "eligible_applicants":
        return f"is open to {x}"
    if isinstance(x, bool):
        return BOOL_TEXT[a][0 if x else 1]
    raise ValueError(c)


def ctype(c: dict) -> str:
    a, op = c["attr"], c["op"]
    if op in ("weekday", "month") or a in ("date", "application_deadline", "deadline", "available_from", "start_time"):
        return "temporal"
    if op in ("<", "<=", ">", ">=") or a in ():
        return "numeric"
    return "catfeat"


# ----------------------------------------------------------------------------------------------- slots
def _first_after(iso: str) -> str:
    """Grid boundary (1st or 15th) strictly after the date."""
    d = dt.date.fromisoformat(iso)
    return (dt.date(d.year, d.month, 15) if d.day < 15 else
            (dt.date(d.year + (d.month == 12), d.month % 12 + 1, 1))).isoformat()


def _first_before(iso: str) -> str:
    d = dt.date.fromisoformat(iso)
    return (dt.date(d.year, d.month, 15) if d.day > 15 else dt.date(d.year, d.month, 1)).isoformat()


def candidate_slots(rng, domain, sub, a) -> list[dict]:
    """Constraints the record satisfies, with thresholds on the grid. Each slot carries how to violate it."""
    s = []

    def add(attr, op, value):
        s.append({"attr": attr, "op": op, "value": value})

    if domain == "events":
        if a["price"] > 0:
            add("price", "<", (a["price"] // 5 + rng.choice([1, 1, 2])) * 5)
        add("date", "weekday", weekday_of(a["date"]))
        add("date", "month", a["date"][:7])
        add("date", rng.choice(["<", ">"]), None)
        add("start_time", rng.choice([">=", "<"]), None)
        if "level" in a:
            add("level", "==", a["level"])
        add("neighbourhood", "==", a["neighbourhood"])
        if a["wheelchair_accessible"]:
            add("wheelchair_accessible", "==", True)
        if a["all_ages"]:
            add("all_ages", "==", True)
    elif domain == "jobs":
        if "pay_hourly" in a:
            add("pay_hourly", ">=", int(a["pay_hourly"]) - rng.choice([0, 1, 2]))
        else:
            add("pay_annual", ">=", (a["pay_annual"] // 5000 - rng.choice([0, 0, 1])) * 5000)
        add("application_deadline", rng.choice(["<", ">", "month"]), None)
        add("level", "==", a["level"])
        add("employment_type", "==", a["employment_type"])
        if a["work_mode"] == "remote":
            add("work_mode", "==", "remote")
        else:
            add("neighbourhood", "==", a["neighbourhood"])
        if a["health_benefits"]:
            add("health_benefits", "==", True)
    elif domain == "rentals":
        add("rent_monthly", "<", (a["rent_monthly"] // 100 + rng.choice([1, 1, 2, 3])) * 100)
        if a["bedrooms"] >= 2:
            add("bedrooms", ">=", max(2, a["bedrooms"] - rng.choice([0, 0, 1])))
        add("available_from", rng.choice(["<", "month"]), None)
        for f in ("pets_allowed", "furnished", "parking", "in_suite_laundry"):
            if a[f]:
                add(f, "==", True)
        add("neighbourhood", "==", a["neighbourhood"])
    elif domain == "products":
        add("price", "<", (a["price"] // 100 + rng.choice([1, 1, 2, 3])) * 100)
        lap = subtype_family(domain, sub) == "laptop"
        rams = [8, 16, 32, 64] if lap else [4, 6, 8, 12, 16]
        if a["ram_gb"] > rams[0]:
            add("ram_gb", ">=", max(r for r in rams if r <= a["ram_gb"]) if rng.random() < 0.7 else
                max([r for r in rams if r < a["ram_gb"]] or [a["ram_gb"]]))
        sts = [256, 512, 1024, 2048] if lap else [64, 128, 256, 512]
        if a["storage_gb"] > sts[0]:
            add("storage_gb", ">=", a["storage_gb"])
        if lap:
            add("screen_in", ">=", 15) if a["screen_in"] >= 15 else add("screen_in", "<", 15)
        else:
            add("screen_in", ">=", 6.5) if a["screen_in"] >= 6.5 else add("screen_in", "<", 6.5)
        add("battery_hours", ">=", a["battery_hours"] - rng.choice([0, 1, 2]))
        if a["condition"] == "new":
            add("condition", "==", "new")
        if a["warranty_years"] >= 2:
            add("warranty_years", ">=", 2)
        for f in ("touchscreen", "backlit_keyboard", "has_5g", "headphone_jack", "expandable_storage"):
            if a.get(f):
                add(f, "==", True)
    elif domain == "recipes":
        add("total_minutes", "<", ((a["total_minutes"] // 15) + 1) * 15)
        if a["servings"] >= 3:
            add("servings", ">=", a["servings"] - rng.choice([0, 0, 1]))
        add("level", "==", a["level"])
        for f in ("vegan", "gluten_free", "nut_free"):
            if a[f]:
                add(f, "==", True)
        add("calories_per_serving", "<", (a["calories_per_serving"] // 100 + 1) * 100)
    elif domain == "grants":
        add("max_award", ">=", (a["max_award"] // 1000 - rng.choice([0, 0, 1, 2])) * 1000 or 1000)
        add("deadline", rng.choice(["<", ">", "month"]), None)
        add("eligible_applicants", "==", a["eligible_applicants"])
        if "career_stage" in a:
            add("career_stage", "==", a["career_stage"])
        if not a["matching_funds_required"]:
            add("matching_funds_required", "==", False)
        if a["free_to_apply"]:
            add("free_to_apply", "==", True)
    # resolve date/time thresholds
    out = []
    for c in s:
        if c["value"] is None:
            v = a[c["attr"]]
            if c["attr"] == "start_time":
                h = int(v[:2])
                c["value"] = f"{h:02d}:00" if c["op"] == ">=" else f"{h + 1:02d}:00"
            elif c["op"] == "month":
                c["value"] = v[:7]
            elif c["op"] == "<":
                b = _first_after(v)
                if rng.random() < 0.5:  # push the boundary a little further out
                    b = _first_after(b)
                c["value"] = b
            elif c["op"] == ">":
                b = _first_before(v)
                c["value"] = b
        assert holds(c, a), (c, a)
        out.append(c)
    return out


def violate(rng, domain, sub, a: dict, c: dict):
    """Copy of attrs that violates constraint c by changing only c's attribute (None if impossible)."""
    b = dict(a)
    k, op, x = c["attr"], c["op"], c["value"]
    for _ in range(50):
        if isinstance(x, bool):
            b[k] = not x
        elif op == "weekday":
            b[k] = (dt.date.fromisoformat(a[k]) + dt.timedelta(days=rng.choice([-3, -2, -1, 1, 2, 3]))).isoformat()
        elif op == "month":
            b[k] = (dt.date.fromisoformat(a[k]) + dt.timedelta(days=7 * rng.choice([-5, -4, 4, 5, 9]))).isoformat()
        elif k in ("date", "application_deadline", "deadline", "available_from"):
            d = dt.date.fromisoformat(x)
            delta = rng.randint(3, 40)
            b[k] = (d + dt.timedelta(days=delta) if op == "<" else d - dt.timedelta(days=delta)).isoformat()
        elif k == "start_time":
            h = int(x[:2])
            nh = h + rng.randint(0, 2) if op == "<" else h - rng.randint(1, 3)
            b[k] = f"{nh:02d}:{rng.choice([15, 30, 45])}"
        elif k in ("price", "rent_monthly"):
            step = 1 if (domain == "events") else (25 if k == "rent_monthly" else 10)
            grid = 5 if domain == "events" else 100
            if op == "<":
                lo = x + step
                v = off_grid(rng, lo, lo + grid * 3, step, grid)
                b[k] = v - 1 if domain == "products" else v
        elif k in ("pay_hourly",):
            b[k] = round(x - rng.randint(1, 3) * 0.25 - rng.randint(0, 3), 2)
            if b[k] == int(b[k]):
                b[k] -= 0.25
        elif k in ("pay_annual",):
            b[k] = off_grid(rng, x - 9000, x - 100, 100, 1000)
        elif k == "max_award":
            b[k] = off_grid(rng, max(250, x - 6000), x - 250, 250, 1000)
        elif k in ("total_minutes",):
            v = rng.randrange(x + 5, x + 60, 5)
            b[k] = v if v % 15 else v + 5
        elif k == "calories_per_serving":
            b[k] = off_grid(rng, x + 10, x + 250, 10, 100)
        elif k in ("servings", "bedrooms", "battery_hours"):
            b[k] = x - rng.randint(1, 2)
            if k == "bedrooms" and b[k] < DOMAINS[domain][sub][2]["beds"][0]:
                return None
        elif k in ("ram_gb", "storage_gb"):
            lap = subtype_family(domain, sub) == "laptop"
            vals = {"ram_gb": [8, 16, 32, 64] if lap else [4, 6, 8, 12, 16],
                    "storage_gb": [256, 512, 1024, 2048] if lap else [64, 128, 256, 512]}[k]
            lower = [v for v in vals if v < x]
            if not lower:
                return None
            b[k] = rng.choice(lower)
        elif k == "screen_in":
            lap = subtype_family(domain, sub) == "laptop"
            vals = ([13.3, 14.0, 15.6, 16.0, 17.3] if lap else [5.4, 5.8, 6.1, 6.4, 6.7, 6.9])
            cand = [v for v in vals if (v < x if op == ">=" else v >= x)]
            if sub == "foldable":
                return None
            b[k] = rng.choice(cand)
        elif k == "warranty_years":
            b[k] = 1
        elif k == "level":
            b[k] = rng.choice([v for v in (LEVELS if x in LEVELS else JOB_LEVELS) if v != x])
        elif k == "career_stage":
            b[k] = rng.choice([v for v in STAGES if v != x])
        elif k == "neighbourhood":
            b[k] = rng.choice([v for v in NEIGHBOURHOODS if v != x])
        elif k == "employment_type":
            b[k] = rng.choice([v for v in ["full-time", "part-time", "contract"] if v != x])
        elif k == "work_mode":
            b[k] = rng.choice(["on-site", "hybrid"])
        elif k == "condition":
            b[k] = rng.choice(["refurbished", "open-box"])
        elif k == "eligible_applicants":
            opts = [e for e in DOMAINS[domain][sub][2]["elig"] if e != x]
            if not opts:
                return None
            b[k] = rng.choice(opts)
        else:
            raise ValueError(c)
        if not holds(c, b) and _valid(b, a, k):
            return b
    return None


def _valid(b, a, k):
    v = b[k]
    if k in ("date", "application_deadline", "deadline", "available_from"):
        d = dt.date.fromisoformat(v)
        return d.year == YEAR and d.day not in (1, 15)
    if k == "start_time":
        return 7 <= int(v[:2]) <= 21
    if k in ("servings", "battery_hours", "price", "rent_monthly", "pay_annual", "max_award", "total_minutes",
             "calories_per_serving", "pay_hourly"):
        return v > 0
    return True
