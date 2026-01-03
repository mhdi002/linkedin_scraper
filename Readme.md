# LinkedIn Profile Scraper & Network Analysis

Complete solution for extracting LinkedIn profile data and performing ML/Graph-based analysis.

## 📋 Overview

This project extracts comprehensive profile information from LinkedIn and performs network analysis including:
- Profile data extraction (basic info, experience, education, skills, activities)
- Network graph construction
- Key influencer identification using centrality metrics
- Skill-based clustering using ML
- Visual analytics and reporting

## 🚀 Quick Start

### Prerequisites

```bash
pip install pandas numpy matplotlib networkx scikit-learn seaborn
```

### Installation

1. Clone or download the repository
2. Install dependencies:
```bash
pip install -r requirements.txt
```

### Running the Code

**Step 1: Extract Profile Data**
```bash
linkedin_scraper.py
```
This will:
- Extract data from 10 LinkedIn profiles
- Save to `profiles.json` and `profiles.csv`

**Step 2: Perform Analysis**
```bash
network_analysis.py
```
This will:
- Build network graph
- Calculate centrality metrics
- Cluster profiles by skills
- Generate visualizations and report

## 📁 Project Structure

```
.
├── linkedin_scraper.py              # Profile data extraction
├── network_analysis.py             # Network analysis & ML
├── notes.md               # Technical notes & assumptions
├── README.md              # This file
├── requirements.txt       # Python dependencies
│
├── profiles.json          # Extracted profile data
├── profiles.csv           # Profile summary
├── graph.png              # Network visualization
├── graph.json             # Network data
├── skills_distribution.png # Skills analysis
├── centrality_scores.csv  # Key influencers
├── skill_clusters.csv     # Skill clustering results
└── report.md              # Analysis report
```

## 📊 Outputs

### Data Files
- **profiles.json**: Complete profile data in JSON format
- **profiles.csv**: Tabular summary of profiles
- **graph.json**: Network graph structure

### Analysis Files
- **centrality_scores.csv**: Influence metrics for each profile
- **skill_clusters.csv**: Skill-based clustering results
- **report.md**: Comprehensive analysis report

### Visualizations
- **graph.png**: Network visualization (node size = influence)
- **skills_distribution.png**: Top skills frequency


## 🧠 Analysis Methods

### 1. Network Graph Construction
- Nodes: Individual profiles
- Edges: Professional connections
- Metrics: Density, clustering coefficient

### 2. Key Person Identification
Uses multiple centrality metrics:
- **Degree Centrality**: Direct connections
- **Betweenness Centrality**: Bridge between groups
- **Closeness Centrality**: Distance to all nodes
- **Eigenvector Centrality**: Connection to influential nodes

Composite score = weighted combination of all metrics

### 3. Skill Clustering
- Multi-label binarization of skills
- K-means clustering (k=3)
- Identifies common skill patterns

## ⚙️ Configuration

### Rate Limiting
Edit in `scraper.py`:
```python
self.rate_limit_delay = 2  # seconds between requests
```

### Clustering
Edit in `analysis.py`:
```python
n_clusters = 3  # number of skill clusters
```

### Centrality Weights
Edit in `analysis.py`:
```python
composite_score = (
    degree_centrality * 0.3 +
    betweenness_centrality * 0.3 +
    closeness_centrality * 0.2 +
    eigenvector_centrality * 0.2
)
```

## 📝 Notes

- See `notes.md` for detailed technical assumptions and design decisions
- This is a demonstration/educational project
- Always respect LinkedIn's Terms of Service and robots.txt
- For production use, implement proper authentication and rate limiting

## 🔒 Legal & Ethical Considerations

- **LinkedIn Terms of Service**: Review before scraping
- **Data Privacy**: Handle personal data responsibly
- **Rate Limiting**: Respect server resources
- **Robots.txt**: Check allowed endpoints
- **Data Usage**: Only for legitimate business purposes

## 🛠️ Troubleshooting

**Issue: Import errors**
```bash
pip install --upgrade pandas numpy matplotlib networkx scikit-learn seaborn
```

**Issue: Graph visualization not showing**
- Check if matplotlib backend is configured
- Try: `plt.switch_backend('Agg')`

**Issue: Clustering fails with small datasets**
- Reduce `n_clusters` in analysis.py
- Ensure at least 3-5 profiles

## 📧 Contact

For questions about this implementation, refer to the technical notes in `notes.md`

## 📄 License

This is an educational/demonstration project. Adapt according to your needs and legal requirements.
