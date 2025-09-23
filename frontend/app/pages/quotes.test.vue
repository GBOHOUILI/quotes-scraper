<script setup lang="ts">
import '../assets/css/quotes.test.css'
import { ref } from 'vue'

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
  limit: 10,
  offset: 0,
  has_more: false
})
const error = ref<string | null>(null)
const currentPage = ref<number>(1)

const fetchQuotes = async (offset: number = 0) => {
  try {
    error.value = null
    const response = await $fetch<QuotesResponse>(
      `${apiBase}/scraper/quotes?limit=${quotesData.value.limit}&offset=${offset}`
    )
    quotesData.value = response
    currentPage.value = Math.floor(offset / quotesData.value.limit) + 1
  } catch (e) {
    error.value = (e as Error).message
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

fetchQuotes()
</script>

<template>
  <div class="container">
    <h1>Liste des Citations</h1>
    <nuxt-link to="/" class="link"><i class="fas fa-home"></i> Retour à l'accueil</nuxt-link>
    <div v-if="quotesData.quotes.length > 0" class="quotes-container">
      <div class="quotes-grid">
        <div v-for="(quote, index) in quotesData.quotes" :key="index" class="quote-card">
          <p><strong>Auteur:</strong> {{ quote.author }}</p>
          <p><strong>Citation:</strong> {{ quote.text }}</p>
          <p><strong>Lien:</strong> <a :href="quote.link" target="_blank" class="link">Voir</a></p>
          <p>
            <strong>Image:</strong>
            <img
              v-if="quote.image_url"
              :src="quote.image_url"
              alt="Citation image"
              class="quote-image"
            />
            <span v-else>Aucune</span>
          </p>
        </div>
      </div>
      <div class="pagination">
        <button
          :disabled="currentPage === 1"
          @click="goToPage('prev')"
          class="btn pagination-button"
        >
          <i class="fas fa-chevron-left"></i> Précédent
        </button>
        <span>Page {{ currentPage }} / {{ Math.ceil(quotesData.total / quotesData.limit) || 1 }}</span>
        <button
          :disabled="!quotesData.has_more"
          @click="goToPage('next')"
          class="btn pagination-button"
        >
          Suivant <i class="fas fa-chevron-right"></i>
        </button>
      </div>
    </div>
    <p v-else-if="!error" class="no-quotes">Aucune citation disponible. Lancez un scraping depuis l'accueil.</p>
    <p v-if="error" class="error">Erreur: {{ error }}</p>
  </div>
</template>

<style scoped>

</style>