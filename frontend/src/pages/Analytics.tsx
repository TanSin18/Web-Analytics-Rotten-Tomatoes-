import { useQuery } from '@tanstack/react-query'
import { fetchTrends } from '../api/api'
import { TrendingUp, TrendingDown } from 'lucide-react'

export default function Analytics() {
  const { data: trends, isLoading } = useQuery({
    queryKey: ['trends'],
    queryFn: () => fetchTrends(30),
  })

  if (isLoading) {
    return <div className="text-white">Loading analytics...</div>
  }

  return (
    <div className="space-y-8">
      <div>
        <h2 className="text-3xl font-bold text-white mb-2">Analytics</h2>
        <p className="text-slate-400">Trends and insights from the last {trends?.period_days} days</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Trending Up */}
        <div className="card">
          <div className="flex items-center space-x-2 mb-4">
            <TrendingUp className="text-secondary" size={24} />
            <h3 className="text-xl font-bold text-white">Trending Up</h3>
          </div>

          <div className="space-y-3">
            {trends?.trending_up?.length > 0 ? (
              trends.trending_up.map((movie: any, index: number) => (
                <div
                  key={movie.movie_id}
                  className="flex items-center justify-between p-3 bg-slate-700/50 rounded-lg"
                >
                  <div>
                    <div className="text-white font-medium">{movie.title}</div>
                    <div className="text-slate-400 text-sm">
                      Current: {movie.current_score}%
                    </div>
                  </div>
                  <div className="text-secondary font-bold">
                    +{movie.velocity.toFixed(2)}
                  </div>
                </div>
              ))
            ) : (
              <div className="text-slate-400 text-center py-8">No trending up movies</div>
            )}
          </div>
        </div>

        {/* Trending Down */}
        <div className="card">
          <div className="flex items-center space-x-2 mb-4">
            <TrendingDown className="text-primary" size={24} />
            <h3 className="text-xl font-bold text-white">Trending Down</h3>
          </div>

          <div className="space-y-3">
            {trends?.trending_down?.length > 0 ? (
              trends.trending_down.map((movie: any, index: number) => (
                <div
                  key={movie.movie_id}
                  className="flex items-center justify-between p-3 bg-slate-700/50 rounded-lg"
                >
                  <div>
                    <div className="text-white font-medium">{movie.title}</div>
                    <div className="text-slate-400 text-sm">
                      Current: {movie.current_score}%
                    </div>
                  </div>
                  <div className="text-primary font-bold">
                    {movie.velocity.toFixed(2)}
                  </div>
                </div>
              ))
            ) : (
              <div className="text-slate-400 text-center py-8">No trending down movies</div>
            )}
          </div>
        </div>
      </div>

      {/* Statistics */}
      <div className="card">
        <h3 className="text-xl font-bold text-white mb-4">Analysis Summary</h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div>
            <div className="text-3xl font-bold text-white mb-1">
              {trends?.total_movies_analyzed || 0}
            </div>
            <div className="text-slate-400">Movies Analyzed</div>
          </div>
          <div>
            <div className="text-3xl font-bold text-secondary mb-1">
              {trends?.trending_up?.length || 0}
            </div>
            <div className="text-slate-400">Trending Up</div>
          </div>
          <div>
            <div className="text-3xl font-bold text-primary mb-1">
              {trends?.trending_down?.length || 0}
            </div>
            <div className="text-slate-400">Trending Down</div>
          </div>
        </div>
      </div>
    </div>
  )
}
