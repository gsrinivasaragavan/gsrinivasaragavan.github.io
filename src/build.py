#!/usr/bin/env python3
"""Builds the site pages (one folder up) from the text below and src/citations.bib.
Edit text here or the .bib, then run:  python3 src/build.py"""
import re, html, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
BIB = pathlib.Path(__file__).resolve().parent / "citations.bib"

EMAIL = "gokul.srinivasaragavanq@northwestern.edu"
ADS_LIB = "https://ui.adsabs.harvard.edu/public-libraries/ttsHfc6HT0mcB1DNo7kvWg"
ORCID = "https://orcid.org/0000-0002-6428-2700"
THESIS = "https://www.astro.umd.edu/sites/default/files/theses/people/2026_srinivasaragavan.pdf"

NAV = [("index.html", "About"), ("research.html", "Research"), ("publications.html", "Publications"),
       ("teaching.html", "Teaching &amp; Outreach"), ("files/Srinivasaragavan_CV.pdf", "CV")]


def page(fname, title, body, desc):
    act = ' class="active"'
    nav = "".join(
        f'<li><a href="{h}"{act if h == fname else ""}>{t}</a></li>' for h, t in NAV)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta name="author" content="Gokul P. Srinivasaragavan">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:image" content="images/profile.jpg">
<link rel="stylesheet" href="assets/css/fontawesome-all.min.css">
<link rel="stylesheet" href="assets/css/style.css">
</head>
<body>
<nav class="nav"><div class="inner">
<a class="brand" href="index.html">Gokul P. <b>Srinivasaragavan</b></a>
<ul>{nav}</ul>
</div></nav>
<main>
{body}
</main>
<footer><div class="inner">
<span>&copy; 2026 Gokul P. Srinivasaragavan</span>
<span><a href="mailto:{EMAIL}">{EMAIL}</a></span>
</div></footer>
</body>
</html>
"""

# ------------------------------------------------------------------ bib parsing
ACC = {r"\'a": "á", r"\'e": "é", r"\'i": "í", r"\'\i": "í", r"\'o": "ó", r"\'u": "ú", r"\'c": "ć",
       r'\"a': "ä", r'\"e': "ë", r'\"o': "ö", r'\"u': "ü", r"\v{s}": "š", r"\v{z}": "ž", r"\v{c}": "č",
       r"\L": "Ł", r"\o": "ø", r"\'E": "É"}


def detex(s):
    s = s.replace("\\textbf", "")
    for k, v in sorted(ACC.items(), key=lambda kv: -len(kv[0])):
        s = s.replace("{" + k + "}", v).replace(k, v)
    s = s.replace("~", " ").replace("\\&", "&").replace("--", "–")
    s = re.sub(r"[{}]", "", s)
    return re.sub(r"\s+", " ", s).strip()


def field(entry, name):
    m = re.search(r"\b" + name + r"\s*=\s*", entry)
    if not m:
        return None
    i = m.end()
    if entry[i] == "{":
        depth, j = 0, i
        while True:
            if entry[j] == "{":
                depth += 1
            elif entry[j] == "}":
                depth -= 1
                if depth == 0:
                    return entry[i + 1:j]
            j += 1
    if entry[i] == '"':
        j = entry.index('"', i + 1)
        return entry[i + 1:j]
    return re.match(r"[^,\n]+", entry[i:]).group(0).strip()


JOURNAL = {r"\apj": "ApJ", r"\apjl": "ApJL", r"\apjs": "ApJS", r"\mnras": "MNRAS", r"\aap": "A&A",
           r"\pasp": "PASP", r"\pasj": "PASJ", r"\nat": "Nature"}
BADGE = {"Science Advances": "Sci. Adv.", "Frontiers in Astronomy and Space Sciences": "Front. A&SS",
         "Research Notes of the American Astronomical Society": "RNAAS"}
MON = {m: i for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}


def name_fmt(a):
    a = detex(a)
    if "," in a:
        last, first = [x.strip() for x in a.split(",", 1)]
        inits = " ".join(p[0] + "." for p in re.split(r"[\s.]+", first) if p and p[0].isalpha())
        return f"{inits} {last}".strip(), last
    return a, a.split()[-1]


def parse_bib():
    txt = BIB.read_text()
    out = []
    for e in re.split(r"\n@", "\n" + txt)[1:]:
        kw = (field(e, "keywords") or "").strip()
        if kw not in ("firstauthor", "significant", "additional"):
            continue
        raw = field(e, "author")
        authors = [x.strip() for x in re.split(r"\s+and\s+", raw.replace("\n", " "))]
        others = authors[-1].strip() == "others"
        authors = [a for a in authors if a.strip() != "others"]
        names = [name_fmt(a) for a in authors]
        me = next((i for i, (_, l) in enumerate(names) if "Srinivasaragavan" in l), None)
        j = detex(field(e, "journal") or "")
        jr = field(e, "journal") or ""
        jname = JOURNAL.get(jr.strip(), j)
        out.append(dict(
            kw=kw, title=detex(field(e, "title")), names=names, me=me, others=others, n=len(names),
            journal=jname, badge=BADGE.get(jname, jname), year=int(field(e, "year")),
            month=MON.get((field(e, "month") or "jan")[:3].lower(), 1), volume=field(e, "volume"),
            pages=field(e, "pages"), doi=field(e, "doi"), eprint=field(e, "eprint"), ads=field(e, "adsurl")))
    out.sort(key=lambda d: (d["year"], d["month"]), reverse=True)
    return out


def authors_html(p):
    names, me = p["names"], p["me"]
    fmt = lambda i: "<b>G. P. Srinivasaragavan</b>" if i == me else html.escape(names[i][0])
    if len(names) <= 6 and not p["others"]:
        return ", ".join(fmt(i) for i in range(len(names)))
    shown = list(range(min(3, len(names))))
    s = ", ".join(fmt(i) for i in shown)
    if me is not None and me not in shown:
        s += f", …, {fmt(me)}"
    return s + ", et al."


NOTES = {  # one-line context under selected papers
    "EP250827b": "Evidence for a magnetar central engine powering sub-relativistic winds and disk outflows, interacting with extended circumstellar material.",
    "EP250108a": "Evidence for a black hole launching relativistic jets in an Einstein Probe X-ray flash, interacting with extended circumstellar material.",
    "AT 2023sva": "A luminous orphan afterglow whose missing gamma-rays are explained by a structured jet viewed slightly off-axis.",
    "Optical and Radio Analysis": "The largest systematically classified sample of broad-lined Type Ic supernovae to date.",
    "SN 2023pel": "An ordinary supernova from one of the most energetic gamma-ray bursts.",
    "GRB 221009A": "A sensitive search for the supernova from the brightest gamma-ray burst ever detected.",
}


def pub_li(p, notes=True):
    venue = p["journal"]
    if p["volume"]:
        venue += f" {p['volume']}"
    if p["pages"]:
        venue += ", " + re.sub(r"(?<=\d)-+(?=\d)", "–", p['pages'])
    venue += f" ({p['year']})"
    links = []
    if p["eprint"]:
        links.append(f'<a href="https://arxiv.org/abs/{p["eprint"]}">arXiv</a>')
    if p["doi"]:
        links.append(f'<a href="https://doi.org/{p["doi"]}">DOI</a>')
    if p["ads"]:
        links.append(f'<a href="{p["ads"]}">ADS</a>')
    note = ""
    if notes:
        for k, v in NOTES.items():
            if k in p["title"]:
                note = f'<span class="note">{v}</span>'
                break
    hi = " hi" if p["journal"] in ("Nature", "Science Advances") else ""
    return (f'<li><span class="badge{hi}">{html.escape(p["badge"])}</span><div class="pub">'
            f'<span class="title">{html.escape(p["title"])}</span>'
            f'<span class="authors">{authors_html(p)}</span>'
            f'<span class="venue">{html.escape(venue)}</span>{note}'
            f'<span class="plinks">{"".join(links)}</span></div></li>')


pubs = parse_bib()
first = [p for p in pubs if p["kw"] == "firstauthor"]
sig = [p for p in pubs if p["kw"] == "significant"]
add = [p for p in pubs if p["kw"] == "additional"]
assert len(first) == 8 and len(pubs) == 29, (len(first), len(pubs))

# ------------------------------------------------------------------ pages
links_row = f"""<div class="links">
<a href="files/Srinivasaragavan_CV.pdf"><i class="fas fa-file-pdf"></i>CV</a>
<a href="mailto:{EMAIL}"><i class="fas fa-envelope"></i>Email</a>
<a href="{ADS_LIB}"><i class="fas fa-book"></i>NASA ADS</a>
<a href="{ORCID}"><i class="fab fa-orcid"></i>ORCID</a>
</div>"""

NEWS = [
    ("Oct 2026", "Started as a <b>CIERA Postdoctoral Fellow</b> at Northwestern University."),
    ("Oct 2026", "Served as a review panelist for NASA ROSES."),
    ("Aug 2026", 'Published <a href="https://arxiv.org/abs/2512.10239">EP250827b/SN 2025wkm</a> in ApJL: an X-ray flash supernova powered by a central engine and circumstellar interaction.'),
    ("Jul 2026", "Talk on X-ray flash supernovae at the <i>Extragalactic Transients Universe</i> conference in Marseille, France."),
    ("Apr 2026", f'Completed my Ph.D. at the University of Maryland: <a href="{THESIS}"><i>The Diversity of Massive Stellar Death and Relativistic Jets</i></a>.'),
    ("2026", "Awarded a <i>Swift</i> Cycle 22 Guest Investigator program ($40,000) and PI time on MMT and Gemini to follow up Einstein Probe X-ray flashes."),
    ("Aug 2025", 'Published <a href="https://arxiv.org/abs/2504.17516">EP250108a/SN 2025kg</a> in ApJL: a jet-driven stellar explosion interacting with circumstellar material.'),
    ("May 2025", "Received the <b>Price Prize</b> from Ohio State's Center for Cosmology and AstroParticle Physics."),
    ("Mar 2025", 'Published <a href="https://arxiv.org/abs/2501.03337">AT 2023sva</a>, a luminous orphan afterglow with a structured jet, in MNRAS.'),
]
news_html = "\n".join(f'<tr><td class="date">{d}</td><td>{t}</td></tr>' for d, t in NEWS)

index_body = f"""
<div class="profile">
<img src="images/profile.jpg" alt="Gokul Srinivasaragavan giving a talk">
<div class="meta">CIERA, Northwestern University<br>Evanston, IL</div>
</div>
<h1>Gokul P. <b>Srinivasaragavan</b></h1>
<p class="subtitle">CIERA Postdoctoral Fellow &middot; Northwestern University</p>
{links_row}
<p class="lead">I study <b>engine-driven stellar explosions</b>: the rare deaths of massive stars in which the collapsing core forms a black hole or neutron star "central engine" that launches outflows ranging from sub-relativistic speeds to nearly the speed of light. These events include long gamma-ray bursts and their supernovae, X-ray flashes, broad-lined Type Ic supernovae, orphan afterglows, and luminous fast blue optical transients.</p>
<p>As a CIERA Fellow, I am building the first flux-limited sample of X-ray flash supernovae from the Einstein Probe and SVOM, developing LS4&ndash;LSST pipelines to find orphan afterglows and luminous fast blue optical transients, and adding engine-driven physics to the <code>Redback</code> light-curve modeling code. During my Ph.D., I showed that the most energetic gamma-ray bursts do not produce the most energetic supernovae, that optical data alone cannot reveal a hidden jet, that an orphan afterglow came from a structured jet seen slightly off-axis, and that X-ray flash supernovae arise from distinct central engines. <a href="research.html">More about my research &rarr;</a></p>
<p>I received my Ph.D. in Astronomy from the University of Maryland in 2026, advised by <a href="https://asd.gsfc.nasa.gov/Brad.Cenko/Brad_Cenkos_NASA_HomePage/Home.html">Dr. Brad Cenko</a> at NASA Goddard, and my B.S. in Astrophysics from Caltech in 2021, where I worked with <a href="https://sites.astro.caltech.edu/~mansi/">Prof. Mansi Kasliwal</a> (<a href="files/Senior_Thesis.pdf">senior thesis</a>). In 2025 I received the Price Prize from Ohio State's Center for Cosmology and AstroParticle Physics.</p>
<p>Away from research, you will probably find me on a basketball court. I <a href="https://gocaltech.com/news/2020/11/17/11_17_2020_717.aspx">played at Caltech</a> and returned as an assistant coach for the men's team during the 2025&ndash;26 season.</p>
<div class="clear"></div>

<div class="stats">
<div class="stat"><span class="n">29</span><span class="l">publications</span></div>
<div class="stat"><span class="n">8</span><span class="l">first-author papers</span></div>
<div class="stat"><span class="n">800+</span><span class="l">citations</span></div>
<div class="stat"><span class="n">12</span><span class="l">PI observing programs</span></div>
</div>

<h2>News</h2>
<table class="news">
{news_html}
</table>

<h2>Selected publications</h2>
<ol class="pubs">
{"".join(pub_li(p) for p in first[:4])}
</ol>
<p class="small"><a href="publications.html">All publications &rarr;</a></p>

<h2>Contact</h2>
<p>I am happy to hear from you about talks, collaborations, or student projects. Email me at <a href="mailto:{EMAIL}">{EMAIL}</a>.</p>
"""

research_body = f"""
<h1>Research</h1>
<p class="subtitle">Unveiling the hidden engines of massive stellar explosions</p>
<p class="lead">Massive stars die in many ways, but only a small fraction form a compact object that launches relativistic outflows alongside the supernova. These rare, engine-driven explosions come from extremely stripped, rapidly rotating stars and let us study compact objects, relativistic jets, and stellar death in the most extreme environments in the Universe.</p>
<p>Gamma-ray satellites such as <i>Fermi</i> and <i>Swift</i> have mostly found the brightest of these events, long gamma-ray bursts (LGRBs). That leaves open questions: <i>What decides whether a collapsing star launches a successful jet or a weak or choked outflow? How does circumstellar material shape the emission? Are the engines black holes, neutron stars, or both?</i> Answering them means finding the hidden population that gamma-ray surveys miss, which is now possible with the Einstein Probe, SVOM, ZTF, LS4, and Rubin's LSST.</p>
<figure><img class="figure" src="images/research/schematic.png" alt="Schematic of successful and unsuccessful long gamma-ray bursts">
<figcaption><b>Left:</b> In a successful LGRB, a relativistic jet escapes the star, producing gamma-rays and a broadband afterglow. On-axis observers see an LGRB, while off-axis observers may see an orphan afterglow. <b>Right:</b> If the jet is choked, interacts with dense circumstellar material, or is baryon-loaded and only mildly relativistic, the gamma-rays are suppressed or shifted to softer X-rays, and the explosion may appear as an X-ray flash or an orphan afterglow. In most cases, both pathways are accompanied by a broad-lined Type Ic supernova.</figcaption></figure>

<h2>Current research at CIERA</h2>
<p>At Northwestern, my research connects the properties of central engines and their outflows to the accompanying supernovae and circumstellar environments, focusing on explosions whose outflows are weak or missed by gamma-ray surveys.</p>

<h3>The first flux-limited sample of X-ray flash supernovae</h3>
<p>X-ray flashes (XRFs) are explosions whose prompt emission peaks at soft X-ray energies, and the Einstein Probe and SVOM are finding them in unprecedented numbers. I am leading a multi-wavelength campaign to build the first flux-limited sample of XRF supernovae. With the <i>Fermi</i>-GBM team, I am searching for faint gamma-ray emission from Einstein Probe transients using a soft spectral template designed to identify XRFs. Through the coordinated Einstein Probe&ndash;ZTF search, I look for optical counterparts to X-ray transients below the public alert threshold. This search has already found EP250827b/SN 2025wkm. I follow up new events with ZTF and LS4, Keck, Magellan, MMT, Palomar, Gemini, and the VLA, with <i>JWST</i>, <i>HST</i>, and <i>Chandra</i> for the most promising ones. The sample will test whether the decoupling between jets and supernovae that I found in LGRBs extends to softer, weaker explosions.</p>

<h3>Orphan afterglows and LFBOTs with LS4 and LSST</h3>
<p>I am developing public pipelines that combine the depth of LSST with LS4's high cadence to find orphan afterglows and luminous fast blue optical transients (LFBOTs) in the combined data stream, and to build the first magnitude-limited samples of both. Each new orphan afterglow is a chance to connect a relativistic jet to its supernova without a gamma-ray trigger. To date, AT 2023lcr is the only orphan afterglow with a spectroscopically confirmed supernova.</p>
<figure><img class="figure" src="images/research/fig4.png" alt="Simulated off-axis afterglow light curve with ZTF and LSST">
<figcaption>Simulated optical light curve of an orphan afterglow viewed off-axis (about 13&deg;) and its supernova at z = 0.34. Combining a high-cadence survey with LSST's depth enables discoveries that either survey alone could miss.</figcaption></figure>

<h3>New physics in light-curve modeling</h3>
<p>Existing models describe GRBs and supernovae, but they do not fully capture explosions with weak or undetected gamma-rays. With Nikhil Sarin (Cambridge), I am building a public engine-driven transient module for the <code>Redback</code> modeling code. It combines radioactive supernova emission, supernova&ndash;circumstellar interaction, and structured-jet afterglows to predict optical, radio, and X-ray emission, so that XRFs, orphan afterglows, and LFBOTs can be compared within one framework.</p>

<h3>Preparing for ULTRASAT</h3>
<p>Ultraviolet surveys can catch the fastest-evolving emission that optical surveys miss. I am simulating how off-axis afterglows and dirty fireballs will appear in ULTRASAT's five-minute-cadence survey. I am also building filters to separate them from contaminants such as stellar flares, and the same methods can be adapted for NASA's UVEX.</p>
<figure class="fig-narrow"><img class="figure" src="images/research/ultrasat.png" alt="Simulated ultraviolet afterglow light curves for different jet structures">
<figcaption>Simulated UV afterglows for top-hat, power-law, and cocoon jet structures viewed slightly off-axis. Their distinct rises, peaks, and decays are distinguishable at ULTRASAT's median depth.</figcaption></figure>

<h2>Graduate research highlights</h2>
<p class="muted small">University of Maryland and NASA Goddard Space Flight Center, 2021&ndash;2026, with Brad Cenko</p>

<div class="theme">
<h3>Do the most energetic jets make the most energetic supernovae?</h3>
<p>I coordinated optical observations of two extremely energetic LGRB supernovae. GRB 221009A, the brightest gamma-ray burst ever detected, had a surprisingly faint supernova, and GRB 230812B's supernova was entirely ordinary. A statistical analysis of the LGRB-supernova population found no correlation between the energy of the burst and the brightness of its supernova. This suggests that <b>the mechanisms powering the relativistic jet and the bulk of the stellar explosion are at least partly decoupled.</b></p>
<figure class="fig-narrow"><img class="figure" src="images/research/lgrb_nickel.png" alt="Nickel mass of GRB supernovae versus gamma-ray energy">
<figcaption>Nickel mass, which powers supernova luminosity, versus the gamma-ray energy of the associated LGRB. The most energetic bursts do not have the most luminous supernovae. My events are shown in maroon.</figcaption></figure>
<p class="keypapers">Papers: <a href="https://arxiv.org/abs/2303.12849">GRB 221009A</a> &middot; <a href="https://arxiv.org/abs/2310.14397">GRB 230812B/SN 2023pel</a></p>
</div>

<div class="theme">
<h3>Why do only some supernovae launch jets?</h3>
<p>Every LGRB supernova is a broad-lined Type Ic supernova (SN Ic-BL), yet SNe Ic-BL are 3 to 6 orders of magnitude more common than LGRBs. I led the largest systematic optical study of SNe Ic-BL to date: 36 events from ZTF, including a subset with radio observations. Events with and without radio emission were indistinguishable in their optical properties, showing that <b>optical observations of the ejecta alone cannot reveal whether a relativistic outflow is present.</b></p>
<p class="keypapers">Papers: <a href="https://arxiv.org/abs/2408.14586">Srinivasaragavan et al. 2024</a> &middot; <a href="https://arxiv.org/abs/2210.09536">Corsi et al. 2023</a></p>
</div>

<div class="theme">
<h3>Finding jets without gamma-rays</h3>
<p>Wide-field optical surveys can find relativistic jets through their afterglows even without a gamma-ray trigger. I led the multi-wavelength study of AT 2023sva, one of the few orphan afterglows with a measured redshift. Light-curve modeling showed that its missing gamma-rays are best explained by a structured jet viewed slightly off-axis, demonstrating that <b>viewing angle and jet structure shape what we detect, and that optical surveys can uncover jets that gamma-ray observations miss.</b></p>
<p class="keypapers">Paper: <a href="https://arxiv.org/abs/2501.03337">AT 2023sva</a></p>
</div>

<div class="theme">
<h3>The diverse origins of X-ray flash supernovae</h3>
<p>Before the Einstein Probe and SVOM, only five XRF supernovae were known. I led multi-wavelength studies of two new ones and found evidence for distinct central engines: a black hole launching relativistic jets (EP250108a/SN 2025kg) and a magnetar powering winds and disk outflows (EP250827b/SN 2025wkm), both interacting with extended circumstellar material. I also contributed to the discovery of an XRF supernova powered by shock breakout. Together, these results suggest that <b>the diversity of XRF supernovae reflects both the explosion mechanism and the surrounding environment.</b></p>
<figure><img class="figure" src="images/research/xrf_sne.png" alt="Spectra and light curves of X-ray flash supernovae">
<figcaption>Spectroscopic and photometric diversity of XRF supernovae. <b>Left:</b> Spectra near maximum light. XRF080109/SN 2008D shows strong helium lines (a Type Ib supernova), while the others show the broad Fe II and Si II features of SNe Ic-BL. <b>Right:</b> Light curves of Einstein Probe XRF supernovae compared with GRB supernovae, optically discovered SNe Ic-BL, and SNe Ib/c. Unlike the relatively uniform GRB supernovae, XRF supernovae are diverse in both spectra and light curves.</figcaption></figure>
<p class="keypapers">Papers: <a href="https://arxiv.org/abs/2504.17516">EP250108a/SN 2025kg</a> &middot; <a href="https://arxiv.org/abs/2512.10239">EP250827b/SN 2025wkm</a> &middot; <a href="https://doi.org/10.3847/2041-8213/ae8a4b">Rastinejad et al. 2026</a></p>
</div>

<h2>Observing programs</h2>
<p>I have led 12 competitive programs as PI (more than 115 hours) on Gemini, MMT, the VLA, <i>Swift</i>, and the Lowell Discovery Telescope, plus more than 20 accepted <i>Swift</i> target-of-opportunity requests. I am also a co-investigator on programs with <i>HST</i>, <i>Chandra</i>, <i>XMM-Newton</i>, Keck, the VLA, and uGMRT. Full details are in my <a href="files/Srinivasaragavan_CV.pdf">CV</a>.</p>
"""

TALKS = [
    ("Oct 2025", "Stanford KIPAC Seminar, Stanford University"),
    ("Oct 2025", "Price Prize Seminar, The Ohio State University"),
    ("Apr 2025", "Carnegie Lunch Seminar, Carnegie Observatories"),
    ("Mar 2025", "THEA Seminar, Columbia University"),
    ("Feb 2025", "Time-Domain Astronomy Meeting and ITC Luncheon, Harvard University"),
    ("Nov 2024", "IPAC Seminar, Caltech"),
    ("Oct 2024", "CGCA Seminar, University of Wisconsin–Milwaukee"),
    ("Oct 2024", "Time-Domain Astronomy Meeting, University of Virginia"),
    ("Nov 2023", "Monday Afternoon Talk, MIT"),
]
CONTRIB = [
    ("Jul 2026", "Extragalactic Transients Universe Conference, Marseille, France"),
    ("Mar 2025", "Celebrating 20 Years of <i>Swift</i> Discoveries, Florence, Italy"),
    ("Aug 2024", "Rise Time Conference, Purdue University"),
    ("Aug 2023", "GRB 50 Conference, Warrenton, VA"),
]

pubs_body = f"""
<h1>Publications</h1>
<p class="subtitle">29 refereed papers, 8 as first author &middot; more than 800 citations &middot; <a href="{ADS_LIB}">full list on NASA ADS</a></p>

<h2>First author</h2>
<ol class="pubs">{"".join(pub_li(p) for p in first)}</ol>

<h2>Significant contribution</h2>
<ol class="pubs">{"".join(pub_li(p, notes=False) for p in sig)}</ol>

<h2>Co-author</h2>
<ol class="pubs">{"".join(pub_li(p, notes=False) for p in add)}</ol>

<h2>Selected talks</h2>
<h3>Invited seminars</h3>
<table class="news">{"".join(f'<tr><td class="date">{d}</td><td>{t}</td></tr>' for d, t in TALKS)}</table>
<h3>Conference talks</h3>
<table class="news">{"".join(f'<tr><td class="date">{d}</td><td>{t}</td></tr>' for d, t in CONTRIB)}</table>
"""

teach_body = """
<h1>Teaching, Mentoring &amp; Outreach</h1>
<p class="subtitle">Students thrive when they feel valued, supported, and comfortable asking questions and making mistakes.</p>

<h2>Teaching</h2>
<p>As a teaching assistant for Introduction to Astronomy at the University of Maryland, I led weekly discussion sections for non-majors. I collected anonymous weekly feedback on which topics students found hardest, reviewed those topics before collaborative problem sets, and wrote extra practice exams when students asked for them. All 15 respondents in end-of-semester evaluations agreed or strongly agreed that I was an effective teacher. One wrote:</p>
<blockquote>&ldquo;&hellip;asked for things we were struggling with and went over those topics specifically in discussion really helped clarify my knowledge.&rdquo;</blockquote>
<p>In my courses, I focus on physical intuition that students carry into later courses and careers. I post detailed notes before lectures so students can focus on understanding rather than transcribing, use think-pair-share and in-class polling, and replace "Are there any questions?" with "Was my explanation of this concept clear?" so that confusion becomes a normal part of learning. I have also designed and taught a ten-lecture course on supernova physics for a research student and a six-week astronomy and Python course for a high school student.</p>

<h2>Research mentoring</h2>
<ul class="clean">
<li><span class="date-r">2026&ndash;present</span><b>Maia Williams</b> and <b>Piramon Kumnurdmanee</b>, Ph.D. students at Northwestern. I co-mentor their research alongside their faculty advisors.</li>
<li><span class="date-r">2024&ndash;present</span><b>Muhammad Mousa</b>, now an M.S. student at Cal State LA. I was his primary research mentor through the NASA Goddard CRESST summer internship and co-advised his UVA senior thesis on a broad-lined Type Ic supernova with Prof. Maryam Modjaz. The project is now being prepared for first-author publication.</li>
<li><span class="date-r">2020&ndash;2023</span><b>Rodney Speights</b>, now an M.S. student at San Diego State. I mentored him from high school through college admissions and REU applications, and taught him astronomy and Python.</li>
<li><span class="date-r">2026&ndash;present</span>Mentor in the <b>AMP-UP</b> program, which pairs prize postdoctoral fellows with Ph.D. students applying for postdocs.</li>
</ul>
<p>Time-domain astronomy spans observation, theory, data analysis, and machine learning, so it offers projects for every interest. Students heading to industry build transferable skills in machine learning, statistics, and data science, while those bound for graduate school lead analyses that can become first-author papers. <b>If you are a student interested in working with me, please get in touch.</b></p>

<h2>Programs and outreach</h2>
<div class="card"><img src="images/UMDAstr.png" alt="UMD Astronomy logo"><div>
<h3>UMD Astronomy Undergraduate Mentoring Program</h3>
<p>I created the University of Maryland Astronomy Department's first mentoring program pairing senior undergraduates with graduate student mentors, and led it from 2022 to 2025. It has served dozens of students and is now a permanent part of the department. I also served on the department's EDI committee.</p></div></div>
<div class="card"><img src="images/cosmic-pathfinders-sm.png" alt="NASA Cosmic Pathfinders logo"><div>
<h3>NASA Cosmic Pathfinders</h3>
<p>As one of the program's first four student leaders (2023&ndash;2025), I launched an early-career speaker series in which students present their research to NASA scientists. The program connects undergraduate and graduate students with NASA Astrophysics and its Cosmic Origins and Physics of the Cosmos program offices.</p></div></div>
<div class="card"><img src="images/CosmosCrusaders.jpeg" alt="Cosmos Crusaders podcast logo"><div>
<h3>Cosmos Crusaders podcast</h3>
<p>I created and hosted a podcast featuring interviews with ten scientists from varied backgrounds and career stages, from graduate students to tenured faculty. It has reached thousands of listeners. <a href="https://www.youtube.com/@cosmoscrusaders6230/featured"><i class="fab fa-youtube"></i> Watch on YouTube</a></p></div></div>
<p>I have also been an invited panelist at SACNAS and represented NASA Astrophysics at NSBP.</p>

<h2>Service</h2>
<ul class="clean">
<li>Review panelist, NASA ROSES (2026)</li>
<li>Referee for <i>The Astrophysical Journal</i>, <i>Astronomy &amp; Astrophysics</i>, and <i>Nature Astronomy</i></li>
<li>Founder and chair, High Energy and Transients (HEAT) meeting, UMD Astronomy and Physics (2025)</li>
</ul>
"""

DESC = "Gokul P. Srinivasaragavan, CIERA Postdoctoral Fellow at Northwestern University, studies engine-driven stellar explosions: gamma-ray bursts, X-ray flashes, and relativistic supernovae."
pages = {
    "index.html": ("Gokul P. Srinivasaragavan", index_body),
    "research.html": ("Research | Gokul P. Srinivasaragavan", research_body),
    "publications.html": ("Publications | Gokul P. Srinivasaragavan", pubs_body),
    "teaching.html": ("Teaching, Mentoring & Outreach | Gokul P. Srinivasaragavan", teach_body),
}
for f, (t, b) in pages.items():
    (ROOT / f).write_text(page(f, html.escape(t), b, DESC))
print("built", list(pages), "pubs:", len(first), len(sig), len(add))
