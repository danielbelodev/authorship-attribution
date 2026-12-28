import csv, re

csv.field_size_limit(10_000_000)
KEINE_PERSON = {"", "kein autor", "apa", "red", "redaktion", "öqv", "fipu", "eastblog", "eastblog.", "schulgschichtn", "tedxvienna"}
SIGNATUR = re.compile(r"\([^()]{1,150},\s*\d{1,2}\.\s?\d{1,2}\.\s?\d{4}\)")

behalten = name_am_ende = 0
beispiele = []

with open("data/articles.csv", newline="", encoding="utf-8", errors="replace") as alt, \
     open("data/articles_mit_autor.csv", "w", newline="", encoding="utf-8") as neu:
    writer = csv.DictWriter(neu, fieldnames=["url", "lastmod", "author", "content"], extrasaction="ignore")
    writer.writeheader()
    for row in csv.DictReader(alt):
        autor = (row["author"] or "").strip()
        text = (row["content"] or "").strip()
        if autor.lower() in KEINE_PERSON or not text:
            continue
        writer.writerow(row)
        behalten += 1

        ende = SIGNATUR.sub("", text).strip()[-150:]
        name = re.split(r",|\s+aus\s+", autor)[0].strip()
        if name and name.lower() in ende.lower():
            name_am_ende += 1
            if len(beispiele) < 15:
                beispiele.append(ende)

print("Behalten:", behalten)
print("Name steht trotz Bereinigung noch am Ende:", name_am_ende)
print(*beispiele, sep="\n---\n")