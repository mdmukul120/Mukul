#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
বাংলাদেশ জাতীয় ক্রিকেট দলের (পুরুষ ও নারী) সকল আন্তর্জাতিক খেলোয়াড়ের
নাম, বাংলা নাম, ছবি ও প্রোফাইল-লিংক এক জায়গায় JSON আকারে সংগ্রহ করে।

সূত্র: English Wikipedia (ক্যাটাগরি + পেজ ইমেজ) এবং Wikidata / Wikimedia Commons।

আউটপুট:
  output/bangladesh_cricketers.json   -> সম্পূর্ণ ডেটাসেট
  output/bangladesh_cricketers.html   -> ছবিসহ গ্যালারি প্রিভিউ

চালানোর নিয়ম:
  python bangladesh_cricketers.py
"""

import json
import os
import re
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

ENWIKI_API = "https://en.wikipedia.org/w/api.php"
BNWIKI_API = "https://bn.wikipedia.org/w/api.php"
WIKIDATA_API = "https://www.wikidata.org/w/api.php"
COMMONS_FILE_PATH = "https://commons.wikimedia.org/wiki/Special:FilePath/"

USER_AGENT = (
    "MukulCricketDataset/1.0 "
    "(https://github.com/mdmukul120/Mukul; Bangladesh cricket players dataset) "
    "python-urllib/3"
)

OUT_DIR = "output"
JSON_PATH = os.path.join(OUT_DIR, "bangladesh_cricketers.json")
HTML_PATH = os.path.join(OUT_DIR, "bangladesh_cricketers.html")

# (gender, format, wikipedia category)
CATEGORIES = [
    ("men", "Test", "Category:Bangladesh Test cricketers"),
    ("men", "ODI", "Category:Bangladesh One Day International cricketers"),
    ("men", "T20I", "Category:Bangladesh Twenty20 International cricketers"),
    ("women", "ODI", "Category:Bangladesh women One Day International cricketers"),
    ("women", "T20I", "Category:Bangladesh women Twenty20 International cricketers"),
]

FORMAT_ORDER = {"Test": 0, "ODI": 1, "T20I": 2}


# --------------------------------------------------------------------------- #
# HTTP helpers
# --------------------------------------------------------------------------- #
def http_json(url, params=None, payload=None, retries=5):
    if params is not None:
        url = url + "?" + urllib.parse.urlencode(params)

    body = None
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if payload is not None:
        body = urllib.parse.urlencode(payload, doseq=True).encode("utf-8")
        headers["Content-Type"] = "application/x-www-form-urlencoded"

    last_error = None

    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, data=body, headers=headers)
            with urllib.request.urlopen(req, timeout=90) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            time.sleep(2 * (attempt + 1))

    raise RuntimeError("Failed to fetch {}: {}".format(url, last_error))


def chunked(seq, size):
    for i in range(0, len(seq), size):
        yield seq[i : i + size]


# --------------------------------------------------------------------------- #
# 1. ক্যাটাগরি থেকে খেলোয়াড়ের নাম
# --------------------------------------------------------------------------- #
def category_members(category):
    titles, cont = [], {}

    while True:
        params = {
            "action": "query",
            "list": "categorymembers",
            "cmtitle": category,
            "cmlimit": "500",
            "cmtype": "page",
            "cmprop": "title",
            "format": "json",
            "formatversion": "2",
        }
        params.update(cont)
        data = http_json(ENWIKI_API, params)

        for member in data.get("query", {}).get("categorymembers", []):
            title = member["title"]
            if title.startswith("List of "):
                continue
            titles.append(title)

        if "continue" in data:
            cont = data["continue"]
        else:
            break

    return titles


# --------------------------------------------------------------------------- #
# 2. প্রতিটি পেজের ছবি, বাংলা নাম, উইকিডেটা আইডি
# --------------------------------------------------------------------------- #
def page_details(titles):
    info = {}

    for group in chunked(titles, 50):
        params = {
            "action": "query",
            "prop": "pageimages|pageprops|langlinks|info",
            "piprop": "thumbnail|original",
            "pithumbsize": "640",
            "ppprop": "wikibase_item",
            "lllang": "bn",
            "lllimit": "500",
            "inprop": "url",
            "redirects": "1",
            "titles": "|".join(group),
            "format": "json",
            "formatversion": "2",
        }
        data = http_json(ENWIKI_API, params)
        query = data.get("query", {})

        alias = {}
        for item in query.get("normalized", []):
            alias[item["to"]] = item["from"]
        for item in query.get("redirects", []):
            alias[item["to"]] = item["from"]

        for page in query.get("pages", []):
            title = page.get("title")
            info[title] = page
            if title in alias:
                info[alias[title]] = page

    return info


BANGLADESH = "বাংলাদেশ"


def clean_name(title):
    return re.sub(r"\s*\([^)]*\)\s*$", "", title).strip()


BN_WORDS = {
    "abdul": "আব্দুল", "abdur": "আব্দুর", "abu": "আবু", "afif": "আফিফ",
    "aftab": "আফতাব", "ahmed": "আহমেদ", "akter": "আক্তার", "ali": "আলী",
    "al": "আল", "aminul": "আমিনুল", "amit": "অমিত", "anamul": "আনামুল",
    "arafat": "আরাফাত", "ashraful": "আশরাফুল", "ayesha": "আয়েশা",
    "azmin": "আযমিন", "fargana": "ফারগানা", "fahima": "ফাহিমা",
    "hamin": "হামিন", "hasan": "হাসান", "hasanul": "হাসানুল",
    "haque": "হক", "hossain": "হোসেন", "imrul": "ইমরুল", "iqbal": "ইকবাল",
    "islam": "ইসলাম", "jaker": "জাকের", "jahanara": "জাহানারা",
    "jubair": "জুবায়ের", "kamrul": "কামরুল", "kapali": "কাপালী",
    "khan": "খান", "khatun": "খাতুন", "khaled": "খালেদ", "lata": "লতা",
    "litton": "লিটন", "mahmud": "মাহমুদ", "mahmudullah": "মাহমুদুল্লাহ",
    "marufa": "মারুফা", "mashrafe": "মাশরাফি", "mehidy": "মেহেদী",
    "mina": "মিনা", "mithun": "মিথুন", "mohammad": "মোহাম্মদ",
    "mohammed": "মোহাম্মদ", "mominul": "মমিনুল", "moni": "মণি",
    "mosaddek": "মোসাদ্দেক", "mushfiqur": "মুশফিকুর", "mustafizur": "মুস্তাফিজুর",
    "naeem": "নাঈম", "nahid": "নাহিদ", "nahida": "নাহিদা",
    "najmul": "নাজমুল", "nasir": "নাসির", "nasum": "নাসুম",
    "nazmul": "নাজমুল", "nigina": "নিগিনা", "nurul": "নূরুল",
    "parvin": "পারভীন", "panna": "পন্না", "rabeya": "রাবেয়া",
    "rafique": "রফিক", "rahim": "রহিম", "rahman": "রহমান",
    "rana": "রানা", "rasel": "রাসেল", "ritu": "রিতু", "rob": "রব",
    "rubel": "রুবেল", "rumana": "রুমানা", "sabbir": "সাব্বির",
    "saif": "সাইফ", "saifuddin": "সাইফুদ্দিন", "sajidul": "সাজিদুল",
    "salma": "সালমা", "samiur": "সামিউর", "sarkar": "সরকার",
    "shafiul": "শফিউল", "shahadat": "শাহাদাত", "shahid": "শাহিদ",
    "shahriar": "শাহরিয়ার", "shakib": "সাকিব", "shanto": "শান্ত",
    "sharmin": "শারমিন", "siddique": "সিদ্দিকী", "sohana": "সোহানা",
    "soumya": "সৌম্য", "sultana": "সুলতানা", "sumaiya": "সুমাইয়া",
    "tamim": "তামিম", "taijul": "তাইজুল", "taskin": "তাসকিন",
    "tanzid": "তানজিদ", "tanzim": "তানজিম", "towhid": "তৌহিদ",
    "yasin": "ইয়াসিন", "zakir": "জাকির", "ziaur": "জিয়াউর",
    "zunaed": "জুনায়েদ", "miraz": "মিরাজ", "akram": "আকরাম",
    "enamul": "এনামুল", "faisal": "ফয়সাল", "farhad": "ফরহাদ",
    "habibul": "হাবিবুল", "hafizur": "হাফিজুর", "hamidul": "হামিদুল",
    "hasibul": "হাসিবুল", "junaid": "জুনাইদ", "kazi": "কাজী",
    "khaleda": "খালেদা", "manjural": "মঞ্জুরুল", "mehrab": "মেহরাব",
    "muktar": "মুক্তার", "munim": "মুনিম", "nazimuddin": "নাজিমউদ্দিন",
    "nazmus": "নাজমুস", "neyamur": "নিয়ামুর", "nur": "নূর",
    "rakibul": "রাকিবুল", "raqibul": "রাকিবুল", "robiul": "রবিউল",
    "rony": "রনি", "rumman": "রুম্মান", "sanzumul": "সানজুমুল",
    "shahidul": "শাহিদুল", "shamim": "শামিম", "shamsur": "শামসুর",
    "shohidul": "শহিদুল", "shoriful": "শরিফুল", "shuvagata": "শুভাগত",
    "suhrawadi": "সোহরাওয়ার্দী", "syed": "সৈয়দ", "talha": "তালহা",
    "tanbir": "তানবীর", "tanvir": "তানভীর", "tapash": "তপশ",
    "tareq": "তারেক", "tushar": "তুষার", "wahidul": "ওয়াহিদুল",
    "yasir": "ইয়াসির", "zahid": "জাহিদ", "zia": "জিয়া",
    "javed": "জাভেদ", "omar": "ওমর", "mohammad.": "মোহাম্মদ",
    "moniruzzaman": "মনিরুজ্জামান", "golam": "গোলাম", "faruk": "ফারুক",
    "faruque": "ফারুক", "athar": "আথার", "razzak": "রাজ্জাক",
    "abedin": "আবেদীন", "hoque": "হক", "rumana": "রুমানা",
    "sobhana": "সোহানা", "mostary": "মোস্তারি", "murshida": "মুর্শিদা",
    "sanjida": "সানজিদা", "shorna": "শর্না", "sharmin": "শারমিন",
    "sumaiya": "সুমাইয়া", "fariha": "ফারিহা", "trisna": "ত্রিসনা",
    "nishita": "নিশিতা", "dilara": "দিলারা", "jannatul": "জান্নাতুল",
    "ferdus": "ফেরদৌস", "khadija": "খাদিজা", "kubra": "কুবরা",
    "shaila": "শাইলা", "sharmin": "শারমিন", "tithy": "তিথি",
    "nuzhat": "নুজহাত", "tasnia": "তাসনিয়া", "ishma": "ইশমা",
    "tanjim": "তানজিম", "yesmin": "ইয়াসমিন", "shathira": "শাথিরা",
    "jakir": "জাকির", "ayasha": "আয়েশা", "suraiya": "সুরাইয়া",
    "azmin": "আযমিন", "shohely": "সোহেলী", "tazia": "তাজিয়া",
    "chamely": "চামেলি", "shahanaz": "শাহানাজ", "sabikun": "সাবিকুন",
    "nahar": "নাহার", "nehar": "নেহার", "puja": "পূজা",
    "chakraborty": "চক্রবর্তী", "habiba": "হাবিবা", "lily": "লিলি",
    "rani": "রানী", "shathi": "শাথী", "shorifa": "শরিফা",
    "shadman": "শাদমান", "mahfijul": "মাহফিজুল", "nishi": "নিশি",
    "taj": "তাজ", "habiba": "হাবিবা", "rabeya": "রাবেয়া",
    "sultana": "সুলতানা", "akhter": "আখতার", "rubya": "রুবিয়া",
    "haider": "হায়দার", "shaila": "শাইলা", "sharmin": "শারমিন",
}


def transcribe_bn(name, gender="men"):
    """বাংলা উইকি আর্টিকেল না থাকলে নামের বাংলা প্রতিলিপি।"""
    parts = re.split(r"[\s\-]+", name)
    out = []
    unknown = 0
    for part in parts:
        key = re.sub(r"[^a-zA-Z]", "", part).lower()
        if not key:
            continue
        if key in BN_WORDS:
            out.append(BN_WORDS[key])
        else:
            out.append(part)
            unknown += 1

    base = " ".join(out)
    # কোনো অংশ অনুবাদ না হলে পুরো ইংরেজি নামই রাখা হয় (মিশ্র বর্ণমালা এড়াতে)
    if unknown:
        base = name
    descriptor = "মহিলা ক্রিকেটার" if gender == "women" else "ক্রিকেটার"
    return "{} ({}), {}".format(base, descriptor, BANGLADESH)


def slugify(text):
    text = clean_name(text)
    text = unicodedata.normalize("NFKD", text)
    text = text.encode("ascii", "ignore").decode("ascii")
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()
    return text or "player"


def commons_url(filename, width=None):
    url = COMMONS_FILE_PATH + urllib.parse.quote(filename.replace(" ", "_"))
    if width:
        url += "?width={}".format(width)
    return url


# --------------------------------------------------------------------------- #
# 3. যাদের পেজে ছবি নেই, তাদের Wikidata P18 (ছবি) থেকে নেওয়া
# --------------------------------------------------------------------------- #
def fetch_wikidata_images(qids):
    images = {}

    for group in chunked(sorted(qids), 45):
        params = {
            "action": "wbgetentities",
            "ids": "|".join(group),
            "props": "claims",
            "format": "json",
        }
        try:
            data = http_json(WIKIDATA_API, params)
        except RuntimeError as exc:
            print("  ! Wikidata batch skipped:", exc)
            continue

        for qid, entity in data.get("entities", {}).items():
            claims = (entity.get("claims") or {}).get("P18") or []
            if not claims:
                continue
            snak = claims[0].get("mainsnak", {})
            filename = (snak.get("datavalue") or {}).get("value")
            if filename:
                images[qid] = filename

    return images


# --------------------------------------------------------------------------- #
# 3b. ESPNcricinfo: প্রোফাইল লিংক ও ছবি
# --------------------------------------------------------------------------- #
CRICINFO_PROFILE_RE = re.compile(
    r"\[\[\s*([^\]|]+?)\s*(?:\|\s*[^\]]+?)?\s*\]\].*?"
    r"espncricinfo\.com/(?:cricketers?|player|ci/content/player)/([a-z0-9-]+?)"
    r"(?:\?[^\s|\]]*)?[\s|]",
    re.IGNORECASE | re.DOTALL,
)

CRICINFO_GENERIC_IDS = {"search", "index", "bangladesh", "records", "team", "archive"}

LIST_PAGES = {
    "men": [
        "List of Bangladesh Test cricketers",
        "List of Bangladesh ODI cricketers",
        "List of Bangladesh Twenty20 International cricketers",
    ],
    "women": [
        "List of Bangladesh women ODI cricketers",
        "List of Bangladesh women Twenty20 International cricketers",
    ],
}


def normalize_name(name):
    name = re.sub(r"\([^)]*\)", " ", name)
    name = re.sub(r"[^a-z ]+", " ", name.lower())
    return re.sub(r"\s+", " ", name).strip()


def is_valid_cricinfo_id(profile_id):
    return (
        profile_id
        and profile_id not in CRICINFO_GENERIC_IDS
        and re.search(r"[a-z]", profile_id)
        and ("-" in profile_id or re.search(r"\d", profile_id) or len(profile_id) > 4)
    )


def fetch_list_page_links(page_title):
    """List পেজের wikitext থেকে {normalized name: cricinfo url}।"""
    data = http_json(
        ENWIKI_API,
        {
            "action": "parse",
            "page": page_title,
            "prop": "wikitext",
            "format": "json",
            "formatversion": "2",
            "redirects": "1",
        },
    )
    wikitext = data.get("parse", {}).get("wikitext", "")
    links = {}

    # ব্লক = "|-" দিয়ে আলাদা করা টেবিল সারি
    for row in re.split(r"\n\s*\|-", wikitext):
        if "espncricinfo.com" not in row:
            continue

        names = re.findall(r"\[\[\s*([^\]|]+?)\s*(?:\||\]\])", row)
        profile = re.search(
            r"espncricinfo\.com/(?:cricketers?|player|ci/content/player)/([a-z0-9-]+)",
            row,
            re.IGNORECASE,
        )
        if not names or not profile:
            continue
        profile_id = profile.group(1).split("?")[0].split("#")[0].strip("/").lower()
        if not is_valid_cricinfo_id(profile_id):
            continue

        url = "https://www.espncricinfo.com/cricketers/{}".format(profile_id)
        links.setdefault(normalize_name(names[0]), url)
        if len(names) > 1:
            links.setdefault(normalize_name(names[-1]), url)
    return links


def add_cricinfo_links(players):
    links = {}
    for gender, pages in LIST_PAGES.items():
        for page_title in pages:
            try:
                found = fetch_list_page_links(page_title)
            except RuntimeError as exc:
                print("  ! {} skipped: {}".format(page_title, exc))
                continue
            links.update(found)
            print("   {:<58} {:>3} লিংক".format(page_title, len(found)))

    matched = 0
    for player in players:
        url = links.get(normalize_name(player["name"]))
        if not url:
            url = links.get(normalize_name(player["page_title"]))
        if url:
            player["cricinfo"] = url
            matched += 1
    print("→ ESPNcricinfo লিংক পাওয়া গেছে: {}/{}".format(matched, len(players)))


CRICINFO_EXT_RE = re.compile(
    r"https?://(?:[a-z0-9-]+\.)*(?:espn)?cricinfo\.com/(?:cricketers?|player|ci/content/player)/([a-z0-9-]+)",
    re.IGNORECASE,
)
CRICINFO_EXT_NUMERIC_RE = re.compile(
    r"cricinfo\.com/ci/content/player/(\d+)\.html", re.IGNORECASE
)


def add_cricinfo_links_from_extlinks(players):
    """যাদের লিস্ট পেজে পাওয়া যায়নি, তাদের উইকি পেজের extlinks থেকে।"""
    pending = [p for p in players if not p.get("cricinfo")]
    found = 0

    for group in chunked(pending, 40):
        titles = [p["page_title"] for p in group]
        try:
            data = http_json(
                ENWIKI_API,
                {
                    "action": "query",
                    "prop": "extlinks",
                    "ellimit": "500",
                    "titles": "|".join(titles),
                    "redirects": "1",
                    "format": "json",
                    "formatversion": "2",
                },
            )
        except RuntimeError:
            continue

        by_title = {}
        for page in data.get("query", {}).get("pages", []):
            by_title[page.get("title")] = page.get("extlinks", [])
        for normalized in data.get("query", {}).get("normalized", []):
            by_title[normalized["from"]] = by_title.get(normalized["to"], [])
        for redirect in data.get("query", {}).get("redirects", []):
            by_title[redirect["from"]] = by_title.get(redirect["to"], [])

        for player in group:
            for link in by_title.get(player["page_title"], []):
                raw_url = link.get("url", "")
                profile_id = None
                match = CRICINFO_EXT_RE.search(raw_url)
                if match:
                    profile_id = match.group(1).split("?")[0].strip("/").lower()
                else:
                    numeric = CRICINFO_EXT_NUMERIC_RE.search(raw_url)
                    if numeric:
                        profile_id = numeric.group(1)
                if not profile_id:
                    continue
                if not profile_id.isdigit() and not is_valid_cricinfo_id(profile_id):
                    continue
                player["cricinfo"] = "https://www.espncricinfo.com/cricketers/{}".format(profile_id)
                found += 1
                break

    print("→ extlinks থেকে অতিরিক্ত cricinfo লিংক: {}".format(found))


# --------------------------------------------------------------------------- #
# 3c. ২য় পাস: বাংলা উইকি ক্যাটাগরি + Wikidata sitelinks
# --------------------------------------------------------------------------- #
BN_CATEGORIES = [
    "বিষয়শ্রেণী:বাংলাদেশ জাতীয় ক্রিকেট দলের ক্রিকেটার",
    "বিষয়শ্রেণী:বাংলাদেশের টেস্ট ক্রিকেটার",
    "বিষয়শ্রেণী:বাংলাদেশের একদিনের আন্তর্জাতিক ক্রিকেটার",
    "বিষয়শ্রেণী:বাংলাদেশের টুয়েন্টি২০ আন্তর্জাতিক ক্রিকেটার",
    "বিষয়শ্রেণী:বাংলাদেশের নারী ক্রিকেটার",
    "বিষয়শ্রেণী:বাংলাদেশী ক্রিকেটার",
]


def bn_category_pages():
    pages = {}
    for category in BN_CATEGORIES:
        try:
            data = http_json(
                BNWIKI_API,
                {
                    "action": "query",
                    "list": "categorymembers",
                    "cmtitle": category,
                    "cmlimit": "500",
                    "cmtype": "page",
                    "cmprop": "title",
                    "format": "json",
                    "formatversion": "2",
                },
            )
        except RuntimeError:
            continue
        for member in data.get("query", {}).get("categorymembers", []):
            title = member["title"]
            if title.startswith("তালিকা") or "list of" in title.lower():
                continue
            pages[title] = category
    return pages


def enrich_from_bn_categories(players):
    bn_pages = bn_category_pages()
    print("→ বাংলা উইকি থেকে {} ক্রিকেটার পাওয়া গেছে".format(len(bn_pages)))
    if not bn_pages:
        return

    # bn পেজের সাথে সংযুক্ত ইংরেজি নাম বের করার জন্য langlinks
    by_en_name = {}
    for group in chunked(sorted(bn_pages), 40):
        try:
            data = http_json(
                BNWIKI_API,
                {
                    "action": "query",
                    "prop": "langlinks|pageimages",
                    "lllang": "en",
                    "lllimit": "500",
                    "piprop": "thumbnail",
                    "pithumbsize": "640",
                    "titles": "|".join(group),
                    "format": "json",
                    "formatversion": "2",
                },
            )
        except RuntimeError:
            continue
        for page in data.get("query", {}).get("pages", []):
            en_name = None
            for link in page.get("langlinks", []):
                if link.get("lang") == "en":
                    en_name = link.get("title")
                    break
            key = normalize_name(en_name or page["title"])
            by_en_name[key] = {
                "bn_title": re.sub(r"\s*\([^)]*\)\s*$", "", page["title"]).strip(),
                "image": (page.get("thumbnail") or {}).get("source"),
            }

    updated_bn = updated_img = 0
    for player in players:
        info = by_en_name.get(normalize_name(player["name"])) or by_en_name.get(
            normalize_name(player["page_title"])
        )
        if not info:
            continue
        if player.get("name_bn_source") != "bn.wikipedia":
            player["name_bn"] = info["bn_title"]
            player["name_bn_source"] = "bn.wikipedia"
            updated_bn += 1
        if not player.get("image") and info["image"]:
            player["image"] = info["image"]
            updated_img += 1

    print("   নাম আপডেট: {} | নতুন ছবি: {}".format(updated_bn, updated_img))


def enrich_from_wikidata_sitelinks(players):
    """যাদের এখনো ছবি নেই: Wikidata → enwiki pageimage (সর্বশেষ চেষ্টা)।"""
    pending = {}
    for player in players:
        if player.get("image") or not player.get("wikidata"):
            continue
        qid = player["wikidata"].rsplit("/", 1)[-1]
        pending[qid] = player
    if not pending:
        return

    print("→ {} জনের ছবি Wikidata sitelinks থেকে শেষ চেষ্টা...".format(len(pending)))
    found = 0
    for group in chunked(sorted(pending), 40):
        try:
            data = http_json(
                WIKIDATA_API,
                {
                    "action": "wbgetentities",
                    "ids": "|".join(group),
                    "props": "sitelinks",
                    "sitefilter": "enwiki",
                    "format": "json",
                },
            )
        except RuntimeError:
            continue
        titles = []
        qid_by_title = {}
        for qid, entity in data.get("entities", {}).items():
            sitelink = (entity.get("sitelinks") or {}).get("enwiki")
            if sitelink:
                titles.append(sitelink["title"])
                qid_by_title[sitelink["title"]] = qid
        if not titles:
            continue
        try:
            page_data = http_json(
                ENWIKI_API,
                {
                    "action": "query",
                    "prop": "pageimages",
                    "piprop": "thumbnail",
                    "pithumbsize": "640",
                    "titles": "|".join(titles),
                    "redirects": "1",
                    "format": "json",
                    "formatversion": "2",
                },
            )
        except RuntimeError:
            continue
        for page in page_data.get("query", {}).get("pages", []):
            thumb = (page.get("thumbnail") or {}).get("source")
            qid = qid_by_title.get(page.get("title"))
            if thumb and qid in pending:
                pending[qid]["image"] = thumb
                found += 1
    print("   নতুন ছবি পাওয়া গেছে: {}".format(found))


# --------------------------------------------------------------------------- #
# 3d. মুক্ত-লাইসেন্স ছবির অতিরিক্ত সূত্র: Commons ক্যাটাগরি ও নিবন্ধের ছবি
# --------------------------------------------------------------------------- #
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
BAD_IMAGE_WORDS = (
    "logo", "flag", "map", "diagram", "chart", "graph", "icon", "signature",
    "autograph", "stadium", "ground", "trophy", "cup", "team", "squad", "group",
    "portrait_of", "plaque", "statue", "grave", "grave_", "headstone",
)
GOOD_IMAGE_EXT = (".jpg", ".jpeg", ".png", ".webp")


def _looks_like_person_photo(filename, name_tokens):
    low = filename.lower()
    if not low.endswith(GOOD_IMAGE_EXT):
        return False
    if any(bad in low for bad in BAD_IMAGE_WORDS):
        return False
    # নামের অন্তত একটি অংশ ফাইলের নামে থাকলে
    return any(token in low for token in name_tokens if len(token) > 3)


def enrich_from_commons_categories(players):
    """Wikidata-র commonswiki sitelink → Commons ক্যাটাগরির প্রথম উপযুক্ত ছবি।"""
    pending = {}
    for player in players:
        if player.get("image") or not player.get("wikidata"):
            continue
        pending[player["wikidata"].rsplit("/", 1)[-1]] = player
    if not pending:
        return

    print("→ {} জনের ছবি Commons ক্যাটাগরি থেকে খোঁজা হচ্ছে...".format(len(pending)))
    categories = {}
    for group in chunked(sorted(pending), 45):
        try:
            data = http_json(
                WIKIDATA_API,
                {
                    "action": "wbgetentities",
                    "ids": "|".join(group),
                    "props": "sitelinks",
                    "sitefilter": "commonswiki",
                    "format": "json",
                },
            )
        except RuntimeError:
            continue
        for qid, entity in data.get("entities", {}).items():
            sitelink = (entity.get("sitelinks") or {}).get("commonswiki")
            if sitelink:
                categories[qid] = sitelink["title"]

    found = 0
    for qid, category in categories.items():
        player = pending.get(qid)
        if not player:
            continue
        tokens = [t.lower() for t in player["name"].split() if len(t) > 3]
        try:
            data = http_json(
                COMMONS_API,
                {
                    "action": "query",
                    "list": "categorymembers",
                    "cmtitle": category if category.startswith("Category:") else "Category:" + category,
                    "cmtype": "file",
                    "cmlimit": "25",
                    "cmprop": "title",
                    "format": "json",
                    "formatversion": "2",
                },
            )
        except RuntimeError:
            continue
        for member in data.get("query", {}).get("categorymembers", []):
            title = member["title"].replace("File:", "")
            if not _looks_like_person_photo(title, tokens):
                continue
            player["image"] = commons_url(title, width=640)
            player["image_original"] = commons_url(title)
            player["image_page"] = "https://commons.wikimedia.org/wiki/File:" + urllib.parse.quote(
                title.replace(" ", "_")
            )
            player["image_source"] = "Wikimedia Commons"
            found += 1
            break

    print("   Commons ক্যাটাগরি থেকে নতুন ছবি: {}".format(found))


def enrich_from_article_images(players):
    """ইংরেজি নিবন্ধের ভেতরের ছবি থেকে খেলোয়াড়ের ছবি (মুক্ত লাইসেন্স)।"""
    pending = [p for p in players if not p.get("image")]
    if not pending:
        return

    print("→ {} জনের ছবি নিবন্ধের ভেতরের ফাইল থেকে খোঁজা হচ্ছে...".format(len(pending)))
    found = 0
    for group in chunked(pending, 25):
        titles = [p["page_title"] for p in group]
        try:
            data = http_json(
                ENWIKI_API,
                {
                    "action": "query",
                    "prop": "images",
                    "imlimit": "100",
                    "titles": "|".join(titles),
                    "redirects": "1",
                    "format": "json",
                    "formatversion": "2",
                },
            )
        except RuntimeError:
            continue

        by_title = {}
        for page in data.get("query", {}).get("pages", []):
            by_title[page.get("title")] = page.get("images", [])
        for normalized in data.get("query", {}).get("normalized", []):
            by_title[normalized["from"]] = by_title.get(normalized["to"], [])
        for redirect in data.get("query", {}).get("redirects", []):
            by_title[redirect["from"]] = by_title.get(redirect["to"], [])

        for player in group:
            tokens = [t.lower() for t in player["name"].split() if len(t) > 3]
            for img in by_title.get(player["page_title"], []):
                filename = img["title"].replace("File:", "")
                if not _looks_like_person_photo(filename, tokens):
                    continue
                player["image"] = commons_url(filename, width=640)
                player["image_original"] = commons_url(filename)
                player["image_page"] = "https://commons.wikimedia.org/wiki/File:" + urllib.parse.quote(
                    filename.replace(" ", "_")
                )
                player["image_source"] = "Wikimedia Commons"
                found += 1
                break

    print("   নিবন্ধের ভেতরের ছবি থেকে নতুন: {}".format(found))


# --------------------------------------------------------------------------- #
# 4. ডেটাসেট তৈরি
# --------------------------------------------------------------------------- #
def build_dataset():
    print("→ ক্যাটাগরি থেকে খেলোয়াড়ের তালিকা আনা হচ্ছে...")
    members = {}
    for gender, fmt, category in CATEGORIES:
        titles = category_members(category)
        print("   {:<52} {:>3} জন".format(category.replace("Category:", ""), len(titles)))
        for title in titles:
            entry = members.setdefault(title, {"gender": gender, "formats": set()})
            entry["formats"].add(fmt)
            if gender == "women":
                entry["gender"] = "women"

    all_titles = sorted(members)
    print("→ মোট অনন্য খেলোয়াড়: {}".format(len(all_titles)))

    print("→ ছবি ও প্রোফাইল তথ্য আনা হচ্ছে...")
    details = page_details(all_titles)

    players, missing_image = [], []
    seen_ids = {}

    for title in all_titles:
        page = details.get(title)
        gender = members[title]["gender"]
        formats = sorted(members[title]["formats"], key=lambda f: FORMAT_ORDER.get(f, 9))

        if not page or page.get("missing"):
            players.append(
                {
                    "id": slugify(clean_name(title)),
                    "name": clean_name(title),
                    "name_bn": None,
                    "gender": gender,
                    "formats": formats,
                    "image": None,
                    "image_original": None,
                    "image_page": None,
                    "wikipedia": "https://en.wikipedia.org/wiki/"
                    + urllib.parse.quote(title.replace(" ", "_")),
                    "wikidata": None,
                    "cricinfo": None,
                    "page_title": title,
                }
            )
            continue

        bn_title = None
        for langlink in page.get("langlinks", []):
            if langlink.get("lang") == "bn":
                bn_title = re.sub(r"\s*\([^)]*\)\s*$", "", langlink.get("title")).strip()
                break
        name_bn = bn_title

        thumbnail = (page.get("thumbnail") or {}).get("source")
        original = (page.get("original") or {}).get("source")
        image_file = page.get("pageimage")

        if not image_file and thumbnail:
            match = re.search(r"/commons/(?:thumb/)?[0-9a-f]/[0-9a-f]{2}/([^/]+?)(?:/|\?|$)", thumbnail)
            if match:
                image_file = urllib.parse.unquote(match.group(1))

        if not thumbnail and image_file:
            thumbnail = commons_url(image_file, width=640)
        if not original and image_file:
            original = commons_url(image_file)

        if not thumbnail:
            image_file = None

        qid = (page.get("pageprops") or {}).get("wikibase_item")
        if not thumbnail and qid:
            missing_image.append(qid)

        base_id = slugify(clean_name(title))
        seen_ids[base_id] = seen_ids.get(base_id, 0) + 1
        player_id = base_id if seen_ids[base_id] == 1 else "{}-{}".format(base_id, seen_ids[base_id])

        players.append(
            {
                "id": player_id,
                "name": clean_name(title),
                "name_bn": name_bn,
                "gender": gender,
                "formats": formats,
                "image": thumbnail,
                "image_original": original,
                "image_page": (
                    "https://commons.wikimedia.org/wiki/File:"
                    + urllib.parse.quote(image_file.replace(" ", "_"))
                    if image_file
                    else None
                ),
                "wikipedia": page.get("fullurl")
                or "https://en.wikipedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_")),
                "wikidata": "https://www.wikidata.org/wiki/{}".format(qid) if qid else None,
                "cricinfo": None,
                "page_title": title,
                "_qid": qid,
            }
        )

    if missing_image:
        print("→ {} জনের ছবি Wikidata (P18) থেকে খোঁজা হচ্ছে...".format(len(missing_image)))
        p18 = fetch_wikidata_images(set(missing_image))
        for player in players:
            qid = player.get("_qid")
            if not player["image"] and qid in p18:
                filename = p18[qid]
                player["image"] = commons_url(filename, width=640)
                player["image_original"] = commons_url(filename)
                player["image_page"] = "https://commons.wikimedia.org/wiki/File:" + urllib.parse.quote(
                    filename.replace(" ", "_")
                )

    # বাংলা উইকি পেজে ছবি থাকলে সেটাও ব্যবহার করা হয়
    remaining = [p for p in players if not p["image"] and p["name_bn"]]
    if remaining:
        print("→ {} জনের ছবি বাংলা উইকি থেকে খোঁজা হচ্ছে...".format(len(remaining)))
        bn_images = {}
        for group in chunked([p["name_bn"] for p in remaining], 40):
            params = {
                "action": "query",
                "prop": "pageimages",
                "piprop": "thumbnail",
                "pithumbsize": "640",
                "titles": "|".join(group),
                "format": "json",
                "formatversion": "2",
            }
            try:
                data = http_json(BNWIKI_API, params)
            except RuntimeError:
                break
            for page in data.get("query", {}).get("pages", []):
                if page.get("thumbnail"):
                    bn_images[page["title"]] = page["thumbnail"]["source"]
        for player in players:
            if not player["image"] and player["name_bn"] in bn_images:
                player["image"] = bn_images[player["name_bn"]]

    print("→ ESPNcricinfo প্রোফাইল লিংক যোগ হচ্ছে...")
    add_cricinfo_links(players)
    add_cricinfo_links_from_extlinks(players)

    # ২য় পাস: বাংলা উইকির ক্রিকেটার ক্যাটাগরি থেকে নাম/ছবি
    enrich_from_bn_categories(players)

    # বাংলা উইকি আর্টিকেল না থাকলে প্রতিলিপি + বাংলা বর্ণনা
    for player in players:
        if player.get("name_bn"):
            player.setdefault("name_bn_source", "bn.wikipedia")
        else:
            player["name_bn"] = transcribe_bn(player["name"], player["gender"])
            player["name_bn_source"] = "transliteration"

    enrich_from_wikidata_sitelinks(players)
    enrich_from_commons_categories(players)
    enrich_from_article_images(players)

    # ছবির অ্যাট্রিবিউশন পেজ (Wikimedia URL থেকে) সর্বদা পূরণ করা
    for player in players:
        if player.get("image") and not player.get("image_page"):
            match = re.search(
                r"/(?:commons|wikipedia/commons)/(?:thumb/)?[0-9a-f]/[0-9a-f]{2}/([^/]+?)(?:/|\?|$)",
                player["image"],
            )
            if match:
                player["image_page"] = "https://commons.wikimedia.org/wiki/File:" + urllib.parse.quote(
                    urllib.parse.unquote(match.group(1)).replace(" ", "_")
                )
        player["image_source"] = player.get("image_source") or (
            "Wikimedia Commons" if player.get("image") else None
        )

    # "নাম (ক্রিকেটার), বাংলাদেশ" স্টাইলে থাকলে শুধু নামটা রাখি
    for player in players:
        bn = player.get("name_bn") or ""
        match = re.match(r"^(.+?)\s*\((?:মহিলা )?ক্রিকেটার\),\s*বাংলাদেশ$", bn)
        if match:
            player["name_bn"] = match.group(1).strip()
        player.pop("_qid", None)

    players.sort(key=lambda p: (0 if p["gender"] == "men" else 1, p["name"].lower()))

    men = sum(1 for p in players if p["gender"] == "men")
    women = len(players) - men
    with_image = sum(1 for p in players if p["image"])
    with_cricinfo = sum(1 for p in players if p.get("cricinfo"))

    return {
        "meta": {
            "title": "Bangladesh National Cricket Team Players",
            "title_bn": "বাংলাদেশ জাতীয় ক্রিকেট দলের খেলোয়াড় তালিকা",
            "description": (
                "All cricketers who have represented Bangladesh in men's Test / ODI / T20I "
                "and women's ODI / T20I matches, with names, photos and profile links."
            ),
            "description_bn": (
                "পুরুষদের টেস্ট, ওয়ানডে ও টি-টোয়েন্টি এবং নারীদের ওয়ানডে ও টি-টোয়েন্টি "
                "খেলা বাংলাদেশের সকল আন্তর্জাতিক ক্রিকেটারের নাম, ছবি ও প্রোফাইল লিংক।"
            ),
            "sources": [
                "https://en.wikipedia.org/wiki/Category:Bangladesh_Test_cricketers",
                "https://en.wikipedia.org/wiki/Category:Bangladesh_One_Day_International_cricketers",
                "https://en.wikipedia.org/wiki/Category:Bangladesh_Twenty20_International_cricketers",
                "https://en.wikipedia.org/wiki/Category:Bangladesh_women_One_Day_International_cricketers",
                "https://en.wikipedia.org/wiki/Category:Bangladesh_women_Twenty20_International_cricketers",
                "https://www.wikidata.org",
                "https://commons.wikimedia.org",
                "https://www.espncricinfo.com",
                "https://bn.wikipedia.org",
            ],
            "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "count": {
                "total": len(players),
                "men": men,
                "women": women,
                "with_image": with_image,
                "without_image": len(players) - with_image,
                "with_cricinfo": with_cricinfo,
            },
            "license_note": (
                "Player photos are hosted on Wikimedia Commons under their respective free "
                "licenses; attribution is available on each image_page."
            ),
            "generator": "https://github.com/mdmukul120/Mukul/blob/main/bangladesh_cricketers.py",
        },
        "players": players,
    }


# --------------------------------------------------------------------------- #
# 5. গ্যালারি HTML (প্রিভিউ)
# --------------------------------------------------------------------------- #
HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="bn">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>বাংলাদেশ ক্রিকেটার — নাম ও ছবি</title>
<style>
  :root {{ --bg:#0b1220; --card:#121c2e; --line:#22304a; --txt:#e8eef7; --muted:#8aa0bd; --accent:#84cc16; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:var(--bg); color:var(--txt); font-family:system-ui,"Noto Sans Bengali",Segoe UI,Roboto,sans-serif; }}
  header {{ padding:28px 20px 16px; text-align:center; border-bottom:1px solid var(--line);
            background:radial-gradient(900px 220px at 50% -40%, rgba(132,204,22,.22), transparent); }}
  h1 {{ margin:0 0 6px; font-size:clamp(20px,3vw,30px); }}
  h1 span {{ color:var(--accent); }}
  p.sub {{ margin:0; color:var(--muted); font-size:14px; }}
  .stats {{ margin-top:14px; display:flex; gap:10px; justify-content:center; flex-wrap:wrap; font-size:13px; }}
  .stat {{ background:var(--card); border:1px solid var(--line); border-radius:999px; padding:6px 14px; }}
  .stat b {{ color:var(--accent); }}
  .toolbar {{ display:flex; gap:10px; flex-wrap:wrap; justify-content:center; padding:16px 20px; position:sticky; top:0;
              background:rgba(11,18,32,.92); backdrop-filter:blur(6px); border-bottom:1px solid var(--line); z-index:5; }}
  input[type=search] {{ width:min(360px,90vw); padding:10px 14px; border-radius:10px; border:1px solid var(--line);
                        background:var(--card); color:var(--txt); outline:none; }}
  input[type=search]:focus {{ border-color:var(--accent); }}
  button {{ padding:9px 16px; border-radius:10px; border:1px solid var(--line); background:var(--card);
            color:var(--txt); cursor:pointer; font-size:13px; }}
  button.on {{ background:var(--accent); color:#0b1220; border-color:var(--accent); font-weight:700; }}
  main {{ padding:22px; max-width:1400px; margin:0 auto; }}
  .grid {{ display:grid; gap:16px; grid-template-columns:repeat(auto-fill,minmax(180px,1fr)); }}
  .card {{ background:var(--card); border:1px solid var(--line); border-radius:14px; overflow:hidden;
           transition:transform .15s, border-color .15s; }}
  .card:hover {{ transform:translateY(-3px); border-color:var(--accent); }}
  .ph {{ aspect-ratio:1/1; background:linear-gradient(160deg,#1a2740,#0f1828); display:flex;
         align-items:center; justify-content:center; overflow:hidden; }}
  .ph img {{ width:100%; height:100%; object-fit:cover; display:block; }}
  .ph .initials {{ font-size:42px; font-weight:800; color:#2c3f5e; }}
  .body {{ padding:10px 12px 13px; }}
  .nm {{ font-weight:700; font-size:14px; line-height:1.25; }}
  .bn {{ color:var(--muted); font-size:12px; margin-top:3px; min-height:16px; }}
  .tags {{ margin-top:8px; display:flex; gap:5px; flex-wrap:wrap; }}
  .tag {{ font-size:10px; padding:2px 7px; border-radius:999px; border:1px solid var(--line); color:var(--muted); }}
  .tag.w {{ border-color:#7c3aed55; color:#c4b5fd; }}
  .tag.m {{ border-color:#84cc1655; color:#bef264; }}
  .links {{ margin-top:9px; display:flex; gap:10px; font-size:11px; }}
  .links a {{ color:var(--accent); text-decoration:none; }}
  .links a:hover {{ text-decoration:underline; }}
  footer {{ text-align:center; color:var(--muted); font-size:12px; padding:26px 16px 40px; }}
  .empty {{ text-align:center; color:var(--muted); padding:40px; }}
</style>
</head>
<body>
<header>
  <h1>বাংলাদেশ <span>ক্রিকেটার</span> — নাম, ছবি ও তথ্য</h1>
  <p class="sub">পুরুষ (টেস্ট / ওয়ানডে / টি-টোয়েন্টি) ও নারী (ওয়ানডে / টি-টোয়েন্টি) দলের সকল আন্তর্জাতিক ক্রিকেটার</p>
  <div class="stats">
    <div class="stat">মোট <b>{total}</b> জন</div>
    <div class="stat">পুরুষ <b>{men}</b></div>
    <div class="stat">নারী <b>{women}</b></div>
    <div class="stat">ছবি আছে <b>{with_image}</b> / {total}</div>
  </div>
</header>
<div class="toolbar">
  <input id="q" type="search" placeholder="নাম দিয়ে খুঁজুন... (যেমন: Shakib / সাকিব)">
  <button class="on" data-f="all">সবাই</button>
  <button data-f="men">পুরুষ</button>
  <button data-f="women">নারী</button>
</div>
<main><div class="grid" id="grid"></div><div class="empty" id="empty" hidden>কোনো খেলোয়াড় পাওয়া যায়নি।</div></main>
<footer>ডেটা: Wikipedia ও Wikimedia Commons · শেষ আপডেট: {generated_at} · <a href="bangladesh_cricketers.json" style="color:var(--accent)">JSON ডেটাসেট</a></footer>
<script>
const PLAYERS = {players_json};
const grid = document.getElementById('grid');
const empty = document.getElementById('empty');
const q = document.getElementById('q');
let filter = 'all';

function initials(name) {{
  return name.split(/\\s+/).slice(0, 2).map(w => w[0] || '').join('').toUpperCase();
}}
function esc(s) {{
  return String(s == null ? '' : s).replace(/[&<>"']/g, c => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[c]));
}}
function render() {{
  const term = q.value.trim().toLowerCase();
  const list = PLAYERS.filter(p => {{
    if (filter !== 'all' && p.gender !== filter) return false;
    if (!term) return true;
    return (p.name + ' ' + (p.name_bn || '') + ' ' + p.page_title).toLowerCase().includes(term);
  }});
  grid.innerHTML = list.map(p => `
    <article class="card">
      <div class="ph">${{p.image
        ? `<img loading="lazy" src="${{esc(p.image)}}" alt="${{esc(p.name)}}" onerror="this.replaceWith(Object.assign(document.createElement('div'),{{className:'initials',textContent:'${{esc(initials(p.name))}}'}}))">`
        : `<div class="initials">${{esc(initials(p.name))}}</div>`}}</div>
      <div class="body">
        <div class="nm">${{esc(p.name)}}</div>
        <div class="bn">${{esc(p.name_bn || '')}}</div>
        <div class="tags">
          ${{p.formats.map(f => `<span class="tag">${{esc(f)}}</span>`).join('')}}
          <span class="tag ${{p.gender === 'women' ? 'w' : 'm'}}">${{p.gender === 'women' ? 'নারী' : 'পুরুষ'}}</span>
        </div>
        <div class="links">
          <a href="${{esc(p.wikipedia)}}" target="_blank" rel="noopener">Wikipedia</a>
          ${{p.cricinfo ? `<a href="${{esc(p.cricinfo)}}" target="_blank" rel="noopener">Cricinfo</a>` : ''}}
          ${{p.wikidata ? `<a href="${{esc(p.wikidata)}}" target="_blank" rel="noopener">Wikidata</a>` : ''}}
        </div>
      </div>
    </article>`).join('');
  empty.hidden = list.length !== 0;
}}
document.querySelectorAll('button[data-f]').forEach(btn => {{
  btn.addEventListener('click', () => {{
    filter = btn.dataset.f;
    document.querySelectorAll('button[data-f]').forEach(b => b.classList.toggle('on', b === btn));
    render();
  }});
}});
q.addEventListener('input', render);
render();
</script>
</body>
</html>
"""


def build_html(dataset):
    meta = dataset["meta"]
    players_json = json.dumps(dataset["players"], ensure_ascii=False, separators=(",", ":"))

    html = HTML_TEMPLATE.format(
        total=meta["count"]["total"],
        men=meta["count"]["men"],
        women=meta["count"]["women"],
        with_image=meta["count"]["with_image"],
        generated_at=meta["generated_at"],
        players_json=players_json,
    )
    return html


# --------------------------------------------------------------------------- #
def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    dataset = build_dataset()

    # নিরাপত্তা যাচাই: হঠাৎ ডেটা কমে গেলে পুরোনো ভ্যালিড ফাইল অক্ষত রাখা হয়
    total = dataset["meta"]["count"]["total"]
    if total < 100:
        raise SystemExit(
            "❌ মাত্র {} জন খেলোয়াড় পাওয়া গেছে (প্রত্যাশিত ১০০+)। "
            "সম্ভবত উইকি API সাময়িকভাবে ব্যর্থ হয়েছে — পুরোনো JSON অপরিবর্তিত রাখা হলো।".format(total)
        )

    with open(JSON_PATH, "w", encoding="utf-8") as fh:
        json.dump(dataset, fh, ensure_ascii=False, indent=2)
        fh.write("\n")

    with open(HTML_PATH, "w", encoding="utf-8") as fh:
        fh.write(build_html(dataset))

    count = dataset["meta"]["count"]
    print("\n✅ সম্পন্ন!")
    print("   মোট খেলোয়াড় : {}".format(count["total"]))
    print("   পুরুষ        : {}".format(count["men"]))
    print("   নারী         : {}".format(count["women"]))
    print("   ছবি সহ       : {}".format(count["with_image"]))
    print("   JSON         : {}".format(JSON_PATH))
    print("   HTML গ্যালারি: {}".format(HTML_PATH))


if __name__ == "__main__":
    main()
