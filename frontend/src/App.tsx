import { Routes, Route } from 'react-router-dom'
import Layout from './components/Layout'
import Dashboard from './pages/Dashboard'
import Movies from './pages/Movies'
import MovieDetail from './pages/MovieDetail'
import Analytics from './pages/Analytics'
import Scraper from './pages/Scraper'

function App() {
  return (
    <Routes>
      <Route path="/" element={<Layout />}>
        <Route index element={<Dashboard />} />
        <Route path="movies" element={<Movies />} />
        <Route path="movies/:id" element={<MovieDetail />} />
        <Route path="analytics" element={<Analytics />} />
        <Route path="scraper" element={<Scraper />} />
      </Route>
    </Routes>
  )
}

export default App
