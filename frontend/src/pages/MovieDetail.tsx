import { useParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { fetchMovie } from '../api/api'

export default function MovieDetail() {
  const { id } = useParams<{ id: string }>()

  const { data: movie, isLoading } = useQuery({
    queryKey: ['movie', id],
    queryFn: () => fetchMovie(Number(id)),
    enabled: !!id,
  })

  if (isLoading) {
    return <div className="text-white">Loading movie...</div>
  }

  if (!movie) {
    return <div className="text-white">Movie not found</div>
  }

  return (
    <div className="space-y-6">
      <div className="card">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
          {/* Poster */}
          <div>
            {movie.poster_url && (
              <img
                src={movie.poster_url}
                alt={movie.title}
                className="w-full rounded-lg shadow-lg"
              />
            )}
          </div>

          {/* Details */}
          <div className="md:col-span-2 space-y-4">
            <div>
              <h1 className="text-4xl font-bold text-white mb-2">{movie.title}</h1>
              <div className="flex items-center space-x-4 text-slate-400">
                <span>{movie.year}</span>
                {movie.rating && <span>{movie.rating}</span>}
                {movie.runtime && <span>{movie.runtime} min</span>}
              </div>
            </div>

            {/* Scores */}
            <div className="grid grid-cols-2 gap-4">
              <div className="card">
                <div className="text-center">
                  <div className="text-4xl font-bold text-primary mb-2">
                    {movie.tomatometer_score || 'N/A'}%
                  </div>
                  <div className="text-slate-400">Tomatometer</div>
                  {movie.tomatometer_count && (
                    <div className="text-slate-500 text-sm">{movie.tomatometer_count} reviews</div>
                  )}
                </div>
              </div>

              <div className="card">
                <div className="text-center">
                  <div className="text-4xl font-bold text-secondary mb-2">
                    {movie.audience_score || 'N/A'}%
                  </div>
                  <div className="text-slate-400">Audience Score</div>
                  {movie.audience_count && (
                    <div className="text-slate-500 text-sm">{movie.audience_count} ratings</div>
                  )}
                </div>
              </div>
            </div>

            {/* Synopsis */}
            {movie.synopsis && (
              <div>
                <h3 className="text-xl font-bold text-white mb-2">Synopsis</h3>
                <p className="text-slate-300 leading-relaxed">{movie.synopsis}</p>
              </div>
            )}

            {/* Additional Info */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {movie.director && (
                <div>
                  <h4 className="text-white font-semibold mb-1">Director</h4>
                  <p className="text-slate-400">{movie.director}</p>
                </div>
              )}

              {movie.genres && (
                <div>
                  <h4 className="text-white font-semibold mb-1">Genres</h4>
                  <p className="text-slate-400">
                    {movie.genres.genres?.join(', ') || 'N/A'}
                  </p>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Reviews */}
      {movie.reviews && movie.reviews.length > 0 && (
        <div className="card">
          <h3 className="text-xl font-bold text-white mb-4">Reviews</h3>
          <div className="space-y-4">
            {movie.reviews.slice(0, 5).map((review: any) => (
              <div key={review.id} className="p-4 bg-slate-700/50 rounded-lg">
                <div className="flex items-center justify-between mb-2">
                  <div className="text-white font-medium">{review.author || 'Anonymous'}</div>
                  {review.sentiment_label && (
                    <span className={`px-2 py-1 rounded text-xs ${
                      review.sentiment_label === 'POSITIVE' ? 'bg-secondary' : 'bg-primary'
                    }`}>
                      {review.sentiment_label}
                    </span>
                  )}
                </div>
                <p className="text-slate-300">{review.content}</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
