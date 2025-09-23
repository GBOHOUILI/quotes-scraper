<script setup lang="ts">
import '../assets/css/index.css'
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
  <div class="page-wrapper">
    <!-- Background décor -->
    <div class="bg-decoration">
      <div class="quote-bg quote-1">"</div>
      <div class="quote-bg quote-2">"</div>
      <div class="floating-shape shape-1"></div>
      <div class="floating-shape shape-2"></div>
      <div class="floating-shape shape-3"></div>
    </div>

    <div class="container">
      <!-- Header -->
      <header class="header">
        <div class="logo">
          <div class="logo-icon">
            <i class="fas fa-quote-left"></i>
          </div>
          <h1 class="title">BrainyQuote Scraper</h1>
        </div>
        <p class="subtitle">Collectez vos citations inspirantes en quelques clics</p>
      </header>

      <!-- Formulaire principal -->
      <div class="main-card">
        <form @submit.prevent="startScraping" class="form">
          <div class="form-header">
            <h2>Configuration du Scraping</h2>
          </div>
          
          <div class="form-content">
            <div class="input-group">
              <label for="topic">Sujet de recherche</label>
              <div class="input-wrapper">
                <i class="fas fa-search input-icon"></i>
                <input 
                  id="topic"
                  v-model="topic" 
                  type="text" 
                  placeholder="Motivational, Success, Love..." 
                  required 
                />
              </div>
            </div>

            <div class="input-group">
              <label for="maxQuotes">Nombre maximum de citations</label>
              <div class="input-wrapper">
                <input 
                  id="maxQuotes"
                  v-model.number="maxQuotes" 
                  type="number" 
                  placeholder="50" 
                  min="1" 
                  max="500" 
                  required 
                />
              </div>
            </div>

            <div class="action-buttons">
              <button 
                type="submit" 
                :disabled="status.is_running" 
                class="btn btn-primary"
                :class="{ 'loading': status.is_running }"
              >
                <i class="fas fa-play" v-if="!status.is_running"></i>
                <i class="fas fa-spinner fa-spin" v-else></i>
                {{ status.is_running ? 'Scraping en cours...' : 'Lancer le Scraping' }}
              </button>

              <button 
                v-if="status.is_running" 
                @click="stopScraping" 
                type="button"
                class="btn btn-stop"
              >
                <i class="fas fa-stop"></i>
                Arrêter
              </button>
            </div>
          </div>
        </form>
      </div>

      <!-- Status Card -->
      <div v-if="status.is_running || status.quotes_collected > 0" class="status-section">
        <div class="status-card">
          <div class="status-header">
            <h3>État du Scraping</h3>
            <div class="status-indicator" :class="{ 'active': status.is_running }">
              <div class="pulse" v-if="status.is_running"></div>
              {{ status.is_running ? 'En cours' : 'Terminé' }}
            </div>
          </div>

          <div class="status-grid">
            <div class="status-item">
              <div class="status-icon">
                <i class="fas fa-bullseye"></i>
              </div>
              <div class="status-info">
                <span class="label">Sujet</span>
                <span class="value">{{ status.topic || 'N/A' }}</span>
              </div>
            </div>

            <div class="status-item">
              <div class="status-icon">
                <i class="fas fa-cog"></i>
              </div>
              <div class="status-info">
                <span class="label">Traités</span>
                <span class="value">{{ status.total_processed }}</span>
              </div>
            </div>

            <div class="status-item">
              <div class="status-icon">
                <i class="fas fa-check-circle"></i>
              </div>
              <div class="status-info">
                <span class="label">Collectés</span>
                <span class="value">{{ status.quotes_collected }}</span>
              </div>
            </div>
          </div>

          <div v-if="status.is_running" class="progress-section">
            <div class="progress-info">
              <span>Progression</span>
              <span>{{ Math.round((status.quotes_collected / maxQuotes) * 100) }}%</span>
            </div>
            <div class="progress-bar">
              <div 
                class="progress-fill"
                :style="{ width: (status.quotes_collected / maxQuotes) * 100 + '%' }"
              ></div>
            </div>
          </div>

          <div v-if="!status.is_running && status.quotes_collected > 0" class="download-section">
            <h4>Télécharger les données</h4>
            <div class="download-buttons">
              <button 
                @click="downloadFile('json')" 
                :disabled="status.quotes_collected === 0" 
                class="btn btn-download"
              >
                <i class="fas fa-file-code"></i>
                Format JSON
              </button>
              <button 
                @click="downloadFile('csv')" 
                :disabled="status.quotes_collected === 0" 
                class="btn btn-download"
              >
                <i class="fas fa-file-csv"></i>
                Format CSV
              </button>
            </div>
          </div>
        </div>
      </div>

      <!-- Navigation -->
      <div class="navigation">
        <nuxt-link to="/quotes" class="nav-link">
          <i class="fas fa-list"></i>
          Voir les citations collectées
        </nuxt-link>
      </div>

      <!-- Messages -->
      <div v-if="status.error" class="alert alert-error">
        <i class="fas fa-exclamation-triangle"></i>
        {{ status.error }}
      </div>

      <div v-if="successMessage" class="alert alert-success">
        <i class="fas fa-check-circle"></i>
        {{ successMessage }}
      </div>
    </div>
  </div>
</template>
