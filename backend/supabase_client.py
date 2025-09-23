import os
from supabase import create_client, Client
from dotenv import load_dotenv

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
SUPABASE_BUCKET = os.getenv("SUPABASE_BUCKET", "quotes-images")

if not SUPABASE_URL or not SUPABASE_KEY:
    raise ValueError("Vérifie ton fichier .env : SUPABASE_URL et SUPABASE_KEY sont requis.")

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

def insert_quote(author: str, text: str, link: str, image_url: str = None):
    """
    Insère ou met à jour une citation dans la table 'quotes' en utilisant 'link' comme clé unique.
    """
    data = {
        "author": author,
        "text": text,
        "link": link,
        "image_url": image_url,
    }
    try:
        response = supabase.table("quotes").upsert(data, on_conflict="link").execute()
        return response
    except Exception as e:
        print(f"Erreur lors de l'insertion dans Supabase : {e}")
        return None

def upload_image(file_path: str, file_name: str) -> str:
    """
    Upload une image locale vers Supabase Storage et retourne son URL publique.
    """
    try:
        with open(file_path, "rb") as f:
            supabase.storage.from_(SUPABASE_BUCKET).upload(file_name, f)

        public_url = supabase.storage.from_(SUPABASE_BUCKET).get_public_url(file_name)
        return public_url
    except Exception as e:
        print(f"Erreur lors de l'upload de l'image : {e}")
        return None