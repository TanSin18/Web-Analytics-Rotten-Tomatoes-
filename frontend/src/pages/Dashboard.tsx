import { useQuery } from '@tanstack/react-query'
import { Film, Users, TrendingUp, Star } from 'lucide-react'
import { fetchStatistics, fetchTopMovies } from '../api/api'

export default function Dashboard() {
  const { data: stats, isLoading: statsLoading } = useQuery({
    queryKey: ['statistics'],
    queryFn: fetchStatistics,
  })

  const { data: topMovies, isLoading: moviesLoading } = useQuery({
    queryKey: ['topMovies'],
    queryFn: () => fetchTopMovies('tomatometer_score', 10),
  })

  if (statsLoading) {
    return <div className="text-white">Loading...</div>
  }

  return (
    <div className="space-y-8">
      <div>
        <h2 className="text-3xl font-bold text-white mb-2">Dashboard</h2>
        <p className="text-slate-400">Welcome to Rotten Tomatoes Analytics Platform</p>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <StatCard
          icon={<Film className="text-primary" size={32} />}
          label="Total Movies"
          value={stats?.total_movies || 0}
        />
        <StatCard
          icon={<Users className="text-secondary" size={32} />}
          label="Total Reviews"
          value={stats?.total_reviews || 0}
        />
        <StatCard
          icon={<Star className="text-accent" size={32} />}
          label="Avg Tomatometer"
          value={`${stats?.average_tomatometer_score || 0}%`}
        />
        <StatCard
          icon={<TrendingUp className="text-blue-400" size={32} />}
          label="Avg Audience"
          value={`${stats?.average_audience_score || 0}%`}
        />
      </div>

      {/* Top Movies */}
      <div className="card">
        <h3 className="text-xl font-bold text-white mb-4">Top Rated Movies</h3>
        {moviesLoading ? (
          <div className="text-slate-400">Loading movies...</div>
        ) : (
          <div className="space-y-3">
            {topMovies?.slice(0, 10).map((movie: any, index: number) => (
              <div
                key={movie.id}
                className="flex items-center justify-between p-3 bg-slate-700/50 rounded-lg hover:bg-slate-700 transition-colors"
              >
                <div className="flex items-center space-x-4">
                  <div className="text-2xl font-bold text-slate-500 w-8">
                    #{index + 1}
                  </div>
                  <div>
                    <h4 className="text-white font-medium">{movie.title}</h4>
                    <p className="text-slate-400 text-sm">{movie.year}</p>
                  </div>
                </div>
                <div className="flex items-center space-x-4">
                  <div className="text-right">
                    <div className="text-primary font-bold">
                      {movie.tomatometer_score}%
                    </div>
                    <div className="text-slate-400 text-xs">Tomatometer</div>
                  </div>
                  <div className="text-right">
                    <div className="text-secondary font-bold">
                      {movie.audience_score}%
                    </div>
                    <div className="text-slate-400 text-xs">Audience</div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

function StatCard({ icon, label, value }: any) {
  return (
    <div className="card">
      <div className="flex items-center justify-between">
        <div>
          <p className="text-slate-400 text-sm mb-1">{label}</p>
          <p className="text-3xl font-bold text-white">{value}</p>
        </div>
        <div>{icon}</div>
      </div>
    </div>
  )
}
