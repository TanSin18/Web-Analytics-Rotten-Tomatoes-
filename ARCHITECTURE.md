# Architecture Overview

## System Architecture

The Rotten Tomatoes Analytics Platform follows a modern, microservices-inspired architecture with clear separation of concerns.

```
┌─────────────────────────────────────────────────────────────────┐
│                         Frontend (React)                         │
│  • Dashboard • Movies Browser • Analytics • Scraper Control     │
└──────────────────────────┬──────────────────────────────────────┘
                           │ HTTP/REST
┌──────────────────────────▼──────────────────────────────────────┐
│                    API Gateway (FastAPI)                         │
│  • Authentication • Rate Limiting • Request Validation          │
└──────┬──────────────┬──────────────┬──────────────┬─────────────┘
       │              │              │              │
┌──────▼──────┐ ┌────▼──────┐ ┌─────▼──────┐ ┌────▼────────┐
│  Scraping   │ │    ML     │ │ Analytics  │ │   Movie     │
│   Service   │ │  Service  │ │  Service   │ │  Service    │
└──────┬──────┘ └────┬──────┘ └─────┬──────┘ └────┬────────┘
       │             │               │             │
       └─────────────┴───────────────┴─────────────┘
                           │
       ┌───────────────────┴───────────────────┐
       │                                       │
┌──────▼────────┐                    ┌────────▼────────┐
│  PostgreSQL   │                    │     Redis       │
│   Database    │                    │  Cache/Queue    │
└───────────────┘                    └─────────────────┘
```

## Backend Architecture

### Core Components

#### 1. API Layer (`app/api/`)
- **FastAPI Framework**: Modern, fast, async-capable REST API
- **Routers**: Organized by domain (movies, scraping, analytics, ml)
- **Middleware**: CORS, compression, rate limiting
- **Dependencies**: Database sessions, authentication

**Key Files:**
- `app/api/v1/router.py` - Main API router
- `app/api/v1/endpoints/` - Individual endpoint modules

#### 2. Database Layer (`app/db/`, `app/models/`)
- **SQLAlchemy ORM**: Async database operations
- **Alembic**: Database migrations
- **Models**: Movie, Review, MovieAnalytics, ScrapingJob

**Data Models:**
```python
Movie
├── id, rt_id, title, year
├── tomatometer_score, audience_score
├── synopsis, genres, director, cast
├── relationships: reviews, analytics
└── timestamps: scraped_at, updated_at

Review
├── id, movie_id
├── author, content, rating
├── sentiment_score, sentiment_label
└── review_type: critic/audience

MovieAnalytics
├── id, movie_id, date
├── score metrics, trends
└── predictions, confidence
```

#### 3. Scraping Engine (`app/scraper/`)
- **Async Architecture**: aiohttp for concurrent requests
- **Rate Limiting**: Token bucket algorithm
- **Retry Logic**: Exponential backoff
- **Error Handling**: Comprehensive error tracking

**Features:**
- Intelligent rate limiting
- Concurrent request management
- Automatic retry with backoff
- HTML parsing with BeautifulSoup
- Data normalization

#### 4. Machine Learning (`app/ml/`)

**Sentiment Analyzer:**
- Pre-trained transformer models (DistilBERT)
- Batch processing support
- Sentiment aggregation
- GPU acceleration support

**Rating Predictor:**
- Gradient Boosting Regressor
- Feature engineering
- Model persistence
- Confidence scoring

**Trend Analyzer:**
- Time-series analysis
- Velocity and acceleration calculation
- Future score prediction
- Confidence intervals

#### 5. Core Services (`app/core/`)

**Configuration:**
- Environment-based settings
- Type-safe configuration (Pydantic)
- Validation and defaults

**Cache Manager:**
- Redis integration
- Async operations
- TTL management
- Key generation

**Logging:**
- Structured logging (Loguru)
- File and console output
- Log rotation
- JSON formatting option

## Frontend Architecture

### Technology Stack
- **React 18**: UI library
- **TypeScript**: Type safety
- **Vite**: Build tool and dev server
- **TailwindCSS**: Utility-first styling
- **React Query**: Server state management
- **React Router**: Client-side routing

### Component Structure

```
src/
├── components/        # Reusable UI components
│   └── Layout.tsx    # Main layout with navigation
├── pages/            # Route pages
│   ├── Dashboard.tsx
│   ├── Movies.tsx
│   ├── MovieDetail.tsx
│   ├── Analytics.tsx
│   └── Scraper.tsx
├── api/              # API client
│   └── api.ts
├── App.tsx           # Main app component
├── main.tsx          # Entry point
└── index.css         # Global styles
```

### State Management

**Server State (React Query):**
- API data caching
- Automatic refetching
- Optimistic updates
- Error handling

**Client State:**
- Component-local state (useState)
- URL state (React Router)
- Form state

## Data Flow

### Scraping Flow
```
1. User triggers scrape → API endpoint
2. Create ScrapingJob record
3. Background task starts
4. Fetch HTML → Parse data
5. Save Movie & Reviews
6. Run sentiment analysis
7. Update ScrapingJob status
8. Frontend polls for updates
```

### Analytics Flow
```
1. User views analytics
2. Frontend requests trends
3. Backend queries MovieAnalytics
4. Calculate velocities, trends
5. Run predictions
6. Cache results (Redis)
7. Return to frontend
8. Visualize in charts
```

### ML Prediction Flow
```
1. Request prediction
2. Load movie data
3. Extract features
4. Scale features
5. Run model inference
6. Calculate confidence
7. Save prediction
8. Return results
```

## Performance Optimizations

### Backend
- **Async Operations**: Non-blocking I/O
- **Connection Pooling**: Database connection reuse
- **Redis Caching**: Reduce database queries
- **Batch Processing**: ML operations in batches
- **Index Optimization**: Database query performance

### Frontend
- **Code Splitting**: Lazy loading routes
- **React Query Caching**: Minimize API calls
- **Memoization**: Prevent unnecessary re-renders
- **Virtual Scrolling**: Large lists (when needed)

## Security Measures

### Backend
- **Input Validation**: Pydantic schemas
- **SQL Injection Protection**: ORM usage
- **Rate Limiting**: Per endpoint
- **CORS Configuration**: Controlled origins
- **Environment Secrets**: Not committed to git

### Frontend
- **XSS Protection**: React's built-in escaping
- **API Key Management**: Environment variables
- **Input Sanitization**: Form validation

## Scalability Considerations

### Horizontal Scaling
- Stateless API servers
- Load balancing ready
- Redis for shared cache
- Database connection pooling

### Vertical Scaling
- Async operations for I/O
- Batch processing for ML
- Database indexing
- Query optimization

## Monitoring & Observability

### Metrics
- **Prometheus**: Application metrics
- **Grafana**: Visualization (can be added)
- **Health Checks**: /health endpoint
- **Performance Tracking**: Request timing

### Logging
- **Structured Logging**: JSON format option
- **Log Levels**: DEBUG, INFO, ERROR
- **Log Rotation**: Size-based rotation
- **Centralized Logs**: Docker logs

## Deployment Architecture

### Docker Compose
```
Services:
├── postgres    - Database (port 5432)
├── redis       - Cache (port 6379)
├── backend     - API (port 8000)
└── frontend    - UI (port 3000)

Volumes:
├── postgres_data  - Database persistence
├── redis_data     - Cache persistence
├── backend_logs   - Application logs
└── ml_models      - Trained models
```

### Environment Separation
- Development: Local Docker Compose
- Staging: Could use Docker Swarm or Kubernetes
- Production: Kubernetes recommended

## Future Architecture Enhancements

1. **Message Queue**: Celery with Redis for background tasks
2. **Service Mesh**: Istio for microservices
3. **API Gateway**: Kong or Ambassador
4. **CDN**: CloudFront for frontend assets
5. **Database Replication**: Read replicas
6. **Search Engine**: Elasticsearch for full-text search
7. **WebSockets**: Real-time updates
8. **GraphQL**: Alternative to REST
9. **Authentication**: OAuth2/JWT implementation
10. **CI/CD**: GitHub Actions or GitLab CI

## Technology Choices Rationale

### FastAPI
- Native async support
- Automatic API documentation
- Type checking with Pydantic
- High performance

### React with TypeScript
- Type safety for large codebases
- Rich ecosystem
- Component reusability
- Good developer experience

### PostgreSQL
- ACID compliance
- Rich feature set
- JSON support for flexible schemas
- Good performance

### Redis
- Fast in-memory operations
- Pub/sub for real-time features
- Simple API
- Wide adoption

### Docker
- Environment consistency
- Easy deployment
- Scalability
- Isolation
