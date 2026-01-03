# Technical Notes & Design Decisions

## 🎯 Project Assumptions

### Data Extraction Approach

**Current Implementation: Mock Data**
- Generates realistic synthetic data
- Allows complete pipeline testing without API access
- Maintains proper data structure for analysis

**Production Approach: Real Scraping**
For online extraction, the system would need:

1. **Browser Automation (Selenium/Playwright)**
   ```python
   from selenium import webdriver
   from selenium.webdriver.common.by import By
   
   driver = webdriver.Chrome()
   driver.get(profile_url)
   # Extract elements using CSS selectors
   ```

2. **HTTP Request Management**
   - User-Agent rotation to avoid detection
   - Session management with cookies
   - Retry logic for failed requests
   - Exponential backoff on rate limits

## 🔐 HTTP & Headers Strategy

### User-Agent Management
```python
USER_AGENTS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36...',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)...',
    'Mozilla/5.0 (X11; Linux x86_64)...'
]
# Rotate on each request
```

### Headers Configuration
```python
headers = {
    'User-Agent': random.choice(USER_AGENTS),
    'Accept': 'text/html,application/xhtml+xml',
    'Accept-Language': 'en-US,en;q=0.9',
    'Accept-Encoding': 'gzip, deflate, br',
    'Connection': 'keep-alive',
    'Upgrade-Insecure-Requests': '1',
    'Sec-Fetch-Dest': 'document',
    'Sec-Fetch-Mode': 'navigate',
    'Sec-Fetch-Site': 'none',
    'Cache-Control': 'max-age=0',
    'DNT': '1'
}
```

### Rate Limiting Strategy

**Basic Implementation:**
```python
import time
from collections import deque

class RateLimiter:
    def __init__(self, max_requests=100, time_window=3600):
        self.max_requests = max_requests
        self.time_window = time_window
        self.requests = deque()
    
    def wait_if_needed(self):
        now = time.time()
        # Remove old requests outside window
        while self.requests and self.requests[0] < now - self.time_window:
            self.requests.popleft()
        
        if len(self.requests) >= self.max_requests:
            sleep_time = self.time_window - (now - self.requests[0])
            time.sleep(sleep_time)
        
        self.requests.append(now)
```

**LinkedIn Specific:**
- 100 requests per hour for free API tier
- 2-3 seconds delay between requests for scraping
- Implement jitter: `time.sleep(base_delay + random.uniform(0, 1))`

## 📊 Queue-Based Processing Architecture

### Why Use a Queue?

For large-scale scraping (1000+ profiles):
- Decouple data collection from processing
- Enable horizontal scaling
- Provide fault tolerance and retry mechanisms
- Monitor progress and failures

### Redis Queue Implementation

```python
import redis
from rq import Queue
import json

# Initialize Redis connection
redis_conn = redis.Redis(host='localhost', port=6379, db=0)
queue = Queue(connection=redis_conn)

# Producer: Add scraping tasks
def enqueue_scraping_tasks(profile_urls):
    for url in profile_urls:
        job = queue.enqueue(
            'scraper.extract_profile',
            args=(url,),
            job_timeout=300,  # 5 minutes
            retry=3,
            result_ttl=86400  # Keep results for 24 hours
        )
        print(f"Enqueued job: {job.id}")

# Worker: Process tasks
def extract_profile(url):
    scraper = LinkedInScraper()
    profile = scraper.extract_profile(url)
    # Save to database or return for further processing
    return profile

# Start worker (separate process)
# $ rq worker --url redis://localhost:6379
```

### Kafka Queue Implementation

For enterprise-scale processing:

```python
from kafka import KafkaProducer, KafkaConsumer
import json

# Producer
producer = KafkaProducer(
    bootstrap_servers=['localhost:9092'],
    value_serializer=lambda v: json.dumps(v).encode('utf-8')
)

def enqueue_to_kafka(profile_urls):
    for url in profile_urls:
        producer.send('linkedin-scraping', {'url': url})
    producer.flush()

# Consumer
consumer = KafkaConsumer(
    'linkedin-scraping',
    bootstrap_servers=['localhost:9092'],
    value_deserializer=lambda m: json.loads(m.decode('utf-8')),
    group_id='scraper-workers',
    auto_offset_reset='earliest'
)

def process_kafka_tasks():
    for message in consumer:
        url = message.value['url']
        try:
            profile = extract_profile(url)
            # Save to database
            save_profile(profile)
        except Exception as e:
            # Send to dead letter queue
            producer.send('linkedin-scraping-failed', 
                         {'url': url, 'error': str(e)})
```

### Task Priority Queue

```python
from queue import PriorityQueue
from dataclasses import dataclass, field
from typing import Any

@dataclass(order=True)
class ScrapingTask:
    priority: int
    url: str = field(compare=False)
    metadata: Any = field(compare=False)

# High priority: C-level executives
# Medium priority: Managers
# Low priority: Individual contributors

task_queue = PriorityQueue()
task_queue.put(ScrapingTask(1, "linkedin.com/in/ceo", {"role": "CEO"}))
task_queue.put(ScrapingTask(2, "linkedin.com/in/manager", {"role": "Manager"}))
```

## 💾 Large-Scale Data Storage Strategy

### Storage Architecture

```
┌─────────────┐      ┌──────────────┐      ┌─────────────┐
│   Scraper   │─────>│  Redis Queue │─────>│   Workers   │
└─────────────┘      └──────────────┘      └──────┬──────┘
                                                   │
                                                   v
                     ┌──────────────────────────────────────┐
                     │        Storage Layer                  │
                     ├─────────────┬────────────┬───────────┤
                     │  PostgreSQL │  MongoDB   │    S3     │
                     │ (Structured)│ (Flexible) │  (Files)  │
                     └─────────────┴────────────┴───────────┘
```

### PostgreSQL (Relational Data)

**Schema Design:**
```sql
-- Profiles table
CREATE TABLE profiles (
    profile_id VARCHAR(100) PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    headline TEXT,
    location VARCHAR(255),
    about TEXT,
    extracted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    raw_data JSONB  -- Full JSON for flexibility
);

-- Experience table
CREATE TABLE experience (
    id SERIAL PRIMARY KEY,
    profile_id VARCHAR(100) REFERENCES profiles(profile_id),
    title VARCHAR(255),
    company VARCHAR(255),
    duration VARCHAR(100),
    location VARCHAR(255),
    description TEXT,
    start_date DATE,
    end_date DATE
);

-- Skills table (many-to-many)
CREATE TABLE skills (
    id SERIAL PRIMARY KEY,
    skill_name VARCHAR(100) UNIQUE
);

CREATE TABLE profile_skills (
    profile_id VARCHAR(100) REFERENCES profiles(profile_id),
    skill_id INTEGER REFERENCES skills(id),
    PRIMARY KEY (profile_id, skill_id)
);

-- Connections/Network
CREATE TABLE connections (
    source_profile_id VARCHAR(100),
    target_profile_id VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (source_profile_id, target_profile_id)
);

-- Indexes for performance
CREATE INDEX idx_profile_name ON profiles(name);
CREATE INDEX idx_experience_company ON experience(company);
CREATE INDEX idx_skills_name ON skills(skill_name);
CREATE INDEX idx_connections_source ON connections(source_profile_id);
```

**Partitioning Strategy:**
```sql
-- Partition by extraction date for time-series queries
CREATE TABLE profiles_2024_01 PARTITION OF profiles
FOR VALUES FROM ('2024-01-01') TO ('2024-02-01');
```

### MongoDB (Flexible Document Store)

```python
from pymongo import MongoClient

client = MongoClient('mongodb://localhost:27017/')
db = client['linkedin_data']
profiles_collection = db['profiles']

# Document structure
profile_doc = {
    "_id": "profile_1",
    "name": "John Doe",
    "headline": "Senior Data Scientist",
    "location": "San Francisco, CA",
    "about": "...",
    "experience": [
        {
            "title": "Senior DS",
            "company": "Google",
            "duration": "3 years",
            "description": "..."
        }
    ],
    "education": [...],
    "skills": ["Python", "ML", "SQL"],
    "activities": [...],
    "connections": ["profile_2", "profile_3"],
    "metadata": {
        "extracted_at": "2024-01-15T10:30:00Z",
        "version": "1.0",
        "source": "api"
    }
}

# Indexes for performance
profiles_collection.create_index("name")
profiles_collection.create_index("skills")
profiles_collection.create_index("metadata.extracted_at")
profiles_collection.create_index([("location", 1), ("headline", 1)])
```

### Amazon S3 / Object Storage

For storing large files and raw data:

```python
import boto3
import json
from datetime import datetime

s3_client = boto3.client('s3')
BUCKET_NAME = 'linkedin-profiles'

def save_profile_to_s3(profile_id, profile_data):
    # Organize by date for easy partitioning
    date_prefix = datetime.now().strftime('%Y/%m/%d')
    key = f'profiles/{date_prefix}/{profile_id}.json'
    
    s3_client.put_object(
        Bucket=BUCKET_NAME,
        Key=key,
        Body=json.dumps(profile_data),
        ContentType='application/json',
        StorageClass='STANDARD_IA'  # Infrequent Access for cost savings
    )

# Batch upload for efficiency
def batch_upload_to_s3(profiles):
    from concurrent.futures import ThreadPoolExecutor
    
    with ThreadPoolExecutor(max_workers=10) as executor:
        futures = [
            executor.submit(save_profile_to_s3, p['profile_id'], p)
            for p in profiles
        ]
```

### Hybrid Approach (Recommended)

```python
class DataStorageManager:
    def __init__(self):
        self.postgres = PostgreSQLConnection()
        self.mongo = MongoConnection()
        self.s3 = S3Connection()
    
    def save_profile(self, profile):
        # 1. Save structured data to PostgreSQL
        self.postgres.save_profile_basic(profile)
        self.postgres.save_experience(profile['experience'])
        self.postgres.save_skills(profile['skills'])
        
        # 2. Save full JSON to MongoDB for flexible queries
        self.mongo.save_profile_document(profile)
        
        # 3. Save raw HTML/screenshots to S3
        if 'raw_html' in profile:
            self.s3.save_raw_data(profile['profile_id'], 
                                  profile['raw_html'])
        
        # 4. Cache frequently accessed data in Redis
        self.redis.setex(
            f"profile:{profile['profile_id']}", 
            3600,  # 1 hour TTL
            json.dumps(profile)
        )
```

### Sharding Strategy

For 1M+ profiles:

```python
# Hash-based sharding by profile_id
def get_shard(profile_id, num_shards=10):
    return int(hashlib.md5(profile_id.encode()).hexdigest(), 16) % num_shards

# Route to appropriate shard
shard_id = get_shard("profile_123")
connection = connections[f"postgres_shard_{shard_id}"]
```

## 🔄 Data Pipeline Architecture

### Complete Flow

```
┌──────────────┐
│   Scheduler  │ (Cron/Airflow)
└──────┬───────┘
       │
       v
┌──────────────┐      ┌────────────┐
│   Scraper    │─────>│   Queue    │
└──────────────┘      │ Redis/Kafka│
                      └─────┬──────┘
                            │
                            v
                      ┌─────────────┐
                      │   Workers   │
                      │  (Parallel) │
                      └──────┬──────┘
                             │
                             v
                      ┌─────────────┐
                      │  Validator  │
                      │ Data Quality│
                      └──────┬──────┘
                             │
                    ┌────────┴────────┐
                    │                 │
                    v                 v
            ┌───────────┐      ┌──────────┐
            │ Database  │      │    S3    │
            │ Postgres/ │      │  (Raw/   │
            │  MongoDB  │      │  Backup) │
            └─────┬─────┘      └──────────┘
                  │
                  v
            ┌───────────┐
            │ Analytics │
            │  Engine   │
            └───────────┘
```

## 📈 Performance Optimization

### Batch Processing
- Process 100 profiles per batch
- Bulk insert to database
- Reduces connection overhead

### Caching Strategy
```python
from functools import lru_cache
import redis

redis_client = redis.Redis()

@lru_cache(maxsize=1000)
def get_profile(profile_id):
    # Check Redis first
    cached = redis_client.get(f"profile:{profile_id}")
    if cached:
        return json.loads(cached)
    
    # Fallback to database
    profile = db.query_profile(profile_id)
    redis_client.setex(f"profile:{profile_id}", 3600, 
                       json.dumps(profile))
    return profile
```

### Parallel Processing
```python
from concurrent.futures import ThreadPoolExecutor, as_completed

def parallel_scrape(urls, max_workers=5):
    results = []
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_url = {
            executor.submit(scrape_profile, url): url 
            for url in urls
        }
        for future in as_completed(future_to_url):
            try:
                profile = future.result()
                results.append(profile)
            except Exception as e:
                print(f"Error: {e}")
    return results
```

## 🛡️ Error Handling & Monitoring

### Retry Logic
```python
from tenacity import retry, stop_after_attempt, wait_exponential

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=4, max=10)
)
def robust_scrape(url):
    return scrape_profile(url)
```

### Logging
```python
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('scraper.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)
logger.info(f"Scraping profile: {url}")
```

## 📊 Monitoring Metrics

Key metrics to track:
- Requests per minute
- Success/failure rate
- Average response time
- Queue depth
- Database connection pool usage
- Memory and CPU usage

## 🎓 Key Learnings

1. **Rate limiting is critical** - Respect server resources
2. **Queue-based architecture scales** - Decouple collection from processing
3. **Hybrid storage works best** - Use right tool for each data type
4. **Monitoring prevents issues** - Track metrics proactively
5. **Error handling is essential** - Implement retries and fallbacks

## 🔮 Future Enhancements

- Implement distributed scraping with Docker Swarm/Kubernetes
- Add real-time streaming analysis with Apache Flink
- Integrate ML models for profile similarity
- Build GraphQL API for flexible queries
- Add data versioning and audit trails
