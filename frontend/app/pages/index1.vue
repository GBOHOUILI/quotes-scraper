<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue'

interface ScrapingStatus {
  is_running: boolean
  topic: string | null
  total_processed: number
  quotes_collected: number
  start_time: string | null
  error: string | null
}

const apiBase = 'http://localhost:8000'
const topic = ref<string>('')
const maxQuotes = ref<number>(50)
const status = ref<ScrapingStatus>({
  is_running: false,
  topic: null,
  total_processed: 0,
  quotes_collected: 0,
  start_time: null,
  error: null
})
const successMessage = ref<string | null>(null)
let pollInterval: NodeJS.Timeout | null = null

const startScraping = async () => {
  if (!topic.value.trim()) {
    status.value.error = 'Le sujet ne peut pas être vide'
    return
  }
  if (maxQuotes.value <= 0 || maxQuotes.value > 500) {
    status.value.error = 'Le nombre maximum de citations doit être entre 1 et 500'
    return
  }
  try {
    status.value.error = null
    const response = await $fetch(`${apiBase}/scraper/start`, {
      method: 'POST',
      body: { topic: topic.value.trim(), max_quotes: maxQuotes.value }
    })
    successMessage.value = 'Scraping démarré avec succès !'
    setTimeout(() => (successMessage.value = null), 3000)
    startPolling()
  } catch (e) {
    status.value.error = (e as Error).message
  }
}

const stopScraping = async () => {
  try {
    status.value.error = null
    await $fetch(`${apiBase}/scraper/stop`, { method: 'POST' })
    successMessage.value = 'Scraping arrêté.'
    setTimeout(() => (successMessage.value = null), 3000)
  } catch (e) {
    status.value.error = (e as Error).message
  }
}

const getStatus = async () => {
  try {
    const data = await $fetch<ScrapingStatus>(`${apiBase}/scraper/status`)
    status.value = data
    if (!status.value.is_running && pollInterval) {
      clearInterval(pollInterval)
      pollInterval = null
    }
  } catch (e) {
    status.value.error = (e as Error).message
  }
}

const startPolling = () => {
  if (pollInterval) return
  pollInterval = setInterval(getStatus, 2000)
  getStatus()
}

const downloadFile = async (format: 'json' | 'csv') => {
  try {
    status.value.error = null
    console.log(`Tentative de téléchargement du fichier ${format}`)
    const response = await fetch(`${apiBase}/scraper/export/${format}`)
    if (!response.ok) {
      throw new Error(`Erreur HTTP ${response.status}: ${await response.text()}`)
    }
    const blob = await response.blob()
    console.log(`Blob reçu, taille: ${blob.size} octets, type: ${blob.type}`)
    const url = window.URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `quotes_${status.value.topic || 'export'}_${new Date().toISOString().split('T')[0]}.${format}`
    console.log(`URL du fichier: ${url}, nom: ${a.download}`)
    document.body.appendChild(a)
    a.click()
    console.log('Clic sur le lien déclenché')
    setTimeout(() => {
      a.remove()
      window.URL.revokeObjectURL(url)
      console.log('Lien supprimé et URL révoquée')
    }, 100)
    successMessage.value = `Fichier ${format.toUpperCase()} téléchargé avec succès !`
    setTimeout(() => (successMessage.value = null), 3000)
  } catch (e) {
    console.error('Erreur dans downloadFile:', e)
    status.value.error = `Erreur: ${(e as Error).message}`
  }
}

onMounted(() => {
  getStatus()
  if (status.value.is_running) startPolling()
})

onUnmounted(() => {
  if (pollInterval) clearInterval(pollInterval)
})
</script>

<template>
  <div class="container">
    <h1>BrainyQuote Scraper</h1>
    <form @submit.prevent="startScraping" class="form">
      <div class="input-group">
        <input v-model="topic" type="text" placeholder="Saisir le sujet (ex. Motivational)" required />
      </div>
      <div class="input-group">
        <input v-model.number="maxQuotes" type="number" placeholder="Max citations (1-500)" min="1" max="500" required />
      </div>
      <button type="submit" :disabled="status.is_running" class="btn btn-primary">
        <i class="fas fa-play"></i> Lancer
      </button>
    </form>
    <button v-if="status.is_running" @click="stopScraping" class="btn btn-stop">
      <i class="fas fa-stop"></i> Arrêter
    </button>
    <div v-if="status.is_running || status.quotes_collected > 0" class="status-card">
      <p>État: <span>{{ status.is_running ? 'En cours' : 'Terminé' }}</span></p>
      <p>Sujet: <span>{{ status.topic || 'N/A' }}</span></p>
      <p>Traités: <span>{{ status.total_processed }}</span></p>
      <p>Collectés: <span>{{ status.quotes_collected }}</span></p>
      <div v-if="status.is_running" class="progress-bar">
        <div
          class="progress"
          :style="{ width: (status.quotes_collected / maxQuotes.value) * 100 + '%' }"
        ></div>
      </div>
      <div class="download-buttons">
        <button @click="downloadFile('json')" :disabled="status.quotes_collected === 0 || status.is_running" class="btn btn-secondary">
          <i class="fas fa-file-download"></i> Télécharger JSON
        </button>
        <button @click="downloadFile('csv')" :disabled="status.quotes_collected === 0 || status.is_running" class="btn btn-secondary">
          <i class="fas fa-file-download"></i> Télécharger CSV
        </button>
      </div>
    </div>
    <div class="navigation">
      <nuxt-link to="/quotes" class="link"><i class="fas fa-quote-left"></i> Voir les citations</nuxt-link>
    </div>
    <p v-if="status.error" class="error">{{ status.error }}</p>
    <p v-if="successMessage" class="success">{{ successMessage }}</p>
  </div>
</template>

<style scoped>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap');

.container {
  max-width: 600px;
  margin: 0 auto;
  padding: 30px;
  background-color: #F5F5F5; /* Fond gris clair */
  border-radius: 8px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
  font-family: 'Inter', sans-serif;
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  align-items: center;
}

h1 {
  color: #2E7D32; /* Vert foncé */
  font-size: 2rem;
  font-weight: 700;
  margin-bottom: 30px;
}

.form {
  display: grid;
  gap: 15px;
  width: 100%;
}

.input-group {
  position: relative;
}

input {
  padding: 12px;
  border: 2px solid #4CAF50; /* Vert principal */
  border-radius: 6px;
  font-size: 1rem;
  width: 100%;
  transition: border-color 0.3s, box-shadow 0.3s;
}

input:focus {
  outline: none;
  border-color: #2E7D32;
  box-shadow: 0 0 8px rgba(46, 125, 50, 0.3);
}

.btn {
  padding: 12px 20px;
  border: none;
  border-radius: 6px;
  font-size: 1rem;
  font-weight: 600;
  cursor: pointer;
  transition: transform 0.2s, background-color 0.3s;
  display: flex;
  align-items: center;
  gap: 8px;
}

.btn:hover:not(:disabled) {
  transform: translateY(-2px);
}

.btn:disabled {
  background-color: #A5D6A7; /* Vert clair */
  cursor: not-allowed;
}

.btn-primary {
  background-color: #4CAF50;
  color: white;
}

.btn-primary:hover:not(:disabled) {
  background-color: #2E7D32;
}

.btn-stop {
  background-color: #D32F2F; /* Rouge */
}

.btn-stop:hover:not(:disabled) {
  background-color: #B71C1C;
}

.btn-secondary {
  background-color: #388E3C; /* Vert légèrement plus foncé */
}

.btn-secondary:hover:not(:disabled) {
  background-color: #2E7D32;
}

.status-card {
  margin-top: 25px;
  padding: 20px;
  border: 2px solid #4CAF50;
  border-radius: 8px;
  background-color: #E8F5E9; /* Vert très clair */
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  width: 100%;
}

.status-card p {
  margin: 8px 0;
  color: #1B5E20; /* Vert foncé */
  font-size: 1rem;
}

.status-card span {
  font-weight: 600;
}

.progress-bar {
  margin: 15px 0;
  background-color: #A5D6A7;
  border-radius: 4px;
  height: 8px;
  overflow: hidden;
}

.progress {
  background-color: #4CAF50;
  height: 100%;
  transition: width 0.3s ease-in-out;
}

.download-buttons {
  margin-top: 15px;
  display: flex;
  gap: 15px;
  justify-content: center;
}

.navigation {
  margin-top: 20px;
}

.link {
  color: #4CAF50;
  text-decoration: none;
  font-size: 1.1rem;
  font-weight: 600;
  display: flex;
  align-items: center;
  gap: 8px;
}

.link:hover {
  color: #2E7D32;
  text-decoration: underline;
}

.error, .success {
  margin-top: 20px;
  font-size: 1rem;
  font-weight: 600;
  padding: 10px;
  border-radius: 4px;
}

.error {
  color: #D32F2F;
  background-color: #FFEBEE;
}

.success {
  color: #2E7D32;
  background-color: #E8F5E9;
}

@media (max-width: 600px) {
  .container {
    padding: 20px;
  }
  h1 {
    font-size: 1.6rem;
  }
  input, .btn, .link {
    font-size: 0.95rem;
  }
  .status-card {
    padding: 15px;
  }
}
</style>