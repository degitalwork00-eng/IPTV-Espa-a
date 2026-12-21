#!/usr/bin/env python3
"""IPTV España — static site generator.

Reads site-config.json + content/pages/*.html and writes the public site
(HTML folders, 404.html, sitemap.xml, robots.txt) at the repo root.
Never edit generated HTML by hand: change config/content and rebuild.
"""
import html
import json
import os
import re
import shutil
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / "site-config.json").read_text(encoding="utf-8"))
BASE = CFG["base_url"].rstrip("/")
CSS = (ROOT / "assets" / "site.css").read_text(encoding="utf-8")
JS = (ROOT / "assets" / "site.js").read_text(encoding="utf-8")
WA = CFG["whatsapp"]["number"]
BRAND = CFG["brand"]
GENERATED_MARK = ".generated"


# ---------------------------------------------------------------- helpers
def esc(s):
    return html.escape(str(s), quote=True)


def euro(v):
    return f"{v:,.2f}".replace(",", " ").replace(".", ",") + " €"


def wa_url(msg):
    return f"https://wa.me/{WA}?text=" + urllib.parse.quote(msg)


MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]


def es_date(iso):
    y, m, d = (int(x) for x in iso.split("-"))
    return f"{d} de {MESES[m - 1]} de {y}"


def dur_txt(m):
    return "1 mes" if m == 1 else f"{m} meses"


def plan_msg(plan, months, price):
    return f"Hola, quiero contratar la suscripción {plan} de {dur_txt(months)} ({euro(price)}) en {BRAND}."


WA_GENERIC = {
    "info": "Hola, quiero información y la prueba gratis de 24h de IPTV España.",
    "order": "Hola, quiero contratar o renovar mi suscripción IPTV.",
    "help": "Hola, necesito ayuda para acceder a mi suscripción.",
    "bug": "Hola, quiero informar de un problema técnico.",
}


def fill(s):
    c = CFG["counts"]
    return s.replace("{channels}", c["channels"]).replace("{vod}", c["vod"]).replace("{uptime}", c["uptime"])


def url_abs(path):
    return BASE + path


# ---------------------------------------------------------------- icons
ICON_DIR = ROOT / "assets" / "icons"


def icon_path(name):
    svg = (ICON_DIR / f"{name}.svg").read_text(encoding="utf-8")
    return re.search(r'<path d="([^"]+)"', svg).group(1)


SPRITE = "".join(
    f'<symbol id="i-{n}" viewBox="0 0 24 24"><path d="{icon_path(n)}"/></symbol>'
    for n in ["visa", "mastercard", "stripe", "paypal", "wise", "whatsapp"]
)
UI_ICONS = {
    "check": '<path d="M5 12.5l4.2 4.2L19 7" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>',
    "shield": '<path d="M12 3l7 3v5.5c0 4.4-3 8.3-7 9.5-4-1.2-7-5.1-7-9.5V6z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/><path d="M8.8 12.2l2.2 2.2 4.4-4.6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>',
    "clock": '<circle cx="12" cy="12" r="8.5" fill="none" stroke="currentColor" stroke-width="2"/><path d="M12 7.5V12l3 2" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>',
    "refund": '<path d="M4 12a8 8 0 1 0 2.6-5.9" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/><path d="M4 4v4.5h4.5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/><path d="M12 8v8M9.8 10.2c0-1 1-1.6 2.2-1.6s2.2.6 2.2 1.6-1 1.4-2.2 1.8-2.2.8-2.2 1.8 1 1.6 2.2 1.6 2.2-.6 2.2-1.6" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/>',
    "tv": '<rect x="3" y="5" width="18" height="12" rx="2" fill="none" stroke="currentColor" stroke-width="2"/><path d="M8 20h8" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>',
    "phone": '<rect x="7" y="3" width="10" height="18" rx="2.2" fill="none" stroke="currentColor" stroke-width="2"/><path d="M11 18h2" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>',
    "box": '<rect x="3" y="9" width="18" height="8" rx="2" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="17" cy="13" r="1.2" fill="currentColor"/><path d="M8 9l-2-4M16 9l2-4" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>',
    "stick": '<rect x="9" y="2.5" width="6" height="14" rx="1.6" fill="none" stroke="currentColor" stroke-width="2"/><path d="M12 16.5v5" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>',
    "laptop": '<rect x="5" y="5" width="14" height="10" rx="1.6" fill="none" stroke="currentColor" stroke-width="2"/><path d="M3 19h18" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>',
    "arrow": '<path d="M5 12h13M13 6l6 6-6 6" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>',
    "menu": '<path d="M4 7h16M4 12h16M4 17h16" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/>',
    "close": '<path d="M6 6l12 12M18 6L6 18" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/>',
    "spark": '<path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z" fill="currentColor"/>',
    "film": '<rect x="3.5" y="4.5" width="17" height="15" rx="2" fill="none" stroke="currentColor" stroke-width="2"/><path d="M8 4.5v15M16 4.5v15M3.5 9.5H8M3.5 14.5H8M16 9.5h4.5M16 14.5h4.5" stroke="currentColor" stroke-width="1.6"/>',
    "ball": '<circle cx="12" cy="12" r="8.5" fill="none" stroke="currentColor" stroke-width="2"/><path d="M12 7.6l3.3 2.4-1.3 3.9H10L8.7 10z" fill="currentColor"/>',
    "grid": '<rect x="4" y="4" width="7" height="7" rx="1.5" fill="none" stroke="currentColor" stroke-width="2"/><rect x="13" y="4" width="7" height="7" rx="1.5" fill="none" stroke="currentColor" stroke-width="2"/><rect x="4" y="13" width="7" height="7" rx="1.5" fill="none" stroke="currentColor" stroke-width="2"/><rect x="13" y="13" width="7" height="7" rx="1.5" fill="none" stroke="currentColor" stroke-width="2"/>',
}


def ui(name, cls="ic"):
    return f'<svg class="{cls}" viewBox="0 0 24 24" aria-hidden="true">{UI_ICONS[name]}</svg>'


def brand_icon(name, cls="pi"):
    return f'<svg class="{cls}" viewBox="0 0 24 24" aria-hidden="true"><use href="#i-{name}"/></svg>'


def pay_icons(cls="pay"):
    out = []
    for p in CFG["payments"]:
        key = p.lower().replace(" ", "")
        if (ICON_DIR / f"{key}.svg").exists():
            out.append(f'<span class="pay-i" title="{esc(p)}">{brand_icon(key)}<span class="sr">{esc(p)}</span></span>')
        else:
            out.append(f'<span class="pay-t">{esc(p)}</span>')
    return f'<div class="{cls}" aria-label="Métodos de pago">{"".join(out)}</div>'


LOGO_SVG = (ROOT / "static" / "favicon.svg").read_text(encoding="utf-8")
LOGO_SVG = LOGO_SVG.replace('<svg xmlns="http://www.w3.org/2000/svg"', '<svg class="logo-mark" aria-hidden="true"').replace('id="g"', 'id="lg"').replace("url(#g)", "url(#lg)")


def logo_html():
    return (f'<a class="logo" href="/" aria-label="{esc(BRAND)} — inicio">{LOGO_SVG}'
            f'<span class="logo-txt">{esc(CFG["brand_short"])}<b>{esc(CFG["brand_accent"])}</b></span></a>')


# ---------------------------------------------------------------- images
def img(slot, cls="", eager=False, sizes="(max-width: 900px) 100vw, 50vw"):
    meta = CFG.get("images", {}).get(slot)
    if not meta:
        return ""
    src = meta["src"]
    if not (ROOT / src.lstrip("/")).exists():
        return ""
    srcset = ", ".join(f"{p} {w}w" for p, w in meta.get("srcset", []) if (ROOT / p.lstrip("/")).exists())
    attrs = [f'src="{src}"', f'alt="{esc(meta["alt"])}"', f'width="{meta["w"]}"', f'height="{meta["h"]}"']
    if srcset:
        attrs += [f'srcset="{srcset}"', f'sizes="{meta.get("sizes", sizes)}"']
    attrs += ['loading="eager" fetchpriority="high"' if eager else 'loading="lazy"', 'decoding="async"']
    tag = f'<img {" ".join(attrs)}>'
    mob = meta.get("mobile")
    if mob and (ROOT / mob["src"].lstrip("/")).exists():
        mset = mob.get("srcset") or f'{mob["src"]} {mob["w"]}w'
        tag = (f'<picture><source media="(max-width: 700px)" srcset="{mset}" sizes="100vw" width="{mob["w"]}" height="{mob["h"]}">{tag}</picture>')
    return f'<figure class="media {cls}">{tag}</figure>'


def has_img(slot):
    meta = CFG.get("images", {}).get(slot)
    return bool(meta) and (ROOT / meta["src"].lstrip("/")).exists()


# ---------------------------------------------------------------- pricing
def card(plan_key, i, offer):
    plan = CFG["plans"][plan_key]
    m, p = offer["months"], offer["price"]
    dur = dur_txt(m)
    per = euro(p / m)
    feats = "".join(
        f"<li>{ui('check')}<span>{esc(fill(f).replace('{quality}', plan['quality']))}</span></li>"
        for f in CFG["features"]
    )
    badge = f'<span class="badge">{ui("spark")}{esc(offer["badge"])}</span>' if offer.get("badge") else ""
    feat_cls = " featured" if offer.get("badge") else ""
    per_line = "" if m == 1 else f'<p class="pm">solo {per} / mes</p>'
    if m == 1:
        per_line = '<p class="pm">sin permanencia</p>'
    return f'''<article class="card{feat_cls}" data-i="{i}">
{badge}<header><h3>{esc(plan["name"])}</h3><p class="dur">{dur}</p></header>
<p class="price">{euro(p)}</p>{per_line}
<ul class="feats">{feats}</ul>
<a class="order" href="{esc(wa_url(plan_msg(plan["name"], m, p)))}" rel="noopener" target="_blank">Contratar {dur} {ui("arrow")}</a>
{pay_icons()}
</article>'''


def plan_group(plan_key, hidden=False, title=False):
    plan = CFG["plans"][plan_key]
    offers = plan["offers"]
    sel = next((i for i, o in enumerate(offers) if o.get("badge")), len(offers) - 1)
    pills = "".join(
        f'<button type="button" class="pill{" on" if i == sel else ""}" data-i="{i}" aria-pressed="{"true" if i == sel else "false"}">'
        f'<b>{dur_txt(o["months"])}</b><span>{euro(o["price"] / o["months"])}/mes</span></button>'
        for i, o in enumerate(offers)
    )
    cards = "".join(card(plan_key, i, o) for i, o in enumerate(offers))
    head = ""
    if title:
        head = f'<h3 class="plan-title">{esc(plan["name"])} <span>{esc(plan["quality"])}</span></h3>'
    idattr = f' id="{plan_key}"' if title else ""
    return f'''<div class="plan-group"{idattr} data-plan="{plan_key}" data-sel="{sel}"{' hidden' if hidden else ''}>{head}
<div class="pills" role="group" aria-label="Duración {esc(plan["name"])}">{pills}</div>
<div class="cards n{len(offers)}">{cards}</div></div>'''


def pay_line():
    return (f'<p class="pay-line">Pago: {", ".join(CFG["payments"])} · {esc(CFG["refund"]["short"])} · '
            f'<a href="/reembolso/">condiciones</a></p>')


def pricing_home():
    return f'''<div class="toggle" role="tablist" aria-label="Elegir el plan">
<button type="button" role="tab" class="t on" data-plan="premium" aria-selected="true">Premium <small>HD y Full HD</small></button>
<button type="button" role="tab" class="t" data-plan="diamond" aria-selected="false">Diamond <small>4K</small></button>
<span class="t-knob" aria-hidden="true"></span></div>
<div class="flip">{plan_group("premium")}{plan_group("diamond", hidden=True)}</div>
{pay_line()}
<p class="pricing-link"><a href="/precios/">Ver todos los precios en detalle {ui("arrow")}</a></p>'''


def pricing_full():
    return f'''<div class="full-tables">{plan_group("premium", title=True)}{plan_group("diamond", title=True)}</div>{pay_line()}'''


def best_price():
    lo = min(o["price"] / o["months"] for p in CFG["plans"].values() for o in p["offers"])
    return f'''<section class="best"><div class="wrap best-in">
<div><p class="eyebrow">Mejor precio</p><h2>Desde {euro(lo)} al mes</h2>
<p>Premium HD y Full HD o Diamond 4K, 1 pantalla, sin permanencia más allá del periodo elegido. Pruébalo 24h gratis y paga después con {", ".join(CFG["payments"][:-1])} o {CFG["payments"][-1]}.</p>
<ul class="guar"><li>{ui("clock")}Prueba gratis 24h</li><li>{ui("refund")}Reembolso total el primer mes</li><li>{ui("shield")}Soporte WhatsApp 24/7</li></ul></div>
<a class="btn btn-cta" href="/precios/">Ver precios {ui("arrow")}</a></div></section>'''


def trial_band():
    return f'''<section class="trial" id="prueba"><div class="wrap trial-in">
<div><h2>Pruébalo gratis durante 24 horas</h2><p>Escríbenos por WhatsApp, recibe tu acceso de prueba y mira la TV en tu Smart TV, tu decodificador o tu móvil antes de pagar.</p></div>
<a class="btn btn-wa js-wa" data-wa="info" href="{esc(wa_url(WA_GENERIC["info"]))}" rel="noopener" target="_blank">{brand_icon("whatsapp", "ic")} Pedir mi prueba 24h</a></div></section>'''


def reviews():
    items = []
    for r in CFG["reviews"][:3]:
        txt = "".join(f"<p>{esc(t)}</p>" for t in r["text"])
        items.append(f'<figure class="review"><blockquote>{txt}</blockquote><figcaption><span class="av" aria-hidden="true">{esc(r["name"][0])}</span><b>{esc(r["name"])}</b><span class="ver">{ui("shield")}Opinión de cliente verificada</span></figcaption></figure>')
    return f'<div class="reviews">{"".join(items)}</div>'


def faq_html(faq, h2="Preguntas frecuentes"):
    if not faq:
        return ""
    items = "".join(
        f'<details class="qa"><summary><h3>{esc(q)}</h3><span class="pm-i" aria-hidden="true"></span></summary><div class="ans">{a}</div></details>'
        for q, a in faq
    )
    return f'<section class="faq" id="faq"><div class="wrap narrow"><h2>{h2}</h2>{items}</div></section>'


def cards_list(kind):
    out = []
    for pg in sorted(PAGES, key=lambda p: p["meta"].get("order", 99)):
        m = pg["meta"]
        if m.get("type") != kind:
            continue
        pic = img(m.get("image", ""), "thumb", sizes="(max-width: 700px) 100vw, 33vw") or f'<div class="gph" aria-hidden="true">{ui("tv")}</div>'
        out.append(f'<a class="gcard" href="{m["url"]}">{pic}<div><p class="eyebrow">{esc(m.get("kicker", ""))}</p><h3>{esc(m["card_title"])}</h3><p>{esc(m["card_text"])}</p><span class="more">Leer {ui("arrow")}</span></div></a>')
    return f'<div class="gcards">{"".join(out)}</div>'


def guides_list():
    return cards_list("guide")


def blog_list():
    return cards_list("article")


# ---------------------------------------------------------------- shortcodes
def render_body(body, meta):
    def wa(m):
        key = m.group(1)
        return esc(wa_url(WA_GENERIC.get(key, key)))

    def im(m):
        parts = m.group(1).split("|")
        return img(parts[0], parts[1] if len(parts) > 1 else "", eager=(len(parts) > 2 and parts[2] == "eager"))

    rep = {
        "{{pricing_home}}": pricing_home,
        "{{pricing_full}}": pricing_full,
        "{{best_price}}": best_price,
        "{{trial_band}}": trial_band,
        "{{reviews}}": reviews,
        "{{guides_list}}": guides_list,
        "{{blog_list}}": blog_list,
        "{{pay_icons}}": pay_icons,
        "{{pay_line}}": pay_line,
        "{{faq}}": lambda: faq_html(meta.get("faq")),
        "{{tdt}}": lambda: '<ul class="chans" aria-label="Canales TDT de España">' + "".join(f"<li>{esc(c)}</li>" for c in CFG["tdt"]) + "</ul>",
    }
    for k, fn in rep.items():
        if k in body:
            body = body.replace(k, fn())
    def cards(m):
        urls = [u.strip() for u in m.group(1).split(",")]
        out = []
        for u in urls:
            pg = next(p for p in PAGES if p["meta"]["url"] == u)["meta"]
            pic = img(pg.get("image", ""), "thumb", sizes="(max-width: 700px) 100vw, 33vw") or f'<div class="gph" aria-hidden="true">{ui("tv")}</div>'
            out.append(f'<a class="gcard" href="{u}">{pic}<div><p class="eyebrow">{esc(pg.get("kicker", ""))}</p><h3>{esc(pg["card_title"])}</h3><p>{esc(pg["card_text"])}</p><span class="more">Leer {ui("arrow")}</span></div></a>')
        return f'<div class="gcards">{"".join(out)}</div>'

    body = re.sub(r"\{\{cards:([^}]+)\}\}", cards, body)
    body = re.sub(r"\{\{walink:([^}]+)\}\}", wa, body)
    body = re.sub(r"\{\{img:([^}]+)\}\}", im, body)
    body = re.sub(r"\{\{ui:([a-z]+)\}\}", lambda m: ui(m.group(1)), body)
    body = re.sub(r"\{\{bi:([a-z]+)\}\}", lambda m: brand_icon(m.group(1), "ic"), body)
    body = body.replace("{{wa_display}}", esc(CFG["whatsapp"]["display"]))
    body = fill(body)
    return body


# ---------------------------------------------------------------- JSON-LD
ORG_ID = BASE + "/#org"


def jsonld(meta):
    graph = [
        {"@type": "Organization", "@id": ORG_ID, "name": BRAND, "url": BASE + "/",
         "logo": BASE + "/apple-touch-icon.png",
         "address": {"@type": "PostalAddress", "streetAddress": "48, Lot Al Mamounia, Route de Sefrou",
                     "postalCode": "30060", "addressLocality": "Fès", "addressCountry": "MA"},
         "contactPoint": {"@type": "ContactPoint", "contactType": "customer support",
                          "telephone": "+" + WA, "availableLanguage": ["Spanish"], "hoursAvailable": "Mo-Su 00:00-23:59"}},
        {"@type": "WebSite", "@id": BASE + "/#website", "url": BASE + "/", "name": BRAND, "inLanguage": "es-ES", "publisher": {"@id": ORG_ID}},
    ]
    url = url_abs(meta["url"])
    graph.append({"@type": "WebPage", "@id": url + "#page", "url": url, "name": meta["title"],
                  "description": meta["description"], "inLanguage": "es-ES", "isPartOf": {"@id": BASE + "/#website"}})
    if meta["url"] != "/":
        crumbs = [{"@type": "ListItem", "position": 1, "name": "Inicio", "item": BASE + "/"}]
        if meta.get("parent"):
            crumbs.append({"@type": "ListItem", "position": 2, "name": meta["parent"][0], "item": url_abs(meta["parent"][1])})
        crumbs.append({"@type": "ListItem", "position": len(crumbs) + 1, "name": meta.get("crumb", meta["h1"]), "item": url})
        graph.append({"@type": "BreadcrumbList", "itemListElement": crumbs})
    if meta.get("schema_offers"):
        offers = []
        for pk, plan in CFG["plans"].items():
            for o in plan["offers"]:
                dur = dur_txt(o["months"])
                offers.append({"@type": "Offer", "name": f'{plan["name"]} {dur}', "price": f'{o["price"]:.2f}',
                               "priceCurrency": "EUR", "availability": "https://schema.org/InStock", "url": url_abs("/precios/")})
        prices = [float(o["price"]) for o in offers]
        graph.append({"@type": "Product", "name": "Suscripción IPTV España — Premium y Diamond 4K",
                      "description": "Suscripción IPTV de 1 pantalla: Premium HD y Full HD y Diamond 4K, prueba gratis 24h.",
                      "brand": {"@type": "Brand", "name": BRAND},
                      "offers": {"@type": "AggregateOffer", "priceCurrency": "EUR", "lowPrice": f"{min(prices):.2f}",
                                 "highPrice": f"{max(prices):.2f}", "offerCount": len(offers), "offers": offers}})
    if meta.get("faq"):
        graph.append({"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": re.sub(r"<[^>]+>", "", a)}}
            for q, a in meta["faq"]]})
    if meta.get("type") in ("article", "guide"):
        art = {"@type": "BlogPosting" if meta["type"] == "article" else "Article", "headline": meta["h1"],
               "description": meta["description"], "datePublished": meta.get("date", CFG["published"]),
               "dateModified": meta.get("updated", meta.get("date", CFG["published"])), "inLanguage": "es-ES",
               "author": {"@id": ORG_ID}, "publisher": {"@id": ORG_ID}, "mainEntityOfPage": url}
        im_meta = CFG.get("images", {}).get(meta.get("image", ""))
        art["image"] = url_abs(im_meta["src"]) if im_meta and has_img(meta["image"]) else BASE + "/og.jpg"
        graph.append(art)
    return json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, separators=(",", ":"))


# ---------------------------------------------------------------- layout
def header(meta):
    cur = meta["url"]
    links = "".join(
        f'<a href="{u}"{" aria-current=\"page\"" if (u == cur or (u != "/" and cur.startswith(u))) else ""}>{esc(t)}</a>'
        for t, u in CFG["nav"]
    )
    return f'''<a class="skip" href="#main">Saltar al contenido</a>
<header class="hdr"><div class="wrap hdr-in">{logo_html()}
<nav class="nav" id="nav" aria-label="Menú principal">{links}
<a class="btn btn-cta sm nav-cta js-wa" data-wa="info" href="{esc(wa_url(WA_GENERIC["info"]))}" rel="noopener" target="_blank">Prueba gratis 24h</a></nav>
<button class="burger" type="button" aria-expanded="false" aria-controls="nav" aria-label="Abrir el menú">{ui("menu", "ic i-open")}{ui("close", "ic i-close")}</button>
</div></header>'''


def footer():
    cols = "".join(
        f'<div><h2 class="f-h">{esc(t)}</h2><ul>{"".join(f"<li><a href=\"{u}\">{esc(n)}</a></li>" for n, u in links)}</ul></div>'
        for t, links in CFG["footer"].items()
    )
    return f'''<footer class="ftr" id="footer"><div class="wrap">
<div class="f-top"><div class="f-brand">{logo_html()}<p>IPTV en España: Premium HD y Full HD o Diamond 4K, 1 pantalla, prueba gratis 24h y soporte por WhatsApp 24/7.</p>
<a class="btn btn-wa sm js-wa" data-wa="info" href="{esc(wa_url(WA_GENERIC["info"]))}" rel="noopener" target="_blank">{brand_icon("whatsapp", "ic")} Escribir por WhatsApp</a></div>{cols}</div>
{pay_icons("pay f-pay")}
<p class="f-legal">© 2026 {esc(BRAND)} · {esc(CFG["legal"]["address"])} · Servicio para uso personal.</p></div></footer>'''


def wa_popup():
    opts = [("info", "Información y prueba gratis 24h", "clock"), ("order", "Contratar o renovar", "spark"),
            ("help", "Ayuda para acceder al servicio", "shield"), ("bug", "Informar de un problema técnico", "grid")]
    btns = "".join(
        f'<a class="wa-opt" href="{esc(wa_url(WA_GENERIC[k]))}" rel="noopener" target="_blank">{ui(i)}<span>{esc(t)}</span>{ui("arrow", "ic go")}</a>'
        for k, t, i in opts
    )
    return f'''<div class="wa-pop" id="wa-pop" role="dialog" aria-modal="true" aria-labelledby="wa-pop-t" hidden>
<div class="wa-box"><button class="wa-x" type="button" aria-label="Cerrar">{ui("close")}</button>
<p class="wa-head">{brand_icon("whatsapp", "ic")}<span id="wa-pop-t">¿Cómo podemos ayudarte?</span></p>
<p class="wa-sub">Te respondemos por WhatsApp, 24 horas al día, 7 días a la semana.</p>{btns}</div></div>
<a class="wa-float js-wa" data-wa="info" href="{esc(wa_url(WA_GENERIC["info"]))}" rel="noopener" target="_blank" aria-label="Escríbenos por WhatsApp">{brand_icon("whatsapp", "ic")}</a>
<div class="sticky" id="sticky" aria-hidden="true"><a class="btn btn-cta" href="/precios/" tabindex="-1">Precios</a>
<a class="btn btn-wa js-wa" data-wa="info" href="{esc(wa_url(WA_GENERIC["info"]))}" rel="noopener" target="_blank" tabindex="-1">{brand_icon("whatsapp", "ic")} Prueba gratis 24h</a></div>'''


FONT_CSS = """@font-face{font-family:Bricolage;src:url(/assets/fonts/bricolage-grotesque-latin-700-normal.woff2) format("woff2");font-weight:700;font-display:swap}
@font-face{font-family:Bricolage;src:url(/assets/fonts/bricolage-grotesque-latin-800-normal.woff2) format("woff2");font-weight:800;font-display:swap}
@font-face{font-family:Bricolage;src:url(/assets/fonts/bricolage-grotesque-latin-ext-800-normal.woff2) format("woff2");font-weight:800;font-display:swap;unicode-range:U+0100-024F}
@font-face{font-family:Manrope;src:url(/assets/fonts/manrope-latin-400-normal.woff2) format("woff2");font-weight:400;font-display:swap}
@font-face{font-family:Manrope;src:url(/assets/fonts/manrope-latin-600-normal.woff2) format("woff2");font-weight:600;font-display:swap}
@font-face{font-family:Manrope;src:url(/assets/fonts/manrope-latin-700-normal.woff2) format("woff2");font-weight:700;font-display:swap}
"""


def page_hero(meta):
    if meta.get("type") == "home":
        return ""
    crumbs = '<a href="/">Inicio</a>'
    if meta.get("parent"):
        crumbs += f' <span aria-hidden="true">›</span> <a href="{meta["parent"][1]}">{esc(meta["parent"][0])}</a>'
    crumbs += f' <span aria-hidden="true">›</span> <span aria-current="page">{esc(meta.get("crumb", meta["h1"]))}</span>'
    pic = img(meta.get("image", ""), "ph-media", eager=True)
    date = ""
    if meta.get("type") in ("article", "guide"):
        date = f'<p class="meta-line">Actualizado el {es_date(meta.get("updated", CFG["published"]))} · lectura de {meta.get("read", 6)} min</p>'
    ctas = ""
    if meta.get("type") not in ("legal",):
        ctas = (f'<div class="ph-cta"><a class="btn btn-cta" href="/precios/">Ver precios {ui("arrow")}</a>'
                f'<a class="btn btn-ghost js-wa" data-wa="info" href="{esc(wa_url(WA_GENERIC["info"]))}" rel="noopener" target="_blank">Prueba gratis 24h</a></div>')
        if meta["url"] == "/precios/":
            ctas = (f'<div class="ph-cta"><a class="btn btn-cta" href="#premium">Ver los planes {ui("arrow")}</a>'
                    f'<a class="btn btn-ghost js-wa" data-wa="info" href="{esc(wa_url(WA_GENERIC["info"]))}" rel="noopener" target="_blank">Prueba gratis 24h</a></div>')
    cls = "ph has-media" if pic else "ph"
    return f'''<section class="{cls}" id="hero"><div class="wrap ph-in"><div class="ph-txt">
<nav class="crumbs" aria-label="Ruta de navegación">{crumbs}</nav>
<h1>{meta["h1"]}</h1><p class="lead">{meta.get("lead", "")}</p>{date}{ctas}</div>{pic}</div></section>'''


def brief_box(meta):
    if not meta.get("brief"):
        return ""
    return f'<aside class="brief"><p class="brief-t">En resumen</p>{meta["brief"]}</aside>'


def layout(meta, body):
    url = url_abs(meta["url"])
    og_img = BASE + "/og.jpg"
    im_meta = CFG.get("images", {}).get(meta.get("image", ""))
    if meta.get("og") and (ROOT / meta["og"].lstrip("/")).exists():
        og_img = url_abs(meta["og"])
    robots = '<meta name="robots" content="noindex">' if meta.get("noindex") else '<meta name="robots" content="index, follow, max-image-preview:large">'
    t = meta.get("type")
    main_cls = "prose-page" if t in ("article", "guide", "legal") else "sections"
    inner = body
    if t in ("article", "guide", "legal"):
        inner = f'<div class="wrap narrow prose">{brief_box(meta)}{body}</div>'
        if t != "legal":
            if not meta.get("no_best"):
                inner += best_price()
            if t == "guide":
                inner += faq_html(meta.get("faq"))
    if t not in ("legal", "home") and not meta.get("no_trial"):
        inner += trial_band()
    preload = ""
    if im_meta and has_img(meta.get("image", "")) and t != "home":
        pass
    return f'''<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(meta["title"])}</title>
<meta name="description" content="{esc(meta["description"])}">
{robots}
<link rel="canonical" href="{url}">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<meta name="theme-color" content="#150E1D">
<meta property="og:type" content="{"article" if t == "article" else "website"}">
<meta property="og:locale" content="es_ES">
<meta property="og:site_name" content="{esc(BRAND)}">
<meta property="og:title" content="{esc(meta.get("og_title", meta["title"]))}">
<meta property="og:description" content="{esc(meta["description"])}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{og_img}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:url" content="{url}">
<link rel="preload" href="/assets/fonts/bricolage-grotesque-latin-800-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/assets/fonts/manrope-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin>
<style>{FONT_CSS}{CSS}</style>
<script type="application/ld+json">{jsonld(meta)}</script>
</head>
<body class="t-{t or "page"}">
<svg width="0" height="0" style="position:absolute" aria-hidden="true">{SPRITE}</svg>
{header(meta)}
<main id="main" class="{main_cls}">
{page_hero(meta)}
{inner}
</main>
{footer()}
{wa_popup()}
<script>{JS}</script>
</body>
</html>
'''


# ---------------------------------------------------------------- load + build
def load_pages():
    pages = []
    for f in sorted((ROOT / "content" / "pages").glob("*.html")):
        raw = f.read_text(encoding="utf-8")
        m = re.match(r"\s*<!--meta\s*(\{.*?\})\s*-->\s*(.*)", raw, re.S)
        if not m:
            raise SystemExit(f"Missing meta block in {f.name}")
        meta = json.loads(m.group(1))
        meta["_file"] = f.name
        if meta.get("faq"):
            meta["faq"] = [[q, fill(a).replace("{{wa_display}}", CFG["whatsapp"]["display"])] for q, a in meta["faq"]]
        for k in ("lead", "brief"):
            if meta.get(k):
                meta[k] = fill(meta[k])
        pages.append({"meta": meta, "body": m.group(2)})
    urls = [p["meta"]["url"] for p in pages]
    dup = {u for u in urls if urls.count(u) > 1}
    if dup:
        raise SystemExit(f"Duplicate URLs: {dup}")
    return pages


PAGES = load_pages()


def clean_output():
    marker = ROOT / GENERATED_MARK
    if marker.exists():
        for line in marker.read_text().splitlines():
            p = ROOT / line
            if p.is_file():
                p.unlink()
        # remove now-empty generated folders
        for line in sorted(marker.read_text().splitlines(), key=len, reverse=True):
            d = (ROOT / line).parent
            while d != ROOT and d.exists() and not any(d.iterdir()):
                d.rmdir()
                d = d.parent


def build():
    clean_output()
    written = []
    for pg in PAGES:
        meta = pg["meta"]
        body = render_body(pg["body"], meta)
        out_html = layout(meta, body)
        if meta.get("url") == "/404":
            out = ROOT / "404.html"
        elif meta["url"] == "/":
            out = ROOT / "index.html"
        else:
            out = ROOT / meta["url"].strip("/") / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(out_html, encoding="utf-8")
        written.append(str(out.relative_to(ROOT)))
    # static root files
    for f in (ROOT / "static").iterdir():
        shutil.copy2(f, ROOT / f.name)
        written.append(f.name)
    # sitemap + robots
    entries = []
    for pg in sorted(PAGES, key=lambda p: (p["meta"]["url"] != "/", p["meta"]["url"])):
        m = pg["meta"]
        if m.get("noindex") or m["url"] == "/404":
            continue
        entries.append(f"<url><loc>{url_abs(m['url'])}</loc><lastmod>{m.get('updated', CFG['published'])}</lastmod></url>")
    (ROOT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(entries) + "\n</urlset>\n", encoding="utf-8")
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n", encoding="utf-8")
    written += ["sitemap.xml", "robots.txt"]
    (ROOT / GENERATED_MARK).write_text("\n".join(written) + "\n")
    print(f"Built {len(PAGES)} pages -> {BASE}")


if __name__ == "__main__":
    build()
