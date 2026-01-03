import json
import time
import random
from datetime import datetime
from typing import Dict, List, Any, Optional
import pandas as pd
from dataclasses import dataclass, asdict
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException

@dataclass
class Profile:
    """Profile data structure"""
    profile_id: str
    name: str
    headline: str
    location: str
    about: str
    experience: List[Dict]
    education: List[Dict]
    skills: List[str]
    activities: List[Dict]
    connections: List[str]
    extracted_at: str

class LinkedInScraper:
    """
    Real LinkedIn Profile Scraper using Selenium
    """

    def __init__(self, email: str, password: str, headless: bool = False):
        """
        Initialize scraper with LinkedIn credentials
        
        Args:
            email: Your LinkedIn email
            password: Your LinkedIn password
            headless: Run browser in headless mode 
        """
        self.email = email
        self.password = password
        self.driver = None
        self.wait = None
        
        # Setup Chrome options
        self.options = Options()
        if headless:
            self.options.add_argument('--headless')
        
        self.options.add_argument('--no-sandbox')
        self.options.add_argument('--disable-dev-shm-usage')
        self.options.add_argument('--disable-blink-features=AutomationControlled')
        self.options.add_experimental_option("excludeSwitches", ["enable-automation"])
        self.options.add_experimental_option('useAutomationExtension', False)
        
        # User agent
        self.options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
        
        self.rate_limit_delay = 4

    def start_driver(self):
        """Initialize and start Chrome driver"""
        print("Starting Chrome driver...")
        self.driver = webdriver.Chrome(options=self.options)
        self.wait = WebDriverWait(self.driver, 15)
        print(" Driver started")

    def login(self):
        """Login to LinkedIn"""
        print("\nLogging into LinkedIn...")
        self.driver.get('https://www.linkedin.com/login')
        time.sleep(2)
        
        try:
            # Enter email
            email_field = self.wait.until(
                EC.presence_of_element_located((By.ID, "username"))
            )
            email_field.send_keys(self.email)
            
            # Enter password
            password_field = self.driver.find_element(By.ID, "password")
            password_field.send_keys(self.password)
            
            # Click login button
            login_button = self.driver.find_element(By.CSS_SELECTOR, "button[type='submit']")
            login_button.click()
            
            time.sleep(5)
            
            # Check if login successful
            if "feed" in self.driver.current_url or "mynetwork" in self.driver.current_url:
                print(" Successfully logged in!")
                return True
            else:
                print(" Login may have failed - please check")
                return False
                
        except Exception as e:
            print(f" Login error: {e}")
            return False

    def scroll_to_bottom(self, pause_time=2, max_scrolls=5):
        """Scroll page to load all content with improved lazy loading trigger"""
        last_height = self.driver.execute_script("return document.body.scrollHeight")
        scroll_count = 0
        
        while scroll_count < max_scrolls:
            # Scroll down to bottom
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(pause_time)
            
            # Calculate new scroll height and compare with last scroll height
            new_height = self.driver.execute_script("return document.body.scrollHeight")
            
            if new_height == last_height:
                break
                
            last_height = new_height
            scroll_count += 1
        
        # Scroll back to top to ensure all elements are in DOM
        self.driver.execute_script("window.scrollTo(0, 0);")
        time.sleep(1)

    def extract_profile(self, profile_url: str) -> Optional[Profile]:
        """
        Extract complete profile data from LinkedIn profile URL
        """
        # Ensure clean URL without trailing slash
        profile_url = profile_url.rstrip('/')
        
        print(f"\n{'='*60}")
        print(f"Scraping: {profile_url}")
        print(f"{'='*60}")
        
        try:
            # 1. MAIN PROFILE PAGE (Basic Info)
            self.driver.get(profile_url)
            time.sleep(7)
            self.scroll_to_bottom()
            
            # Extract profile ID
            profile_id = profile_url.split('/in/')[-1]
            
            # Extract basic information
            name = self._extract_name()
            headline = self._extract_headline()
            location = self._extract_location()
            about = self._extract_about()
            connections = self._extract_connections()
            
            # 2. SUB-PAGES (Details)
            experience = self._extract_experience(profile_url)
            time.sleep(3)
            
            education = self._extract_education(profile_url)
            time.sleep(3)
            
            skills = self._extract_skills(profile_url)
            time.sleep(3)
            
            activities = self._extract_activities(profile_url)
            
            print(f"    Extracted: {name}")
            print(f"  - Headline: {headline}")
            print(f"  - Location: {location}")
            print(f"  - Experience entries: {len(experience)}")
            print(f"  - Education entries: {len(education)}")
            print(f"  - Skills: {len(skills)}")
            print(f"  - Activities: {len(activities)}")
            
            profile = Profile(
                profile_id=profile_id,
                name=name,
                headline=headline,
                location=location,
                about=about,
                experience=experience,
                education=education,
                skills=skills,
                activities=activities,
                connections=connections,
                extracted_at=datetime.now().isoformat()
            )
            
            return profile
            
        except Exception as e:
            print(f"✗ Error extracting profile: {e}")
            import traceback
            traceback.print_exc()
            return None

    def _extract_name(self) -> str:
        """Extract profile name"""
        try:
            name = self.wait.until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "h1.text-heading-xlarge"))
            ).text
            return name.strip()
        except:
            try:
                name = self.driver.find_element(By.XPATH, "//h1").text
                return name.strip()
            except:
                return "Unknown"

    def _extract_headline(self) -> str:
        """Extract profile headline"""
        try:
            headline = self.driver.find_element(By.CSS_SELECTOR, "div.text-body-medium").text
            return headline.strip()
        except:
            return ""

    def _extract_location(self) -> str:
        """Extract location"""
        try:
            location = self.driver.find_element(By.CSS_SELECTOR, "span.text-body-small.inline").text
            return location.strip()
        except:
            return ""

    def _extract_about(self) -> str:
        """Extract about section"""
        try:
            try:
                about_elements = self.driver.find_elements(By.XPATH, "//*[@id='about']/following-sibling::div[1]//span[@aria-hidden='true']")
                if about_elements:
                    return about_elements[0].text.strip()
            except:
                pass
            
            return ""
        except:
            return ""

    # =========================================================================
    # EXTRACTION - ONLY FROM MAIN CONTENT AREA
    # =========================================================================

    def _extract_experience(self, profile_url: str) -> List[Dict]:
        """Extract work experience - FIXED to only get main content"""
        experiences = []
        
        try:
            self.driver.get(f"{profile_url}/details/experience/")
            time.sleep(10)
            self.scroll_to_bottom(pause_time=5, max_scrolls=10)
            
            # Find ONLY the main content list items with the specific class
            exp_items = self.driver.find_elements(By.CSS_SELECTOR, "li.pvs-list__paged-list-item")
            
            print(f"  Found {len(exp_items)} experience items")
            
            for item in exp_items:
                try:
                    # Get all visible text from the item
                    item_text = item.text.strip()
                    
                    # Skip if empty or if it's a navigation/footer item
                    if not item_text or len(item_text) < 5:
                        continue
                    
                    # Get all spans with aria-hidden='true'
                    spans = item.find_elements(By.CSS_SELECTOR, "span[aria-hidden='true']")
                    texts = []
                    
                    for span in spans:
                        text = span.text.strip()
                        if text and text not in texts:
                            texts.append(text)
                    
                    # If no spans, try getting all text from divs
                    if not texts:
                        texts = [t.strip() for t in item_text.split('\n') if t.strip()]
                    
                    if texts and len(texts) >= 1:
                        exp_data = {}
                        
                        # First text is usually the title/position
                        exp_data['title'] = texts[0]
                        
                        # Second text is company or employment type
                        if len(texts) >= 2:
                            if " · " in texts[1]:  # Employment type indicator
                                exp_data['employment_type'] = texts[1]
                            else:
                                exp_data['company'] = texts[1]
                        
                        # Third text is usually duration or company (if second was employment type)
                        if len(texts) >= 3:
                            if 'company' not in exp_data and ' · ' not in texts[2]:
                                exp_data['company'] = texts[2]
                            else:
                                exp_data['duration'] = texts[2]
                        
                        # Fourth text is usually location
                        if len(texts) >= 4:
                            exp_data['location'] = texts[3]
                        
                        # Only add if we have at least a title
                        if exp_data.get('title') and len(exp_data.get('title', '')) > 2:
                            experiences.append(exp_data)
                            print(f"     {exp_data.get('title', 'N/A')}")
                            
                except Exception as e:
                    continue
            
            print(f"  Total experiences extracted: {len(experiences)}")
            return experiences
                    
        except Exception as e:
            print(f"   Could not extract experience: {e}")
            
        return experiences

    def _extract_education(self, profile_url: str) -> List[Dict]:
        """Extract education - FIXED to only get main content"""
        education = []
        
        try:
            self.driver.get(f"{profile_url}/details/education/")
            time.sleep(10)
            self.scroll_to_bottom(pause_time=5, max_scrolls=10)
            
            # Find ONLY the main content list items
            edu_items = self.driver.find_elements(By.CSS_SELECTOR, "li.pvs-list__paged-list-item")
            
            print(f"  Found {len(edu_items)} education items")
            
            for item in edu_items:
                try:
                    item_text = item.text.strip()
                    
                    if not item_text or len(item_text) < 5:
                        continue
                    
                    # Get all spans
                    spans = item.find_elements(By.CSS_SELECTOR, "span[aria-hidden='true']")
                    texts = []
                    
                    for span in spans:
                        text = span.text.strip()
                        if text and text not in texts:
                            texts.append(text)
                    
                    if not texts:
                        texts = [t.strip() for t in item_text.split('\n') if t.strip()]
                    
                    if texts and len(texts) >= 1:
                        edu_data = {}
                        
                        # First text is school name
                        edu_data['school'] = texts[0]
                        
                        # Second text is degree
                        if len(texts) >= 2:
                            edu_data['degree'] = texts[1]
                        
                        # Third text is year/duration
                        if len(texts) >= 3:
                            edu_data['year'] = texts[2]
                        
                        # Only add if we have at least a school name
                        if edu_data.get('school') and len(edu_data.get('school', '')) > 2:
                            education.append(edu_data)
                            print(f"     {edu_data.get('school', 'N/A')}")
                            
                except:
                    continue
            
            print(f"  Total education extracted: {len(education)}")
            return education
                    
        except Exception as e:
            print(f"   Could not extract education: {e}")
            
        return education

    def _extract_skills(self, profile_url: str) -> List[str]:
        """Extract skills - FIXED to only get main content"""
        skills = []
        
        try:
            self.driver.get(f"{profile_url}/details/skills/")
            time.sleep(10)
            self.scroll_to_bottom(pause_time=5, max_scrolls=10)
            
            # Find ONLY the main content list items
            skill_items = self.driver.find_elements(By.CSS_SELECTOR, "li.pvs-list__paged-list-item")
            
            print(f"  Found {len(skill_items)} skill items")
            
            for item in skill_items:
                try:
                    # Get all spans
                    spans = item.find_elements(By.CSS_SELECTOR, "span[aria-hidden='true']")
                    
                    # The first span usually contains the skill name
                    if spans:
                        skill_text = spans[0].text.strip()
                        
                        # Filter out non-skill text
                        if (skill_text and 
                            len(skill_text) > 1 and 
                            len(skill_text) < 100 and
                            skill_text not in skills and
                            "endorsement" not in skill_text.lower() and
                            "Endorsed" not in skill_text and
                            skill_text != "Connect" and
                            skill_text != "Message" and
                            "Visit our" not in skill_text and
                            "Go to your" not in skill_text):
                            
                            skills.append(skill_text)
                            print(f"   {skill_text}")
                            
                except:
                    continue
            
            print(f"  Total skills extracted: {len(skills)}")
            return skills
                    
        except Exception as e:
            print(f"   Could not extract skills: {e}")
            
        return skills

    def _extract_activities(self, profile_url: str) -> List[Dict]:
        """Extract activities from recent-activity page"""
        activities = []
        
        try:
            self.driver.get(f"{profile_url}/recent-activity/all/")
            time.sleep(15)
            self.scroll_to_bottom(pause_time=3, max_scrolls=5)
            time.sleep(7)
            
            # Try multiple selectors for posts
            post_elements = self.driver.find_elements(By.CSS_SELECTOR, "li.profile-creator-shared-feed-update__container")
            
            if not post_elements:
                post_elements = self.driver.find_elements(By.CSS_SELECTOR, "div.feed-shared-update-v2")
            
            if not post_elements:
                post_elements = self.driver.find_elements(By.CSS_SELECTOR, "li.profile-creator-shared-feed-update__mini-container")
            
            print(f"  Found {len(post_elements)} activity items")
            
            for post in post_elements[:10]:
                try:
                    activity_data = {}
                    
                    # Content text
                    try:
                        content_el = post.find_element(By.CSS_SELECTOR, "span.break-words")
                        activity_data['content'] = content_el.text[:200]
                    except:
                        try:
                            content_el = post.find_element(By.CSS_SELECTOR, "div.feed-shared-update-v2__description-wrapper")
                            activity_data['content'] = content_el.text[:200]
                        except:
                            activity_data['content'] = ""
                    
                    # Engagement
                    try:
                        counts = post.find_elements(By.CSS_SELECTOR, "span.social-details-social-counts__reactions-count")
                        if counts:
                            activity_data['engagement'] = counts[0].text
                        else:
                            activity_data['engagement'] = "0"
                    except:
                        activity_data['engagement'] = "0"
                    
                    activity_data['type'] = "post"
                    
                    if activity_data.get('content'):
                        activities.append(activity_data)
                        
                except:
                    continue
                    
        except Exception as e:
            print(f" Could not extract activities: {e}")
            
        return activities

    def _extract_connections(self) -> List[str]:
        """Extract connection count"""
        connections = []
        
        try:
            header_text = self.driver.find_element(By.CSS_SELECTOR, "ul.pv-top-card--list").text
            if "connections" in header_text:
                connections.append(header_text)
        except:
            pass
            
        return connections

    def discover_random_profiles(self, search_query: str = "Data Scientist", num_profiles: int = 10) -> List[str]:
        """Discover random profiles through LinkedIn search"""
        print(f"\n{'='*60}")
        print(f"DISCOVERING PROFILES: '{search_query}'")
        print(f"{'='*60}")
        
        profile_urls = []
        seen_urls = set()
        
        try:
            search_url = f"https://www.linkedin.com/search/results/people/?keywords={search_query.replace(' ', '%20')}"
            print(f"  Navigating to: {search_url}")
            
            self.driver.get(search_url)
            time.sleep(5)
            
            print("  Scrolling to load more results...")
            for scroll in range(5):
                self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(2)
            
            # Find all links
            all_links = self.driver.find_elements(By.TAG_NAME, "a")
            
            for link in all_links:
                if len(profile_urls) >= num_profiles:
                    break
                    
                try:
                    href = link.get_attribute('href')
                    if (href and 
                        'linkedin.com/in/' in href and 
                        '/search/' not in href and
                        '/messaging/' not in href and
                        '/mynetwork/' not in href and
                        '/feed/' not in href):
                        
                        clean_url = href.split('?')[0].rstrip('/')
                        parts = clean_url.split('/in/')
                        
                        if len(parts) == 2 and len(parts[1]) > 2:
                            if clean_url not in seen_urls:
                                profile_urls.append(clean_url)
                                seen_urls.add(clean_url)
                                print(f"  Found: {clean_url}")
                                
                except:
                    continue
            
            print(f"\n Discovered {len(profile_urls)} unique profiles for '{search_query}'")
            
        except Exception as e:
            print(f" Error discovering profiles: {e}")
            
        return profile_urls

    def discover_from_profile_connections(self, seed_profile_url: str, num_profiles: int = 10) -> List[str]:
        """Discover profiles from a seed profile's connections/network"""
        print(f"\n{'='*60}")
        print(f"DISCOVERING FROM NETWORK: {seed_profile_url}")
        print(f"{'='*60}")
        
        profile_urls = []
        
        try:
            self.driver.get(seed_profile_url)
            time.sleep(3)
            
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2)
            
            profile_links = self.driver.find_elements(By.CSS_SELECTOR, "a[href*='/in/']")
            seen_urls = set()
            
            for link in profile_links:
                try:
                    href = link.get_attribute('href')
                    if href and '/in/' in href and href != seed_profile_url:
                        clean_url = href.split('?')[0].rstrip('/')
                        if clean_url not in seen_urls and len(profile_urls) < num_profiles:
                            profile_urls.append(clean_url)
                            seen_urls.add(clean_url)
                            print(f"  Found: {clean_url}")
                except:
                    continue
                    
        except Exception as e:
            print(f" Error discovering from network: {e}")
            
        return profile_urls

    def discover_profiles_multi_strategy(self,
                                        search_queries: List[str] = None,
                                        seed_profile: str = None,
                                        total_profiles: int = 10) -> List[str]:
        """Discover profiles using multiple strategies"""
        if search_queries is None:
            search_queries = ["Data Scientist", "Software Engineer"]
        
        all_profiles = []
        seen_urls = set()
        
        # Strategy 1: Search
        profiles_per_query = max(3, total_profiles // len(search_queries))
        
        for query in search_queries:
            if len(all_profiles) >= total_profiles:
                break
                
            profiles = self.discover_random_profiles(query, profiles_per_query * 2)
            for profile in profiles:
                if profile not in seen_urls and len(all_profiles) < total_profiles:
                    all_profiles.append(profile)
                    seen_urls.add(profile)
                    
            time.sleep(3)
        
        # Strategy 2: My Network
        if len(all_profiles) < total_profiles:
            network_profiles = self.discover_from_mynetwork(total_profiles - len(all_profiles))
            for profile in network_profiles:
                if profile not in seen_urls and len(all_profiles) < total_profiles:
                    all_profiles.append(profile)
                    seen_urls.add(profile)
        
        # Strategy 3: Fallback
        if len(all_profiles) < total_profiles:
            fallback_profiles = [
                "https://www.linkedin.com/in/satyanadella",
                "https://www.linkedin.com/in/jeffweiner08",
                "https://www.linkedin.com/in/reidhoffman"
            ]
            for profile in fallback_profiles:
                if profile not in seen_urls and len(all_profiles) < total_profiles:
                    all_profiles.append(profile)
                    seen_urls.add(profile)
        
        print(f"\n{'='*60}")
        print(f"DISCOVERY COMPLETE: {len(all_profiles)} UNIQUE profiles")
        print(f"{'='*60}")
        
        return all_profiles

    def discover_from_mynetwork(self, num_profiles: int = 10) -> List[str]:
        """Discover profiles from My Network page"""
        print(f"\n{'='*60}")
        print(f"DISCOVERING FROM MY NETWORK")
        print(f"{'='*60}")
        
        profile_urls = []
        
        try:
            self.driver.get("https://www.linkedin.com/mynetwork/")
            time.sleep(5)
            
            for scroll in range(5):
                self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(2)
            
            all_links = self.driver.find_elements(By.TAG_NAME, "a")
            seen_urls = set()
            
            for link in all_links:
                if len(profile_urls) >= num_profiles:
                    break
                    
                try:
                    href = link.get_attribute('href')
                    if href and 'linkedin.com/in/' in href and '/search/' not in href:
                        clean_url = href.split('?')[0].rstrip('/')
                        if clean_url not in seen_urls:
                            profile_urls.append(clean_url)
                            seen_urls.add(clean_url)
                            print(f"   Found: {clean_url}")
                except:
                    continue
                    
        except Exception as e:
            print(f" Error discovering from network: {e}")
            
        return profile_urls

    def scrape_profiles(self, profile_urls: List[str]) -> List[Profile]:
        """Scrape multiple profiles"""
        profiles = []
        
        print("\n" + "="*60)
        print("STARTING PROFILE EXTRACTION")
        print("="*60)
        
        for i, url in enumerate(profile_urls, 1):
            print(f"\n[{i}/{len(profile_urls)}]")
            profile = self.extract_profile(url)
            
            if profile:
                profiles.append(profile)
            else:
                print(f"   Failed to extract profile from {url}")
            
            # Rate limiting
            time.sleep(self.rate_limit_delay)
        
        return profiles

    def save_to_json(self, profiles: List[Profile], filename: str):
        """Save profiles to JSON file"""
        data = [asdict(profile) for profile in profiles]
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        print(f"\n Saved {len(profiles)} profiles to {filename}")

    def save_to_dataframe(self, profiles: List[Profile]) -> pd.DataFrame:
        """Convert profiles to pandas DataFrame"""
        data = []
        
        for profile in profiles:
            row = {
                'profile_id': profile.profile_id,
                'name': profile.name,
                'headline': profile.headline,
                'location': profile.location,
                'num_experiences': len(profile.experience),
                'num_education': len(profile.education),
                'num_skills': len(profile.skills),
                'num_activities': len(profile.activities),
                'top_skills': ', '.join(profile.skills[:5]) if profile.skills else ""
            }
            data.append(row)
        
        return pd.DataFrame(data)

    def close(self):
        """Close the browser"""
        if self.driver:
            self.driver.quit()
            print("\n✓ Browser closed")


def main():
    """Main execution function"""


    #Enter your email and Pass
    # ============================================
    LINKEDIN_EMAIL = ""  
    LINKEDIN_PASSWORD = "" 
    # ============================================
    
    # Automatic configuration
    NUM_PROFILES = 10
    search_queries = [
        "Data Scientist",
        "Machine Learning Engineer",
        "Software Engineer",
        "Data Engineer",
        "AI Researcher"
    ]
    
    scraper = LinkedInScraper(
        email=LINKEDIN_EMAIL,
        password=LINKEDIN_PASSWORD,
        headless=False
    )
    
    try:
        scraper.start_driver()
        
        if not scraper.login():
            print("✗ Failed to login. Please check your credentials.")
            return []
        
        # Check if still logged in
        try:
            current_url = scraper.driver.current_url
            print(f"Session active. Current page: {current_url[:50]}...")
        except:
            print("Browser session lost. Restarting...")
            scraper.close()
            scraper.start_driver()
            if not scraper.login():
                return []
        
        print("\n AUTOMATIC MODE: Discovering random profiles...")
        profile_urls = scraper.discover_profiles_multi_strategy(
            search_queries=search_queries,
            seed_profile=None,
            total_profiles=NUM_PROFILES
        )
        
        if not profile_urls:
            print("No profiles discovered. Please check your internet connection.")
            return []
        
        print(f"\n Will scrape {len(profile_urls)} profiles")
        
        # Scrape all discovered profiles
        print("\n" + "="*60)
        print("STARTING PROFILE SCRAPING")
        print("="*60)
        
        profiles = scraper.scrape_profiles(profile_urls)
        
        if profiles:
            scraper.save_to_json(profiles, 'profiles.json')
            
            df = scraper.save_to_dataframe(profiles)
            df.to_csv('profiles.csv', index=False)
            print(f"✓ Saved DataFrame to profiles.csv")
            
            print("\n" + "="*60)
            print("EXTRACTION COMPLETED")
            print("="*60)
            print(f" Successfully extracted {len(profiles)} profiles")
            print(f" Total skills collected: {sum(len(p.skills) for p in profiles)}")
            print(f" Total experience entries: {sum(len(p.experience) for p in profiles)}")
        else:
            print("\n No profiles were extracted")
            
    finally:
        scraper.close()
        
    return profiles if profiles else []


if __name__ == "__main__":
    profiles = main()
