import os
import time
import requests
from bs4 import BeautifulSoup

BASE_URL = "https://www.easyayurveda.com"

OUTPUT_DIR = "backend/data/corpus"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Ayurvedic Intelligence Research Bot)"
}

PAGES = {
    "ashwagandha": "/ashwagandha/",
    "brahmi": "/brahmi/",
    "triphala": "/triphala/",
    "neem": "/neem/",
    "gokshura": "/gokshura/",
    "turmeric": "/turmeric-benefits/",
    "shatavari": "/shatavari/",
    "tulsi": "/tulsi/",
    "punarnava": "/punarnava/",
    "giloy": "/giloy/"
}


def clean_text(text):
    """Normalize whitespace"""
    lines = [line.strip() for line in text.splitlines()]
    lines = [line for line in lines if line]
    return "\n".join(lines)


def extract_article_text(soup):
    """
    Extract main article body.
    EasyAyurveda uses WordPress so article content is usually
    inside a div with class 'entry-content'.
    """
    article_div = soup.find("div", class_="entry-content")

    if not article_div:
        return ""

    text = article_div.get_text(separator="\n")
    return clean_text(text)


def scrape_page(name, path):

    filename = f"{name}_monograph.txt"
    filepath = os.path.join(OUTPUT_DIR, filename)

    if os.path.exists(filepath):
        print(f"Skipping existing: {filename}")
        return

    url = BASE_URL + path
    print(f"Scraping: {url}")

    try:
        r = requests.get(url, headers=HEADERS, timeout=20)

        if r.status_code != 200:
            print("Failed:", r.status_code)
            return

        soup = BeautifulSoup(r.text, "html.parser")

        title_tag = soup.find("h1")
        title = title_tag.get_text(strip=True) if title_tag else name

        article_text = extract_article_text(soup)

        if not article_text:
            print("Warning: No article text found")
            return

        with open(filepath, "w", encoding="utf-8") as f:
            f.write(f"TITLE: {title}\n\n")
            f.write(article_text)

        print(f"Saved: {filename}")

    except Exception as e:
        print("Error:", e)


def main():

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    print("Starting EasyAyurveda scraper...\n")

    for herb, path in PAGES.items():
        scrape_page(herb, path)

        # polite crawling delay
        time.sleep(2)

    print("\nDone.")


if __name__ == "__main__":
    main()