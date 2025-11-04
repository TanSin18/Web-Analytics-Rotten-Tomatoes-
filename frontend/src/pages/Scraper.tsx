import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { scrapeMovie, searchMovies, fetchScrapingJobs } from '../api/api'
import { Download, Search } from 'lucide-react'

export default function Scraper() {
  const [movieSlug, setMovieSlug] = useState('')
  const [searchQuery, setSearchQuery] = useState('')
  const queryClient = useQueryClient()

  const scrapeMutation = useMutation({
    mutationFn: scrapeMovie,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['scrapingJobs'] })
      setMovieSlug('')
    },
  })

  const searchMutation = useMutation({
    mutationFn: (query: string) => searchMovies(query, 10),
  })

  const { data: jobs, isLoading: jobsLoading } = useQuery({
    queryKey: ['scrapingJobs'],
    queryFn: () => fetchScrapingJobs(),
    refetchInterval: 5000, // Refetch every 5 seconds
  })

  const handleScrape = () => {
    if (movieSlug.trim()) {
      scrapeMutation.mutate(movieSlug.trim())
    }
  }

  const handleSearch = () => {
    if (searchQuery.trim()) {
      searchMutation.mutate(searchQuery.trim())
    }
  }

  return (
    <div className="space-y-8">
      <div>
        <h2 className="text-3xl font-bold text-white mb-2">Web Scraper</h2>
        <p className="text-slate-400">Scrape movie data from Rotten Tomatoes</p>
      </div>

      {/* Scrape Single Movie */}
      <div className="card">
        <h3 className="text-xl font-bold text-white mb-4">Scrape Movie</h3>
        <div className="flex space-x-4">
          <input
            type="text"
            placeholder="Enter movie slug (e.g., the_matrix)"
            className="input flex-1"
            value={movieSlug}
            onChange={(e) => setMovieSlug(e.target.value)}
            onKeyPress={(e) => e.key === 'Enter' && handleScrape()}
          />
          <button
            onClick={handleScrape}
            disabled={scrapeMutation.isPending}
            className="btn btn-primary flex items-center space-x-2"
          >
            <Download size={18} />
            <span>{scrapeMutation.isPending ? 'Scraping...' : 'Scrape'}</span>
          </button>
        </div>
        {scrapeMutation.isSuccess && (
          <div className="mt-4 p-3 bg-secondary/20 border border-secondary rounded-lg text-secondary">
            Scraping job started successfully!
          </div>
        )}
        {scrapeMutation.isError && (
          <div className="mt-4 p-3 bg-primary/20 border border-primary rounded-lg text-primary">
            Failed to start scraping job
          </div>
        )}
      </div>

      {/* Search and Scrape */}
      <div className="card">
        <h3 className="text-xl font-bold text-white mb-4">Search Movies</h3>
        <div className="flex space-x-4">
          <input
            type="text"
            placeholder="Search for movies..."
            className="input flex-1"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            onKeyPress={(e) => e.key === 'Enter' && handleSearch()}
          />
          <button
            onClick={handleSearch}
            disabled={searchMutation.isPending}
            className="btn btn-secondary flex items-center space-x-2"
          >
            <Search size={18} />
            <span>{searchMutation.isPending ? 'Searching...' : 'Search'}</span>
          </button>
        </div>

        {searchMutation.isSuccess && searchMutation.data && (
          <div className="mt-4 space-y-2">
            <div className="text-white font-medium">
              Found {searchMutation.data.results_found} results
            </div>
            <div className="space-y-2">
              {searchMutation.data.results.map((result: any) => (
                <div
                  key={result.rt_id}
                  className="p-3 bg-slate-700/50 rounded-lg flex items-center justify-between"
                >
                  <div>
                    <div className="text-white font-medium">{result.title}</div>
                    <div className="text-slate-400 text-sm">{result.year}</div>
                  </div>
                  <button
                    onClick={() => {
                      setMovieSlug(result.rt_id)
                      handleScrape()
                    }}
                    className="btn btn-primary text-sm"
                  >
                    Scrape
                  </button>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Scraping Jobs */}
      <div className="card">
        <h3 className="text-xl font-bold text-white mb-4">Recent Scraping Jobs</h3>
        {jobsLoading ? (
          <div className="text-slate-400">Loading jobs...</div>
        ) : (
          <div className="space-y-2">
            {jobs?.map((job: any) => (
              <div
                key={job.id}
                className="p-3 bg-slate-700/50 rounded-lg flex items-center justify-between"
              >
                <div className="flex-1">
                  <div className="text-white font-medium">{job.job_type}</div>
                  <div className="text-slate-400 text-sm">{job.target_url}</div>
                  {job.error_message && (
                    <div className="text-primary text-sm mt-1">{job.error_message}</div>
                  )}
                </div>
                <div className="flex items-center space-x-4">
                  <div className="text-slate-400 text-sm">
                    {job.items_scraped} items
                  </div>
                  <div
                    className={`px-3 py-1 rounded-full text-sm font-medium ${
                      job.status === 'completed'
                        ? 'bg-secondary text-white'
                        : job.status === 'failed'
                        ? 'bg-primary text-white'
                        : 'bg-accent text-slate-900'
                    }`}
                  >
                    {job.status}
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
