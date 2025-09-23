# BrainyQuote Scraper

**BrainyQuote Scraper** est une application web permettant de collecter, sauvegarder, afficher et exporter des citations inspirantes depuis BrainyQuote. L'interface utilisateur, développée avec Nuxt.js, offre une expérience fluide pour lancer et gérer des sessions de scraping, visualiser les citations avec pagination, et les télécharger aux formats JSON ou CSV. Les données sont stockées dans une base Supabase, et les images associées sont sauvegardées dans un bucket public.

## Fonctionnalités

- **Scraping de citations** : Collecte des citations sur un sujet donné (ex. "Motivational", "Success") avec un maximum configurable (1 à 500).
- **Gestion en temps réel** : Lancez, arrêtez et suivez l'état du scraping via une interface intuitive.
- **Affichage des citations** : Visualisez les citations avec leurs auteurs, liens et images (si disponibles) dans une grille responsive avec pagination.
- **Exportation** : Téléchargez les citations aux formats JSON ou CSV.
- **Stockage** : Sauvegarde des citations dans une base de données Supabase et des images dans un bucket public.
- **Design moderne** : Interface minimaliste avec une palette verte (#22C55E, #15803D, #DCFCE7, #86EFAC), optimisée pour desktop et mobile.

## Pré-requis

- **Node.js** : v18.x ou supérieur (pour le frontend Nuxt.js).
- **Python** : v3.10 ou supérieur (pour le backend FastAPI).
- **Supabase** : Compte Supabase avec une table `quotes` et un bucket `quotes-images` configurés.
- **Navigateur moderne** : Chrome, Firefox, ou Edge pour l'interface utilisateur.
- **Tree** : Pour générer l'arborescence du projet (optionnel, voir section Structure du projet).

## Installation

### 1. Cloner le dépôt
```bash
git clone https://github.com/GBOHOUILI/quotes-scraper.git
cd quotes-scraper
```

### 2. Configurer le backend

1. **Naviguer dans le dossier backend** :
   ```bash
   cd backend
   ```

2. **Créer un environnement virtuel** :
   ```bash
   python -m venv venv
   source venv/bin/activate  # Linux/Mac
   venv\Scripts\activate     # Windows
   ```

3. **Installer les dépendances** :
   ```bash
   pip install -r requirements.txt
   ```

   Exemple de `requirements.txt` :
   ```
   fastapi==0.115.0
   uvicorn==0.30.6
   supabase==2.7.4
   playwright==1.47.0
   python-dotenv==1.0.1
   ```

4. **Configurer les variables d'environnement** :
   Créez un fichier `.env` dans `backend/` :
   ```
   SUPABASE_URL=votre_url_supabase
   SUPABASE_KEY=votre_clé_supabase
   ```
   - `SUPABASE_URL` et `SUPABASE_KEY` sont disponibles dans le tableau de bord Supabase (Settings > API).

5. **Configurer Supabase** :
   - Créez une table `quotes` avec les colonnes :
     ```sql
     CREATE TABLE quotes (
       id UUID PRIMARY KEY,
       author TEXT,
       text TEXT NOT NULL,
       link TEXT UNIQUE,
       image_url TEXT
     );
     ```
   - Créez un bucket public `quotes-images` dans Supabase.

6. **Lancer le backend** :
   ```bash
   uvicorn api:app --host 0.0.0.0 --port 8000
   ```

### 3. Configurer le frontend

1. **Naviguer dans le dossier frontend** :
   ```bash
   cd frontend
   ```

2. **Installer les dépendances** :
   ```bash
   npm install
   ```
   Assurez-vous que `@fortawesome/fontawesome-free` est inclus :
   ```bash
   npm install @fortawesome/fontawesome-free
   ```

3. **Configurer Nuxt** :
   Ajoutez Font Awesome dans `nuxt.config.ts` :
   ```ts
   export default defineNuxtConfig({
     css: ['@fortawesome/fontawesome-free/css/all.min.css']
   })
   ```

4. **Lancer le frontend** :
   ```bash
   npm run dev
   ```
   L'interface sera accessible à `http://localhost:3000`.

## Structure du projet

L'arborescence suivante inclut uniquement les fichiers suivis par Git, générée avec la commande :
```bash
git ls-files | tree --fromfile .
```

```
scraper-project
├── .gitignore
├── backend
│   ├── .gitignore
│   ├── api.py
│   ├── requirements.txt
│   ├── scraper.py
│   ├── supabase_client.py
│   ├── test.jpg
│   ├── test_scraper_playwright.py
│   └── test_supabase.py
├── frontend
│   ├── app
│   │   ├── assets
│   │   │   └── css
│   │   │       ├── index.css
│   │   │       ├── quotes.css
│   │   │       └── quotes.test.css
│   │   └── pages
│   │       ├── index1.vue
│   │       ├── index.vue
│   │       ├── quotes.test.vue
│   │       └── quotes.vue
│   ├── nuxt.config.ts
│   ├── package.json
│   ├── package-lock.json
│   ├── public
│   │   ├── favicon.ico
│   │   └── robots.txt
│   ├── README.md
│   └── tsconfig.json
```

**Descriptions** :

- **backend/** : Serveur FastAPI et logique de scraping.
  - `api.py` : Point d'entrée de l'API FastAPI.
  - `scraper.py` : Logique de scraping avec Playwright.
  - `supabase_client.py` : Connexion et requêtes Supabase.
  - `test_scraper_playwright.py`, `test_supabase.py` : Tests unitaires pour le scraping et Supabase.
  - `test.jpg` : Image de test (à confirmer si utilisée dans le projet).
  - `requirements.txt` : Dépendances Python.

- **frontend/** : Application Nuxt.js.
  - `app/assets/css/` : Fichiers CSS pour les styles (`index.css`, `quotes.css`, `quotes.test.css` pour tests).
  - `app/pages/` : Pages Nuxt (`index.vue` pour la page principale, `quotes.vue` pour l'affichage des citations, `index1.vue` et `quotes.test.vue` pour tests ou versions alternatives).
  - `nuxt.config.ts` : Configuration Nuxt.js.
  - `package.json`, `package-lock.json` : Dépendances npm.
  - `public/` : Fichiers statiques (`favicon.ico`, `robots.txt`).
  - `tsconfig.json` : Configuration TypeScript.

- **.gitignore** : Ignore les fichiers non suivis comme `.env`, `node_modules`, `venv`.

**Note** : Pour régénérer l'arborescence, installez `tree` :
- Linux : `sudo apt-get install tree`
- macOS : `brew install tree`
- Windows : `choco install tree`

## Utilisation

1. **Accéder à l'interface** :
   - Ouvre `http://localhost:3000` dans un navigateur.

2. **Lancer un scraping** :
   - Saisis un sujet (ex. "Motivational").
   - Indique le nombre maximum de citations (1-500).
   - Clique sur **Lancer**.

3. **Suivre le scraping** :
   - Observe l'état en temps réel (sujet, citations collectées, traitées).
   - Une barre de progression indique l'avancement.

4. **Arrêter le scraping** :
   - Clique sur **Arrêter** si nécessaire.

5. **Afficher les citations** :
   - Clique sur **Voir les citations** pour naviguer vers `/quotes`.
   - Parcourt les citations avec pagination.

6. **Télécharger les données** :
   - Une fois le scraping terminé, clique sur **JSON** ou **CSV** pour télécharger.

## Endpoints API

| Endpoint                     | Méthode | Description                                   | Paramètres                     |
|------------------------------|---------|-----------------------------------------------|--------------------------------|
| `/scraper/start`            | POST    | Lance un scraping                             | `topic`, `max_quotes` (JSON)   |
| `/scraper/stop`             | POST    | Arrête le scraping                            | Aucun                          |
| `/scraper/status`           | GET     | Récupère l'état du scraping                   | Aucun                          |
| `/scraper/quotes`           | GET     | Récupère les citations avec pagination        | `limit`, `offset` (query)      |
| `/scraper/export/{format}`  | GET     | Télécharge les citations (json/csv)           | `format` (json ou csv)         |

**Exemple de requête** :
```bash
curl -X POST "http://localhost:8000/scraper/start" \
  -H "Content-Type: application/json" \
  -d '{"topic": "motivational", "max_quotes": 10}'
```

## Design

- **Palette** : Vert moderne (#22C55E, #15803D, #DCFCE7, #86EFAC) avec fond blanc cassé (#F5F5F5).
- **Police** : Inter (Google Fonts) pour une lisibilité optimale.
- **Icônes** : Font Awesome pour les boutons et champs (ex. `fa-play`, `fa-stop`, `fa-file-download`).
- **Responsive** : Interface adaptée aux écrans mobiles (boutons empilés, polices réduites).

## Débogage

- **Logs backend** : Vérifie `scraper.log` dans `backend/`.
- **Logs frontend** : Ouvre les DevTools (F12) > Console pour les erreurs JavaScript.
- **Téléchargements** :
  - Si les fichiers JSON/CSV n'apparaissent pas, vérifie les logs dans la console (`downloadFile`).
  - Teste avec cURL :
    ```bash
    curl -X GET "http://localhost:8000/scraper/export/json" -o "quotes.json"
    ```
- **Supabase** :
  - Vérifie la table `quotes` et le bucket `quotes-images`.
  - Assure-toi que le bucket est public pour les images.
- **Tests** :
  - Exécute les tests unitaires :
    ```bash
    cd backend
    python -m unittest test_scraper_playwright.py test_supabase.py
    ```

## Problèmes connus

- Les téléchargements peuvent être bloqués par des extensions (ex. AdBlock). Désactive-les pour tester.
- Les images ne s'affichent pas si le bucket Supabase n'est pas public.
- Le scraping peut échouer si BrainyQuote change sa structure HTML (vérifie avec Playwright).
- Les fichiers `index1.vue`, `quotes.test.vue`, `quotes.test.css`, et `test.jpg` sont des fichiers de test.

## Contribution

1. Fork le dépôt.
2. Crée une branche (`git checkout -b feature/nouvelle-fonction`).
3. Commit tes changements (`git commit -m "Ajout de..."`).
4. Push vers la branche (`git push origin feature/nouvelle-fonction`).
5. Ouvre une Pull Request.

## Contact

Pour toute question, contactez eldomoreogbohouili@gmail.com / +229 01 63 77 65 05
