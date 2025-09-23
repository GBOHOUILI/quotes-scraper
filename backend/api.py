from fastapi import FastAPI, HTTPException, BackgroundTasks, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import asyncio
import json
import csv
import io
import os
import logging
from datetime import datetime
import threading
from scraper import BrainyQuoteScraper, scrape_brainyquote

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="BrainyQuote Scraper API",
    description="API pour scraper les citations de BrainyQuote",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

scraper_instance: Optional[BrainyQuoteScraper] = None
scraping_status = {
    "is_running": False,
    "topic": None,
    "total_processed": 0,
    "quotes_collected": 0,
    "start_time": None,
    "error": None
}
scraped_data: List[Dict] = []

class ScrapeRequest(BaseModel):
    topic: str
    max_quotes: int = 50

class ScrapingStatus(BaseModel):
    is_running: bool
    topic: Optional[str]
    total_processed: int
    quotes_collected: int
    start_time: Optional[str]
    error: Optional[str]

class QuoteResponse(BaseModel):
    author: str
    text: str
    link: str
    image_url: Optional[str]

@app.get("/")
async def root():
    """Route racine pour vérifier que l'API fonctionne"""
    return {
        "message": "BrainyQuote Scraper API",
        "version": "1.0.0",
        "status": "active"
    }

@app.post("/scraper/start")
async def start_scraping(request: ScrapeRequest, background_tasks: BackgroundTasks):
    """Démarre le processus de scraping en arrière-plan"""
    global scraper_instance, scraping_status, scraped_data
    
    if scraping_status["is_running"]:
        raise HTTPException(
            status_code=400, 
            detail="Le scraping est déjà en cours. Arrêtez-le d'abord."
        )
    
    if not request.topic or not request.topic.strip():
        raise HTTPException(status_code=400, detail="Le sujet ne peut pas être vide")
    
    if request.max_quotes <= 0 or request.max_quotes > 500:
        raise HTTPException(
            status_code=400, 
            detail="Le nombre maximum de citations doit être entre 1 et 500"
        )
    
    scraping_status.update({
        "is_running": True,
        "topic": request.topic.strip(),
        "total_processed": 0,
        "quotes_collected": 0,
        "start_time": datetime.now().isoformat(),
        "error": None
    })
    scraped_data.clear()
    
    background_tasks.add_task(run_scraping_task, request.topic.strip(), request.max_quotes)
    
    logger.info(f"Démarrage du scraping pour '{request.topic}' (max: {request.max_quotes})")
    
    return {
        "message": f"Scraping démarré pour le sujet '{request.topic}'",
        "topic": request.topic,
        "max_quotes": request.max_quotes,
        "status": "started"
    }

@app.post("/scraper/stop")
async def stop_scraping():
    """Arrête le processus de scraping en cours"""
    global scraper_instance, scraping_status
    
    if not scraping_status["is_running"]:
        raise HTTPException(status_code=400, detail="Aucun scraping en cours")
    
    if scraper_instance:
        scraper_instance.stop_scraping()
        logger.info("Arrêt du scraping demandé")
    
    scraping_status["is_running"] = False
    
    return {
        "message": "Arrêt du scraping demandé",
        "status": "stopping"
    }

@app.get("/scraper/status", response_model=ScrapingStatus)
async def get_scraping_status():
    """Retourne l'état actuel du scraping"""
    global scraper_instance
    if scraper_instance:
        progress = scraper_instance.get_progress()
        scraping_status.update({
            "is_running": progress["is_running"],
            "total_processed": progress["total_processed"],
            "quotes_collected": progress["quotes_collected"]
        })
    return ScrapingStatus(**scraping_status)

@app.get("/scraper/quotes")
async def get_scraped_quotes(
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0)
):
    """Retourne les citations scrapées avec pagination"""
    total = len(scraped_data)
    quotes = scraped_data[offset:offset + limit]
    
    return {
        "quotes": quotes,
        "total": total,
        "limit": limit,
        "offset": offset,
        "has_more": offset + limit < total
    }

@app.get("/scraper/export/json")
async def export_quotes_json():
    """Exporte les citations au format JSON"""
    if not scraped_data:
        raise HTTPException(status_code=404, detail="Aucune citation disponible pour l'export")
    
    export_data = {
        "exported_at": datetime.now().isoformat(),
        "total_quotes": len(scraped_data),
        "topic": scraping_status.get("topic"),
        "quotes": scraped_data
    }
    
    json_content = json.dumps(export_data, indent=2, ensure_ascii=False)
    
    response = StreamingResponse(
        io.BytesIO(json_content.encode('utf-8')),
        media_type="application/json",
        headers={
            "Content-Disposition": f"attachment; filename=quotes_{scraping_status.get('topic', 'export')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        }
    )
    
    return response

@app.get("/scraper/export/csv")
async def export_quotes_csv():
    """Exporte les citations au format CSV"""
    if not scraped_data:
        raise HTTPException(status_code=404, detail="Aucune citation disponible pour l'export")
    
    output = io.StringIO()
    writer = csv.DictWriter(
        output, 
        fieldnames=["author", "text", "link", "image_url"],
        quoting=csv.QUOTE_ALL
    )
    
    writer.writeheader()
    for quote in scraped_data:
        writer.writerow({
            "author": quote["author"],
            "text": quote["text"],
            "link": quote["link"],
            "image_url": quote.get("image_url", "")
        })
    
    csv_content = output.getvalue()
    
    response = StreamingResponse(
        io.BytesIO(csv_content.encode('utf-8')),
        media_type="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename=quotes_{scraping_status.get('topic', 'export')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        }
    )
    
    return response

@app.get("/topics/validate/{topic}")
async def validate_topic(topic: str):
    """Valide si un sujet existe sur BrainyQuote"""
    try:
        test_scraper = BrainyQuoteScraper()
        await test_scraper.start_browser()
        
        url = test_scraper.format_topic_url(topic)
        await test_scraper.page.goto(url, timeout=10000)
        
        page_title = await test_scraper.page.title()
        exists = "page not found" not in page_title.lower() and "404" not in page_title
        
        await test_scraper.close_browser()
        
        return {
            "topic": topic,
            "exists": exists,
            "url": url,
            "page_title": page_title
        }
        
    except Exception as e:
        logger.error(f"Erreur lors de la validation du sujet '{topic}': {e}")
        return {
            "topic": topic,
            "exists": False,
            "error": str(e)
        }

@app.get("/health")
async def health_check():
    """Vérification de santé de l'API"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "scraper_running": scraping_status["is_running"]
    }

async def run_scraping_task(topic: str, max_quotes: int):
    """Tâche de scraping exécutée en arrière-plan"""
    global scraper_instance, scraping_status, scraped_data
    
    try:
        scraper_instance = BrainyQuoteScraper()
        quotes = await scraper_instance.scrape_topic(topic, max_quotes)
        
        scraped_data.extend(quotes)
        
        scraping_status.update({
            "is_running": False,
            "total_processed": len(quotes),
            "quotes_collected": len(quotes),
            "error": None
        })
        
        logger.info(f"Scraping terminé: {len(quotes)} citations collectées")
        
    except Exception as e:
        logger.error(f"Erreur durant le scraping: {e}")
        scraping_status.update({
            "is_running": False,
            "error": str(e)
        })
    
    finally:
        scraper_instance = None

@app.on_event("startup")
async def startup_event():
    """Actions à effectuer au démarrage de l'API"""
    logger.info("API BrainyQuote Scraper démarrée")

@app.on_event("shutdown")
async def shutdown_event():
    """Actions à effectuer à l'arrêt de l'API"""
    global scraper_instance
    
    if scraper_instance:
        scraper_instance.stop_scraping()
        await scraper_instance.close_browser()
    
    logger.info("API BrainyQuote Scraper arrêtée")

@app.middleware("http")
async def log_requests(request, call_next):
    start_time = datetime.now()
    
    response = await call_next(request)
    
    process_time = datetime.now() - start_time
    logger.info(
        f"{request.method} {request.url.path} - "
        f"Status: {response.status_code} - "
        f"Time: {process_time.total_seconds():.3f}s"
    )
    
    return response

if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "api:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )