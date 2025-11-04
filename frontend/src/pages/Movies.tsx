import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { Search } from 'lucide-react'
import { fetchMovies } from '../api/api'

export default function Movies() {
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(0)
  const limit = 20

  const { data: movies, isLoading } = useQuery({
    queryKey: ['movies', page, search],
    queryFn: () => fetchMovies({ skip: page * limit, limit, title: search }),
  })

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-3xl font-bold text-white">Movies</h2>
      </div>

      {/* Search */}
      <div className="relative">
        <Search className="absolute left-4 top-1/2 transform -translate-y-1/2 text-slate-400" size={20} />
        <input
          type="text"
          placeholder="Search movies..."
          className="input w-full pl-12"
          value={search}
          onChange={(e) => {
            setSearch(e.target.value)
            setPage(0)
          }}
        />
      </div>

      {/* Movies Grid */}
      {isLoading ? (
        <div className="text-white">Loading movies...</div>
      ) : (
        <>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6">
            {movies?.map((movie: any) => (
              <Link
                key={movie.id}
                to={`/movies/${movie.id}`}
                className="card hover:scale-105 transition-transform cursor-pointer"
              >
                {movie.poster_url && (
                  <img
                    src={movie.poster_url}
                    alt={movie.title}
                    className="w-full h-64 object-cover rounded-lg mb-4"
                  />
                )}
                <h3 className="text-white font-bold text-lg mb-2">{movie.title}</h3>
                <p className="text-slate-400 text-sm mb-3">{movie.year}</p>

                <div className="flex items-center justify-between">
                  <div>
                    <div className="text-primary font-bold">{movie.tomatometer_score}%</div>
                    <div className="text-slate-400 text-xs">Tomatometer</div>
                  </div>
                  <div>
                    <div className="text-secondary font-bold">{movie.audience_score}%</div>
                    <div className="text-slate-400 text-xs">Audience</div>
                  </div>
                </div>
              </Link>
            ))}
          </div>

          {/* Pagination */}
          <div className="flex justify-center space-x-4">
            <button
              onClick={() => setPage(Math.max(0, page - 1))}
              disabled={page === 0}
              className="btn btn-primary disabled:opacity-50 disabled:cursor-not-allowed"
            >
              Previous
            </button>
            <span className="text-white py-2">Page {page + 1}</span>
            <button
              onClick={() => setPage(page + 1)}
              disabled={!movies || movies.length < limit}
              className="btn btn-primary disabled:opacity-50 disabled:cursor-not-allowed"
            >
              Next
            </button>
          </div>
        </>
      )}
    </div>
  )
}
