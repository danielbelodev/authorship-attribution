"""
Importiert gecrawlte Artikel aus einer CSV-Datei in MySQL.

    python database/import_articles.py data/articles.csv

Bereits importierte Artikel (gleiche URL) werden übersprungen.
"""
import csv
import os
import re
import sys
import unicodedata
from datetime import timezone

from dateutil import parser as date_parser
from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Table, Text, create_engine
from sqlalchemy.dialects.mysql import LONGTEXT
from sqlalchemy.orm import Session, declarative_base, relationship

DB_URL = os.getenv("DB_URL", "mysql+mysqlconnector://root@localhost:3306/diplomarbeit")
BATCH_SIZE = 50

# Artikel sind länger als das Standardlimit des csv-Moduls erlaubt
csv.field_size_limit(10_000_000)

Base = declarative_base()

# n:m-Beziehung: Ein Artikel kann mehrere Autor:innen haben
article_author_association = Table(
    'placeholder', Base.metadata,
    Column('article_id', Integer, ForeignKey('articles.id'), primary_key=True),
    Column('author_id', Integer, ForeignKey('authors.id'), primary_key=True),
)


class Article(Base):
    __tablename__ = 'articles'

    id = Column(Integer, primary_key=True, autoincrement=True)
    url = Column(Text, nullable=False)
    lastmod = Column(DateTime, nullable=False)
    content = Column(Text().with_variant(LONGTEXT, 'mysql'), nullable=False)
    authors = relationship("Author", secondary=article_author_association, back_populates="articles")


class Author(Base):
    __tablename__ = 'authors'

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False, unique=True)
    articles = relationship("Article", secondary=article_author_association, back_populates="authors")


def split_joined_names(text):
    """
    Trennt Namen, die ohne Leerzeichen aneinanderhängen:
    "Fabian SchmidRenate Graber" -> ["Fabian Schmid", "Renate Graber"]
    """
    parts = re.split(r'(?<=[a-zäöüß])(?=[A-ZÄÖÜ])', text)
    if len(parts) > 1 and all(' ' in part.strip() for part in parts):
        return parts
    if len(parts) == 2 and ' ' not in text:  # "MaxMustermann"
        return [" ".join(parts)]
    return [text]  # z. B. "Colette McDonald"


def extract_authors(author_text):
    """Macht aus der Autorenzeile eine Liste von Namen, ohne "Verfasst von" und Ortsangaben ("aus Wien")."""
    author_text = re.sub(r'^Verfasst von\s+', '', author_text.strip())

    authors = []
    for part in re.split(r',|\s+und\s+', author_text):
        # Ortsangabe entfernen, auch bei mehreren Personen hintereinander ("A B aus Wien C D aus Graz")
        for name in re.split(r'\s+aus\s+\S+(?:\s+|$)', part):
            for single_name in split_joined_names(name):
                single_name = re.sub(r'\s+', ' ', single_name).strip()[:255]
                if single_name and single_name not in authors:
                    authors.append(single_name)
    return authors


def parse_lastmod(value):
    """ISO-Zeitstempel mit beliebiger Zeitzone -> UTC ohne Zeitzone (für MySQL DATETIME)."""
    parsed = date_parser.parse(value)
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone(timezone.utc).replace(tzinfo=None)
    return parsed.replace(microsecond=0)


def name_key(name):
    """Gleicher Schlüssel für "Ljubiša Tošić" und "Ljubisa Tosic", unabhängig von Groß-/Kleinschreibung."""
    decomposed = unicodedata.normalize("NFKD", name)
    return "".join(c for c in decomposed if not unicodedata.combining(c)).casefold()

def import_articles(csv_path, engine):
    imported = skipped = 0
    with Session(engine) as session, open(csv_path, newline='', encoding='utf-8') as csv_file:
        known_urls = {url for (url,) in session.query(Article.url)}
        
        known_authors = {name_key(author.name): author for author in session.query(Author)}

        for row in csv.DictReader(csv_file):
            if row['url'] in known_urls:
                skipped += 1
                continue
            try:
                lastmod = parse_lastmod(row['lastmod'])
            except (ValueError, OverflowError):
                print(f"Ungültiges Datum, übersprungen: {row['url']}")
                skipped += 1
                continue

            article = Article(url=row['url'], lastmod=lastmod, content=row['content'])
            for name in extract_authors(row['author']):
                author = known_authors.get(name_key(name))
                if author is None:
                    author = known_authors[name_key(name)] = Author(name=name)
                if author not in article.authors:
                    article.authors.append(author)
            session.add(article)
            known_urls.add(row['url'])

            imported += 1
            if imported % BATCH_SIZE == 0:
                session.commit()
        session.commit()
    return imported, skipped


def main():
    if len(sys.argv) != 2:
        sys.exit("Aufruf: python database/import_articles.py <datei.csv>")
    if not os.path.exists(sys.argv[1]):
        print(f"{sys.argv[1]} existiert nicht, nichts zu importieren.")
        return
    imported, skipped = import_articles(sys.argv[1], create_engine(DB_URL))
    print(f"Import abgeschlossen: {imported} neue Artikel, {skipped} übersprungen.")


if __name__ == "__main__":
    main()
