import asyncio
import logging
import re
import time
import requests
import os
from typing import List, Dict, Optional
from urllib.parse import urljoin, urlparse
from playwright.async_api import async_playwright, Page, Browser
from supabase_client import insert_quote, upload_image

# Configuration du logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('scraper.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class BrainyQuoteScraper:
    def __init__(self):
        self.browser: Optional[Browser] = None
        self.page: Optional[Page] = None
        self.base_url = "https://www.brainyquote.com"
        self.scraped_quotes = []
        self.is_running = False
        self.total_processed = 0
        
    async def start_browser(self):
        """Démarre le navigateur Playwright"""
        try:
            playwright = await async_playwright().start()
            self.browser = await playwright.chromium.launch(
                headless=True,
                args=['--no-sandbox', '--disable-dev-shm-usage']
            )
            self.page = await self.browser.new_page()
            
            # Configuration de la page
            await self.page.set_viewport_size({"width": 1920, "height": 1080})
            await self.page.set_extra_http_headers({
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
            })
            
            logger.info("✅ Navigateur démarré avec succès")
            
        except Exception as e:
            logger.error(f"❌ Erreur lors du démarrage du navigateur: {e}")
            raise

    async def close_browser(self):
        """Ferme le navigateur"""
        try:
            if self.page:
                await self.page.close()
            if self.browser:
                await self.browser.close()
            logger.info("✅ Navigateur fermé")
        except Exception as e:
            logger.error(f"❌ Erreur lors de la fermeture du navigateur: {e}")

    def format_topic_url(self, topic: str) -> str:
        """Formate le sujet pour créer l'URL BrainyQuote"""
        formatted_topic = topic.lower().replace(" ", "-")
        return f"{self.base_url}/topics/{formatted_topic}-quotes"

    async def wait_for_page_load(self):
        """Attend que la page soit complètement chargée"""
        try:
            await self.page.wait_for_load_state('networkidle', timeout=10000)
            await asyncio.sleep(1)  # Attente supplémentaire pour s'assurer que tout est chargé
        except Exception as e:
            logger.warning(f"⚠️ Timeout lors du chargement de la page: {e}")

    async def handle_load_more_button(self) -> bool:
        """Gère la pagination - cherche le bouton Next"""
        try:
            next_button = await self.page.query_selector("a.page-link[href*='_2'], a[href*='_']:not(.disabled)")
            
            if next_button:
                href = await next_button.get_attribute('href')
                text = await next_button.inner_text()
                
                if href and ('_2' in href or 'Next' in text):
                    logger.info("📥 Bouton 'Next' détecté, navigation vers la page suivante...")
                    await next_button.click()
                    await self.wait_for_page_load()
                    return True
            
            return False
        except Exception as e:
            logger.warning(f"Erreur lors de la gestion de la pagination: {e}")
            return False

    async def extract_quotes_from_page(self) -> None:
        """Extrait toutes les citations de la page actuelle"""
        try:
            await self.page.wait_for_selector('.grid-item.qb', timeout=10000)
            
            quote_elements = await self.page.query_selector_all('.grid-item.qb.clearfix.bqQt')
            
            if not quote_elements:
                quote_elements = await self.page.query_selector_all('.grid-item.qb')
                filtered_elements = []
                for element in quote_elements:
                    class_attr = await element.get_attribute('class')
                    if 'bqQt' in class_attr:
                        filtered_elements.append(element)
                quote_elements = filtered_elements
            
            logger.info(f"✅ {len(quote_elements)} citations trouvées")
            
            if not quote_elements:
                logger.warning("⚠️ Aucune citation trouvée avec les sélecteurs connus")
                return

            for i, quote_element in enumerate(quote_elements):
                if not self.is_running:
                    break
                    
                try:
                    quote_data = await self.extract_single_quote(quote_element, i)
                    if quote_data:
                        self.scraped_quotes.append(quote_data)
                        self.total_processed += 1
                        logger.info(f"📝 Citation {self.total_processed} extraite: {quote_data['author']}")
                        
                except Exception as e:
                    logger.error(f"❌ Erreur lors de l'extraction de la citation {i}: {e}")
                    continue

        except Exception as e:
            logger.error(f"❌ Erreur lors de l'extraction des citations: {e}")
            
    async def extract_single_quote(self, quote_element, index: int) -> Optional[Dict]:
        """Extrait les données d'une citation individuelle"""
        try:
            text_element = await quote_element.query_selector('a.b-qt')
            if text_element:
                quote_text = await text_element.inner_text()
                quote_link = await text_element.get_attribute('href')
            
            if not quote_text:
                logger.warning(f"⚠️ Texte de citation non trouvé pour l'élément {index}")
                return None
                
            quote_text = quote_text.strip().strip('"').strip()
            
            if quote_link and not quote_link.startswith('http'):
                quote_link = urljoin(self.base_url, quote_link)
            
            author_name = None
            author_element = await quote_element.query_selector('a.bq-aut')
            if author_element:
                author_name = await author_element.inner_text()
            
            if not author_name:
                logger.warning(f"⚠️ Auteur non trouvé pour la citation {index}")
                author_name = "Unknown Author"
            
            author_name = author_name.strip()
            
            image_url = await self.extract_quote_image(quote_element)
            
            return {
                'author': author_name,
                'text': quote_text,
                'link': quote_link,
                'image_url': image_url
            }
            
        except Exception as e:
            logger.error(f"❌ Erreur lors de l'extraction de la citation {index}: {e}")
            return None

    async def extract_quote_image(self, quote_element) -> Optional[str]:
        """Extrait l'URL de l'image de la citation si disponible"""
        try:
            image_container = await quote_element.query_selector('.qti-listm')
            if image_container:
                img_element = await image_container.query_selector('img.bqphtgrid')
                if img_element:
                    img_src = await img_element.get_attribute('src')
                    if img_src:
                        if not img_src.startswith('http'):
                            img_src = urljoin(self.base_url, img_src)
                        return img_src
            logger.info(f"ℹ️ Aucune image trouvée pour la citation")
            return None
            
        except Exception as e:
            logger.warning(f"Erreur lors de l'extraction de l'image: {e}")
            return None

    def download_image(self, image_url: str, filename: str) -> Optional[str]:
        """Télécharge une image et la sauvegarde localement"""
        try:
            response = requests.get(image_url, timeout=10)
            response.raise_for_status()
            
            with open(filename, 'wb') as f:
                f.write(response.content)
            
            logger.info(f"📷 Image téléchargée: {filename}")
            return filename
            
        except Exception as e:
            logger.error(f"❌ Erreur lors du téléchargement de l'image {image_url}: {e}")
            return None

    async def save_to_database(self, quotes: List[Dict]):
        """Sauvegarde les citations dans Supabase"""
        logger.info(f"💾 Sauvegarde de {len(quotes)} citations dans la base de données...")
        
        for i, quote in enumerate(quotes):
            if not self.is_running:
                break
                
            try:
                image_url = None
                
                if quote.get('image_url'):
                    image_filename = f"quote_{int(time.time())}_{i}.jpg"
                    local_image_path = self.download_image(quote['image_url'], image_filename)
                    
                    if local_image_path:
                        image_url = upload_image(local_image_path, image_filename)
                        if image_url:
                            logger.info(f"☁️ Image uploadée vers Supabase: {image_filename}")
                            os.remove(local_image_path)
                        else:
                            logger.error(f"❌ Échec upload image: {image_filename}")
                
                result = insert_quote(
                    author=quote['author'],
                    text=quote['text'],
                    link=quote['link'],
                    image_url=image_url
                )
                
                if result:
                    logger.info(f"✅ Citation sauvegardée: {quote['author'][:30]}...")
                else:
                    logger.error(f"❌ Erreur lors de la sauvegarde de la citation: {quote['author']}")
                    
            except Exception as e:
                logger.error(f"❌ Erreur lors de la sauvegarde de la citation {i}: {e}")
                continue

    async def scrape_topic(self, topic: str, max_quotes: int = 100) -> List[Dict]:
        """Scrape les citations d'un sujet donné"""
        self.is_running = True
        self.total_processed = 0
        self.scraped_quotes = []
        
        try:
            await self.start_browser()
            
            url = self.format_topic_url(topic)
            logger.info(f"🔍 Démarrage du scraping pour le sujet: {topic}")
            logger.info(f"📍 URL: {url}")
            
            await self.page.goto(url, wait_until='networkidle')
            await self.wait_for_page_load()
            
            page_title = await self.page.title()
            if "page not found" in page_title.lower() or "404" in page_title:
                logger.error(f"❌ Page non trouvée pour le sujet: {topic}")
                return []
            
            logger.info(f"📄 Page chargée: {page_title}")
            
            page_count = 0
            max_pages = 10
            
            while self.is_running and len(self.scraped_quotes) < max_quotes and page_count < max_pages:
                page_count += 1
                logger.info(f"📖 Traitement de la page {page_count}...")
                
                previous_count = len(self.scraped_quotes)
                await self.extract_quotes_from_page()
                added = len(self.scraped_quotes) - previous_count
                
                if added == 0:
                    logger.info("ℹ️ Aucune nouvelle citation trouvée, arrêt du scraping")
                    break
                
                logger.info(f"📊 Total de citations collectées: {len(self.scraped_quotes)}")
                
                has_more = await self.handle_load_more_button()
                
                if not has_more:
                    logger.info("ℹ️ Aucune page suivante trouvée, scraping terminé")
                    break
                
                await asyncio.sleep(2)
            
            if len(self.scraped_quotes) > max_quotes:
                self.scraped_quotes = self.scraped_quotes[:max_quotes]
                logger.info(f"⚠️ Limitation appliquée: {max_quotes} citations conservées")
            
            if self.scraped_quotes:
                await self.save_to_database(self.scraped_quotes)
            
            logger.info(f"✅ Scraping terminé! {len(self.scraped_quotes)} citations collectées pour '{topic}'")
            
        except Exception as e:
            logger.error(f"❌ Erreur durant le scraping: {e}")
            
        finally:
            await self.close_browser()
            self.is_running = False
            
        return self.scraped_quotes

    def stop_scraping(self):
        """Arrête le processus de scraping"""
        self.is_running = False
        logger.info("🛑 Arrêt du scraping demandé")

    def get_progress(self) -> Dict:
        """Retourne l'état du scraping"""
        return {
            'is_running': self.is_running,
            'total_processed': self.total_processed,
            'quotes_collected': len(self.scraped_quotes)
        }

async def scrape_brainyquote(topic: str, max_quotes: int = 50) -> List[Dict]:
    """Fonction simple pour scraper BrainyQuote"""
    scraper = BrainyQuoteScraper()
    try:
        quotes = await scraper.scrape_topic(topic, max_quotes)
        return quotes
    except Exception as e:
        logger.error(f"❌ Erreur dans scrape_brainyquote: {e}")
        return []

if __name__ == "__main__":
    async def main():
        topic = "love"
        quotes = await scrape_brainyquote(topic, max_quotes=1000)
        
        print(f"\n✅ {len(quotes)} citations récupérées pour '{topic}':")
        for i, quote in enumerate(quotes[:3], 1):
            print(f"\n{i}. Auteur: {quote['author']}")
            print(f"   Citation: {quote['text'][:100]}...")
            print(f"   Lien: {quote['link']}")
            if quote['image_url']:
                print(f"   Image: {quote['image_url']}")
    
    try:
        asyncio.run(main())
    except Exception as e:
        print(f"Erreur: {e}")
    finally:
        try:
            loop = asyncio.get_event_loop()
            if not loop.is_closed():
                loop.close()
        except:
            pass