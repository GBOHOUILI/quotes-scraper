# test_scraper_playwright.py
from playwright.sync_api import sync_playwright

# Sujet à tester
topic = "motivational"
url = f"https://www.brainyquote.com/topics/{topic}-quotes"

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)  # headless=True pour ne pas ouvrir la fenêtre
    page = browser.new_page()
    page.goto(url)

    # Sélecteurs à ajuster selon l'inspection du site
    quote_blocks = page.query_selector_all("div.qb-quote")  # exemple, à vérifier

    print(f"Nombre de citations trouvées : {len(quote_blocks)}\n")

    for i, quote in enumerate(quote_blocks, 1):
        text_el = quote.query_selector("a.b-qt")  # texte de la citation
        author_el = quote.query_selector("a.bq-aut")  # auteur
        img_el = quote.query_selector("img")  # image si elle existe

        text = text_el.inner_text() if text_el else "N/A"
        author = author_el.inner_text() if author_el else "N/A"
        img_url = img_el.get_attribute("src") if img_el else None

        print(f"{i}. {text} — {author}")
        print(f"Image : {img_url}\n")

    browser.close()
