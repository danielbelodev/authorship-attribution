"""
Crawler für derStandard.at über die monatlichen XML-Sitemaps.

    python crawler/derstandard.py archive --start-year 2013   # komplettes Archiv
    python crawler/derstandard.py today                       # nur heutige Artikel (für den Airflow-DAG)
"""
import argparse
import csv
import os
import re
from datetime import datetime, timezone

import requests
from bs4 import BeautifulSoup

# Cookie für die DSGVO-Zustimmung, sonst liefert die Seite nur den Zustimmungsdialog
COOKIES = {'DSGVO_ZUSAGE_V1': 'true'}
TIMEOUT = 30
CSV_HEADER = ["url", "lastmod", "author", "content"]
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")

# Artikel sind länger als das Standardlimit des csv-Moduls erlaubt
csv.field_size_limit(10_000_000)


def clean_authors(author):
    """Vereinheitlicht die Trennzeichen: "A und B / C" -> "A, B, C"."""
    # "und"/"oder" nur als eigenes Wort trennen, sonst wird aus "Sigmund" ein "Sigm"
    author = re.sub(r'\s*[,&/]\s*|\s+(?:und|oder)\s+', ',', author)
    return ", ".join(name.strip() for name in author.split(',') if name.strip())


def parse_article(html):
    """Liest Text und Autor:in aus dem HTML eines Artikels."""
    article = BeautifulSoup(html, 'html.parser')
    author = "kein Autor"

    header = article.find("header")
    if header:
        author_span = header.find("span", class_="simple")
        if author_span:
            author = author_span.get_text(strip=True)

    origins_div = article.find("div", class_="article-origins")
    if origins_div:
        author = origins_div.get_text(strip=True)

    if author != "kein Autor":
        author = clean_authors(author)

    article_body = article.find("div", class_="article-body")
    if article_body is None:
        return "", author

    # Absätze in <aside> gehören nicht zum Artikeltext
    paragraphs = [p.get_text(strip=True) for p in article_body.find_all("p") if p.find_parent("aside") is None]
    return " ".join(paragraphs), author


def extract_article_content(url):
    try:
        response = requests.get(url, cookies=COOKIES, timeout=TIMEOUT)
        response.raise_for_status()
    except requests.RequestException as e:
        print(f"Fehler beim Laden von {url}: {e}")
        return "", ""
    return parse_article(response.text)


def fetch_sitemap(year, month):
    """Gibt alle (url, lastmod) eines Monats zurück."""
    sitemap_url = f"https://www.derstandard.at/sitemaps/sitemap-{year}-{month:02}.xml"
    print(f"Sitemap: {sitemap_url}")
    response = requests.get(sitemap_url, cookies=COOKIES, timeout=TIMEOUT)
    response.raise_for_status()

    entries = []
    for url_tag in BeautifulSoup(response.content, 'xml').find_all('url'):
        loc, lastmod = url_tag.find('loc'), url_tag.find('lastmod')
        if loc and lastmod:
            entries.append((loc.text, lastmod.text))
    return entries


def read_seen_urls(csv_path):
    if not os.path.exists(csv_path):
        return set()
    with open(csv_path, newline='', encoding='utf-8') as file:
        return {row['url'] for row in csv.DictReader(file)}


def save_to_csv(csv_path, rows):
    os.makedirs(os.path.dirname(os.path.abspath(csv_path)), exist_ok=True)
    is_new = not os.path.exists(csv_path)
    with open(csv_path, "a", newline='', encoding='utf-8') as file:
        writer = csv.writer(file)
        if is_new:
            writer.writerow(CSV_HEADER)
        writer.writerows(rows)
    print(f"{len(rows)} neue Artikel in {csv_path} gespeichert")


def crawl_entries(entries, csv_path):
    """Lädt alle noch nicht gespeicherten Artikel und hängt sie an die CSV-Datei an."""
    seen_urls = read_seen_urls(csv_path)
    rows = []
    for url, lastmod in entries:
        if url in seen_urls:
            continue
        content, author = extract_article_content(url)
        if content:
            rows.append((url, lastmod, author, content))
            seen_urls.add(url)
    if rows:
        save_to_csv(csv_path, rows)
    return len(rows)


def is_from_day(lastmod, day):
    """Prüft das Datum in UTC, weil die Sitemaps verschiedene Zeitzonen enthalten."""
    try:
        parsed = datetime.fromisoformat(lastmod.replace('Z', '+00:00'))
    except ValueError:
        return False
    return parsed.astimezone(timezone.utc).date() == day


def crawl_today(csv_path):
    now = datetime.now(timezone.utc)
    entries = [e for e in fetch_sitemap(now.year, now.month) if is_from_day(e[1], now.date())]
    return crawl_entries(entries, csv_path)


def crawl_archive(csv_path, start_year):
    now = datetime.now(timezone.utc)
    total = 0
    for year in range(start_year, now.year + 1):
        for month in range(1, 13):
            if (year, month) > (now.year, now.month):
                break
            try:
                total += crawl_entries(fetch_sitemap(year, month), csv_path)
            except requests.RequestException as e:
                # Ein fehlender Monat soll nicht den ganzen Lauf abbrechen
                print(f"Sitemap {year}-{month:02} übersprungen: {e}")
    return total


def main():
    parser = argparse.ArgumentParser(description="Crawler für derStandard.at")
    parser.add_argument("mode", choices=["archive", "today"])
    parser.add_argument("--start-year", type=int, default=2013)
    parser.add_argument("--csv", default=None, help="Standard: data/articles.csv bzw. data/articles_today.csv")
    args = parser.parse_args()

    if args.mode == "archive":
        count = crawl_archive(args.csv or os.path.join(DATA_DIR, "articles.csv"), args.start_year)
    else:
        count = crawl_today(args.csv or os.path.join(DATA_DIR, "articles_today.csv"))
    print(f"Fertig: {count} neue Artikel")


if __name__ == "__main__":
    main()
