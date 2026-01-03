"""
LinkedIn Network Analysis & ML
Performs graph analysis and clustering on extracted profile data
"""

import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import networkx as nx
from sklearn.cluster import KMeans
from sklearn.preprocessing import MultiLabelBinarizer
from collections import Counter
import seaborn as sns

class NetworkAnalyzer:
    """Analyze LinkedIn profile network and perform ML tasks"""
    
    def __init__(self, profiles_file: str):
        """Load profiles from JSON"""
        with open(profiles_file, 'r', encoding='utf-8') as f:
            self.profiles = json.load(f)
        
        self.graph = None
        print(f"Loaded {len(self.profiles)} profiles")
    
    def build_network_graph(self):
        """Build network graph from connections"""
        self.graph = nx.Graph()
        
        # Add nodes (profiles)
        for profile in self.profiles:
            self.graph.add_node(
                profile['profile_id'],
                name=profile['name'],
                headline=profile['headline'],
                skills=profile['skills']
            )
        
        # Add edges (connections)
        edge_count = 0
        for profile in self.profiles:
            source = profile['profile_id']
            for connection in profile['connections']:
                # Only add edge if connection exists in our dataset
                if self.graph.has_node(connection):
                    self.graph.add_edge(source, connection)
                    edge_count += 1
        
        print(f"Built network: {len(self.graph.nodes)} nodes, {len(self.graph.edges)} edges")
        return self.graph
    
    def calculate_centrality(self):
        """Calculate centrality metrics for key person identification"""
        if not self.graph:
            self.build_network_graph()
        
        # Calculate different centrality metrics
        degree_cent = nx.degree_centrality(self.graph)
        betweenness_cent = nx.betweenness_centrality(self.graph)
        closeness_cent = nx.closeness_centrality(self.graph)
        eigenvector_cent = nx.eigenvector_centrality(self.graph, max_iter=1000)
        
        # Combine metrics into DataFrame
        centrality_df = pd.DataFrame({
            'profile_id': list(degree_cent.keys()),
            'degree_centrality': list(degree_cent.values()),
            'betweenness_centrality': list(betweenness_cent.values()),
            'closeness_centrality': list(closeness_cent.values()),
            'eigenvector_centrality': list(eigenvector_cent.values())
        })
        
        # Calculate composite score
        centrality_df['composite_score'] = (
            centrality_df['degree_centrality'] * 0.3 +
            centrality_df['betweenness_centrality'] * 0.3 +
            centrality_df['closeness_centrality'] * 0.2 +
            centrality_df['eigenvector_centrality'] * 0.2
        )
        
        centrality_df = centrality_df.sort_values('composite_score', ascending=False)
        
        print("\nTop 5 Key Persons (by composite centrality):")
        print(centrality_df.head())
        
        return centrality_df
    
    def cluster_skills(self):
        """Cluster profiles based on skills using ML"""
        # Extract skills from all profiles
        all_skills = []
        profile_ids = []
        
        for profile in self.profiles:
            all_skills.append(profile['skills'])
            profile_ids.append(profile['profile_id'])
        
        # Convert skills to binary matrix
        mlb = MultiLabelBinarizer()
        skills_matrix = mlb.fit_transform(all_skills)
        
        # Perform K-means clustering
        n_clusters = min(3, len(self.profiles))  # Max 3 clusters
        kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
        clusters = kmeans.fit_predict(skills_matrix)
        
        # Create results DataFrame
        cluster_df = pd.DataFrame({
            'profile_id': profile_ids,
            'cluster': clusters
        })
        
        # Analyze cluster characteristics
        print(f"\nSkill-based Clustering ({n_clusters} clusters):")
        for i in range(n_clusters):
            cluster_profiles = [p for p, c in zip(self.profiles, clusters) if c == i]
            cluster_skills = []
            for p in cluster_profiles:
                cluster_skills.extend(p['skills'])
            
            common_skills = Counter(cluster_skills).most_common(5)
            print(f"\nCluster {i} ({len(cluster_profiles)} profiles):")
            print(f"  Top skills: {', '.join([s for s, _ in common_skills])}")
        
        return cluster_df, skills_matrix, mlb
    
    def analyze_roles(self):
        """Analyze and cluster job roles"""
        roles = []
        for profile in self.profiles:
            if profile['experience']:
                # Get most recent role
                current_role = profile['experience'][0]['title']
                roles.append(current_role)
        
        role_counts = Counter(roles)
        print("\nRole Distribution:")
        for role, count in role_counts.most_common():
            print(f"  {role}: {count}")
        
        return role_counts
    
    def visualize_network(self, centrality_df=None, output_file='graph.png'):
        """Visualize the network graph"""
        if not self.graph:
            self.build_network_graph()
        
        plt.figure(figsize=(14, 10))
        
        # Set node sizes based on centrality if available
        if centrality_df is not None:
            node_sizes = []
            for node in self.graph.nodes():
                score = centrality_df[centrality_df['profile_id'] == node]['composite_score'].values
                size = score[0] * 3000 if len(score) > 0 else 100
                node_sizes.append(size)
        else:
            node_sizes = [300] * len(self.graph.nodes())
        
        # Calculate layout
        pos = nx.spring_layout(self.graph, k=2, iterations=50, seed=42)
        
        # Draw network
        nx.draw_networkx_nodes(
            self.graph, pos,
            node_size=node_sizes,
            node_color='lightblue',
            alpha=0.7,
            edgecolors='navy',
            linewidths=2
        )
        
        nx.draw_networkx_edges(
            self.graph, pos,
            alpha=0.3,
            edge_color='gray',
            width=1
        )
        
        # Add labels for key nodes only (top 5 by centrality)
        if centrality_df is not None:
            top_nodes = centrality_df.head(5)['profile_id'].tolist()
            labels = {node: self.graph.nodes[node]['name'] 
                     for node in self.graph.nodes() if node in top_nodes}
        else:
            labels = {node: self.graph.nodes[node]['name'] 
                     for node in list(self.graph.nodes())[:5]}
        
        nx.draw_networkx_labels(
            self.graph, pos,
            labels,
            font_size=10,
            font_weight='bold'
        )
        
        plt.title('LinkedIn Professional Network\n(Node size = Influence/Centrality)', 
                 fontsize=16, fontweight='bold')
        plt.axis('off')
        plt.tight_layout()
        plt.savefig(output_file, dpi=300, bbox_inches='tight')
        print(f"\nNetwork graph saved to {output_file}")
        plt.close()
    
    def visualize_skills_distribution(self, output_file='skills_distribution.png'):
        """Visualize skill frequency across all profiles"""
        all_skills = []
        for profile in self.profiles:
            all_skills.extend(profile['skills'])
        
        skill_counts = Counter(all_skills).most_common(15)
        skills, counts = zip(*skill_counts)
        
        plt.figure(figsize=(12, 6))
        plt.barh(range(len(skills)), counts, color='steelblue')
        plt.yticks(range(len(skills)), skills)
        plt.xlabel('Frequency', fontsize=12)
        plt.title('Top 15 Skills in Network', fontsize=14, fontweight='bold')
        plt.gca().invert_yaxis()
        plt.tight_layout()
        plt.savefig(output_file, dpi=300, bbox_inches='tight')
        print(f"Skills distribution saved to {output_file}")
        plt.close()
    
    def generate_report(self, centrality_df, cluster_df, role_counts):
        """Generate markdown analysis report"""
        report = "# LinkedIn Network Analysis Report\n\n"
        report += f"**Analysis Date:** {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        
        report += "## Network Overview\n\n"
        report += f"- **Total Profiles:** {len(self.profiles)}\n"
        report += f"- **Total Connections:** {len(self.graph.edges)}\n"
        report += f"- **Network Density:** {nx.density(self.graph):.3f}\n\n"
        
        report += "## Key Influencers (Top 5)\n\n"
        report += "Identified based on composite centrality metrics:\n\n"
        for idx, row in centrality_df.head(5).iterrows():
            profile = next(p for p in self.profiles if p['profile_id'] == row['profile_id'])
            report += f"{idx+1}. **{profile['name']}** - {profile['headline']}\n"
            report += f"   - Composite Score: {row['composite_score']:.3f}\n"
            report += f"   - Degree Centrality: {row['degree_centrality']:.3f}\n\n"
        
        report += "## Role Distribution\n\n"
        for role, count in role_counts.most_common(5):
            report += f"- **{role}**: {count} professionals\n"
        
        report += "\n## Skill Clusters\n\n"
        report += f"Profiles grouped into {cluster_df['cluster'].nunique()} distinct skill clusters.\n\n"
        
        report += "## Insights\n\n"
        report += "1. **Network Structure**: "
        if nx.density(self.graph) > 0.3:
            report += "High connectivity indicates strong collaboration within organization.\n"
        else:
            report += "Moderate connectivity suggests specialized teams.\n"
        
        report += "2. **Key Skills**: Focus areas include "
        all_skills = []
        for p in self.profiles:
            all_skills.extend(p['skills'])
        top_skills = [s for s, _ in Counter(all_skills).most_common(3)]
        report += ", ".join(top_skills) + ".\n"
        
        report += "3. **Recommendations**: Consider cross-team collaboration initiatives to strengthen network density.\n"
        
        # Save report
        with open('report.md', 'w', encoding='utf-8') as f:
            f.write(report)
        
        print("\nReport saved to report.md")
        return report


def main():
    """Main analysis execution"""
    # Initialize analyzer
    analyzer = NetworkAnalyzer('profiles.json')
    
    # Build network graph
    analyzer.build_network_graph()
    
    # Calculate centrality metrics
    centrality_df = analyzer.calculate_centrality()
    centrality_df.to_csv('centrality_scores.csv', index=False)
    
    # Cluster by skills
    cluster_df, skills_matrix, mlb = analyzer.cluster_skills()
    cluster_df.to_csv('skill_clusters.csv', index=False)
    
    # Analyze roles
    role_counts = analyzer.analyze_roles()
    
    # Generate visualizations
    analyzer.visualize_network(centrality_df, 'graph.png')
    analyzer.visualize_skills_distribution('skills_distribution.png')
    
    # Generate report
    analyzer.generate_report(centrality_df, cluster_df, role_counts)
    
    # Save network graph data
    graph_data = nx.node_link_data(analyzer.graph)
    with open('graph.json', 'w', encoding='utf-8') as f:
        json.dump(graph_data, f, indent=2)
    
    print("\n" + "="*50)
    print(" Analysis completed successfully!")
    print("="*50)
    print("\nGenerated files:")
    print("  - graph.png (network visualization)")
    print("  - graph.json (network data)")
    print("  - skills_distribution.png")
    print("  - centrality_scores.csv")
    print("  - skill_clusters.csv")
    print("  - report.md")


if __name__ == "__main__":
    main()
