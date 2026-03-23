import os
import time
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

BASE_URL = "https://ayushportal.nic.in/"
SEARCH_URL = "https://ayushportal.nic.in/srch1.aspx"

CORPUS_DIR = "backend/data/corpus"

SEARCH_TERMS = [
    "ashwagandha","brahmi","triphala","neem","gokshura",
    "turmeric","shatavari","guduchi","tulsi","punarnava",
    "vata disorder","pitta disorder","kapha disorder",
    "kidney stones ayurveda","anxiety ayurveda",
    "insomnia ayurveda","skin disorder ayurveda",
    "digestive disorder ayurveda","arthritis ayurveda",
    "diabetes ayurveda","obesity ayurveda"
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Ayurvedic Intelligence Research Bot)"
}

session = requests.Session()
session.headers.update(HEADERS)

os.makedirs(CORPUS_DIR, exist_ok=True)


def file_exists(prefix, index):
    filename = f"{prefix}_{index:03d}.txt"
    return os.path.exists(os.path.join(CORPUS_DIR, filename))


def save_result(term, index, title, authors, source, year, abstract, fulltext=""):
    filename = f"{term.replace(' ','_')}_{index:03d}.txt"
    filepath = os.path.join(CORPUS_DIR, filename)

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(f"TITLE: {title}\n")
        f.write(f"AUTHORS: {authors}\n")
        f.write(f"SOURCE: {source}\n")
        f.write(f"YEAR: {year}\n\n")
        f.write("ABSTRACT:\n")
        f.write(abstract.strip() + "\n\n")

        if fulltext:
            f.write("FULL TEXT:\n")
            f.write(fulltext.strip())

    print(f"Saved: {filename}")


def parse_article_page(url):
    """Extract metadata from article page"""
    try:
        r = session.get(url, timeout=20)
        soup = BeautifulSoup(r.text, "html.parser")

        title = soup.find("title").get_text(strip=True) if soup.find("title") else ""

        text = soup.get_text("\n", strip=True)

        authors = ""
        source = ""
        year = ""
        abstract = ""

        # simple heuristics
        for line in text.split("\n"):
            if "Author" in line:
                authors = line
            if "Journal" in line or "Source" in line:
                source = line
            if "20" in line and len(line) < 15:
                year = line
            if "Abstract" in line:
                abstract = line

        return title, authors, source, year, abstract, text

    except Exception as e:
        print("Article parse error:", e)
        return "", "", "", "", "", ""


def search_term(term):
    print(f"\nSearching for: {term}")

    params = {
        "q": term
    }

    try:
        r = session.get(SEARCH_URL, params=params, timeout=20)
        soup = BeautifulSoup(r.text, "html.parser")

        links = soup.find_all("a")

        results = []

        for a in links:
            href = a.get("href")
            if href and "ShowDefault.aspx" in href:
                results.append(urljoin(BASE_URL, href))

        print(f"Found {len(results)} potential results")

        for i, link in enumerate(results, start=1):

            if file_exists(term.replace(" ","_"), i):
                print(f"Skipping existing file {i}")
                continue

            title, authors, source, year, abstract, fulltext = parse_article_page(link)

            save_result(
                term.replace(" ","_"),
                i,
                title,
                authors,
                source,
                year,
                abstract,
                fulltext
            )

            time.sleep(2)

    except Exception as e:
        print("Search error:", e)


def main():
    print("Starting AYUSH scraper...\n")

    for term in SEARCH_TERMS:
        search_term(term)

    print("\nDone.")


if __name__ == "__main__":
    main()