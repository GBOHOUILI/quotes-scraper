<script setup lang="ts">
import '../assets/css/quotes.css'
import { ref, computed } from 'vue'

interface Quote {
  author: string
  text: string
  link: string
  image_url: string | null
}

interface QuotesResponse {
  quotes: Quote[]
  total: number
  limit: number
  offset: number
  has_more: boolean
}

const apiBase = 'http://localhost:8000'
const quotesData = ref<QuotesResponse>({
  quotes: [],
  total: 0,
  limit: 12,
  offset: 0,
  has_more: false
})
const error = ref<string | null>(null)
const loading = ref<boolean>(false)
const currentPage = ref<number>(1)
const searchTerm = ref<string>('')

// Computed pour le filtrage des citations
const filteredQuotes = computed(() => {
  if (!searchTerm.value.trim()) {
    return quotesData.value.quotes
  }
  return quotesData.value.quotes.filter(quote => 
    quote.author.toLowerCase().includes(searchTerm.value.toLowerCase()) ||
    quote.text.toLowerCase().includes(searchTerm.value.toLowerCase())
  )
})

const totalPages = computed(() => 
  Math.ceil(quotesData.value.total / quotesData.value.limit) || 1
)

const fetchQuotes = async (offset: number = 0) => {
  loading.value = true
  try {
    error.value = null
    const response = await $fetch<QuotesResponse>(
      `${apiBase}/scraper/quotes?limit=${quotesData.value.limit}&offset=${offset}`
    )
    quotesData.value = response
    currentPage.value = Math.floor(offset / quotesData.value.limit) + 1
  } catch (e) {
    error.value = (e as Error).message
  } finally {
    loading.value = false
  }
}

const goToPage = (direction: 'prev' | 'next') => {
  const newOffset =
    direction === 'next'
      ? quotesData.value.offset + quotesData.value.limit
      : quotesData.value.offset - quotesData.value.limit
  if (newOffset >= 0 && (direction === 'prev' || quotesData.value.has_more)) {
    fetchQuotes(newOffset)
  }
}

const copyToClipboard = async (quote: Quote) => {
  try {
    const text = `"${quote.text}" - ${quote.author}`
    await navigator.clipboard.writeText(text)
    // Feedback visuel simple
    console.log('Citation copiée')
  } catch (err) {
    console.error('Erreur lors de la copie:', err)
  }
}

// Charger les citations au montage
fetchQuotes()
</script>

<template>
  <div class="page-wrapper">
    <div class="container">
      <!-- Header -->
      <header class="header">
        <nuxt-link to="/" class="back-btn">
          <i class="fas fa-arrow-left"></i>
          Retour à l'accueil
        </nuxt-link>
        <h1 class="title">Collection de Citations</h1>
        <p class="subtitle">{{ quotesData.total }} citation{{ quotesData.total > 1 ? 's' : '' }} collectée{{ quotesData.total > 1 ? 's' : '' }}</p>
      </header>

      <!-- Barre de recherche -->
      <div class="search-section">
        <div class="input-wrapper">
          <i class="fas fa-search input-icon"></i>
          <input 
            v-model="searchTerm" 
            type="text" 
            placeholder="Rechercher par auteur ou contenu..."
            class="search-input"
          />
        </div>
      </div>

      <!-- Loading -->
      <div v-if="loading" class="loading-section">
        <div class="loading-spinner"></div>
        <p>Chargement des citations...</p>
      </div>

      <!-- Citations Grid -->
      <div v-else-if="filteredQuotes.length > 0" class="quotes-section">
        <div class="quotes-grid">
          <div 
            v-for="(quote, index) in filteredQuotes" 
            :key="index" 
            class="quote-card"
          >
            <!-- Image si disponible -->
            <div v-if="quote.image_url" class="quote-image-container">
              <img 
                :src="quote.image_url" 
                :alt="`Citation de ${quote.author}`"
                class="quote-image"
                loading="lazy"
              />
            </div>

            <!-- Citation -->
            <div class="quote-content">
              <div class="quote-text">
                <i class="fas fa-quote-left quote-icon"></i>
                <p>{{ quote.text }}</p>
              </div>

              <!-- Auteur -->
              <div class="quote-author">
                <strong>{{ quote.author }}</strong>
              </div>

              <!-- Actions -->
              <div class="quote-actions">
                <button 
                  @click="copyToClipboard(quote)"
                  class="action-btn"
                  title="Copier la citation"
                >
                  <i class="fas fa-copy"></i>
                </button>
                
                <a 
                  :href="quote.link" 
                  target="_blank" 
                  rel="noopener noreferrer"
                  class="action-btn"
                  title="Voir sur BrainyQuote"
                >
                  <i class="fas fa-external-link-alt"></i>
                </a>
              </div>
            </div>
          </div>
        </div>

        <!-- Pagination -->
        <div class="pagination-section">
          <div class="pagination">
            <button
              :disabled="currentPage === 1 || loading"
              @click="goToPage('prev')"
              class="btn pagination-btn"
            >
              <i class="fas fa-chevron-left"></i>
              Précédent
            </button>

            <span class="page-info">
              Page {{ currentPage }} sur {{ totalPages }}
            </span>

            <button
              :disabled="!quotesData.has_more || loading"
              @click="goToPage('next')"
              class="btn pagination-btn"
            >
              Suivant
              <i class="fas fa-chevron-right"></i>
            </button>
          </div>
        </div>
      </div>

      <!-- État vide -->
      <div v-else-if="!loading && quotesData.quotes.length === 0" class="empty-state">
        <div class="empty-content">
          <h3>Aucune citation disponible</h3>
          <p>Lancez un scraping depuis la page d'accueil pour collecter des citations.</p>
          <nuxt-link to="/" class="btn btn-primary">
            <i class="fas fa-plus"></i>
            Démarrer un scraping
          </nuxt-link>
        </div>
      </div>

      <!-- Résultats de recherche vides -->
      <div v-else-if="!loading && searchTerm && filteredQuotes.length === 0" class="empty-state">
        <div class="empty-content">
          <h3>Aucun résultat trouvé</h3>
          <p>Essayez avec d'autres mots-clés.</p>
          <button @click="searchTerm = ''" class="btn btn-secondary">
            Effacer la recherche
          </button>
        </div>
      </div>

      <!-- Message d'erreur -->
      <div v-if="error" class="alert alert-error">
        <i class="fas fa-exclamation-triangle"></i>
        {{ error }}
      </div>
    </div>
  </div>
</template>

<style scoped>

</style>