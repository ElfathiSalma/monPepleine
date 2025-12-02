import os
from typing import List, Dict
from scraper import UniversalScraper  # Assure-toi que cette classe est importée ou définie ici

def scrap_to_csv(url: str, output_path: str):
    print(f"Début du scraping sur : {url}")
    try:
        scraper = UniversalScraper()

        num_pages = 1
        fields = ['title', 'link', 'rating', 'price']

        products = []
        pages = scraper.generate_pagination_urls(url, num_pages)
        print(f"Pages à scraper : {pages}")

        for page_url in pages:
            print(f"Scraping page: {page_url}")
            products_page = scraper.scrape_products(page_url, fields)
            print(f"Nombre de produits trouvés sur cette page : {len(products_page)}")
            products.extend(products_page)

        if not products:
            print("⚠️ Aucun produit trouvé, le fichier CSV ne sera pas créé.")
            return

        scraper.save_to_csv(products, output_path, fields)
        print(f"✅ Fichier sauvegardé ici : {output_path}")

        if not os.path.exists(output_path):
            print("❌ Le fichier n'existe pas après la sauvegarde !")

    except Exception as e:
        print(f"Exception lors du scraping : {e}")
        raise e
