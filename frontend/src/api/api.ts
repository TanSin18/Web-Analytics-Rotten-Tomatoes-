import axios from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_URL || '/api/v1'

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Movies
export const fetchMovies = async (params: any) => {
  const response = await api.get('/movies/', { params })
  return response.data
}

export const fetchMovie = async (id: number) => {
  const response = await api.get(`/movies/${id}`)
  return response.data
}

export const fetchTopMovies = async (metric: string, limit: number) => {
  const response = await api.get('/movies/top/rated', {
    params: { metric, limit },
  })
  return response.data
}

// Analytics
export const fetchStatistics = async () => {
  const response = await api.get('/analytics/statistics')
  return response.data
}

export const fetchTrends = async (days: number) => {
  const response = await api.get('/analytics/trends', {
    params: { days },
  })
  return response.data
}

// Scraping
export const scrapeMovie = async (movieSlug: string) => {
  const response = await api.post(`/scraping/movie/${movieSlug}`)
  return response.data
}

export const searchMovies = async (query: string, limit: number) => {
  const response = await api.post(`/scraping/search/${query}`, null, {
    params: { limit },
  })
  return response.data
}

export const fetchScrapingJobs = async () => {
  const response = await api.get('/scraping/jobs', {
    params: { limit: 20 },
  })
  return response.data
}

// ML
export const analyzeSentiment = async (text: string) => {
  const response = await api.post('/ml/sentiment/analyze', { text })
  return response.data
}

export const predictRating = async (movieId: number) => {
  const response = await api.post('/ml/predict/rating', { movie_id: movieId })
  return response.data
}

export default api
