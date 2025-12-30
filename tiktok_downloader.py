import requests
import re
import os
import json
from urllib.parse import urlparse, parse_qs
import time

class TikTokDownloader:
    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Cache-Control': 'max-age=0'
        }
        
    def extract_video_id(self, url):
        """Extract video ID from TikTok URL"""
        patterns = [
            r'video/(\d+)',
            r'/v/(\d+)',
            r'tiktok\.com/@[\w.-]+/video/(\d+)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        
        return None
    
    def get_video_info(self, video_id):
        """Get video information from TikTok API"""
        try:
            # Method 1: Using TikTok's OEmbed API
            api_url = f"https://www.tiktok.com/oembed?url=https://www.tiktok.com/video/{video_id}"
            response = requests.get(api_url, headers=self.headers, timeout=10)
            
            if response.status_code == 200:
                return response.json()
            
            return None
        except Exception as e:
            print(f"Error getting video info: {e}")
            return None
    
    def get_download_url(self, tiktok_url):
        """Get download URL without watermark using multiple methods"""
        try:
            # Method 1: Using TikTok API directly
            video_id = self.extract_video_id(tiktok_url)
            if not video_id:
                print("❌ Tidak dapat extract video ID dari URL")
                return None
            
            # Try multiple API endpoints
            apis = [
                f"https://api16-normal-c-useast1a.tiktokv.com/aweme/v1/feed/?aweme_id={video_id}",
                f"https://api.tiktokv.com/aweme/v1/feed/?aweme_id={video_id}",
            ]
            
            for api_url in apis:
                try:
                    response = requests.get(api_url, headers=self.headers, timeout=10)
                    if response.status_code == 200:
                        data = response.json()
                        
                        if 'aweme_list' in data and len(data['aweme_list']) > 0:
                            video_data = data['aweme_list'][0]
                            
                            # Try to get download URL without watermark
                            if 'video' in video_data:
                                video_info = video_data['video']
                                
                                # Priority: download_addr > play_addr
                                if 'download_addr' in video_info and 'url_list' in video_info['download_addr']:
                                    return video_info['download_addr']['url_list'][0]
                                elif 'play_addr' in video_info and 'url_list' in video_info['play_addr']:
                                    return video_info['play_addr']['url_list'][0]
                except Exception as e:
                    continue
            
            # Method 2: Using web scraping method
            return self.get_download_url_web(tiktok_url, video_id)
            
        except Exception as e:
            print(f"Error: {e}")
            return None
    
    def get_download_url_web(self, tiktok_url, video_id):
        """Alternative method using web scraping"""
        try:
            # Get the page content
            response = requests.get(tiktok_url, headers=self.headers, timeout=15)
            
            if response.status_code != 200:
                return None
            
            html = response.text
            
            # Try to find video URL in the page source
            # Method 1: Look for playAddr in JSON data
            pattern = r'"playAddr":"([^"]+)"'
            matches = re.findall(pattern, html)
            
            if matches:
                # Decode the URL
                video_url = matches[0].replace('\\u002F', '/')
                return video_url
            
            # Method 2: Look for downloadAddr
            pattern = r'"downloadAddr":"([^"]+)"'
            matches = re.findall(pattern, html)
            
            if matches:
                video_url = matches[0].replace('\\u002F', '/')
                return video_url
            
            return None
            
        except Exception as e:
            print(f"Error in web scraping: {e}")
            return None
    
    def download_video(self, url, filename, max_retries=3):
        """Download video from URL"""
        for attempt in range(max_retries):
            try:
                print(f"📥 Downloading: {filename} (Attempt {attempt + 1}/{max_retries})")
                
                # Update headers for video download
                download_headers = self.headers.copy()
                download_headers['Referer'] = 'https://www.tiktok.com/'
                
                response = requests.get(url, headers=download_headers, stream=True, timeout=30)
                
                if response.status_code == 200:
                    total_size = int(response.headers.get('content-length', 0))
                    
                    with open(filename, 'wb') as f:
                        if total_size == 0:
                            f.write(response.content)
                        else:
                            downloaded = 0
                            for chunk in response.iter_content(chunk_size=8192):
                                if chunk:
                                    f.write(chunk)
                                    downloaded += len(chunk)
                                    done = int(50 * downloaded / total_size)
                                    print(f"\r[{'=' * done}{' ' * (50-done)}] {downloaded}/{total_size} bytes", end='')
                    
                    print(f"\n✅ Berhasil: {filename}")
                    return True
                else:
                    print(f"❌ Status code: {response.status_code}")
                    
            except Exception as e:
                print(f"❌ Error: {e}")
                if attempt < max_retries - 1:
                    print(f"🔄 Retrying in 2 seconds...")
                    time.sleep(2)
        
        return False
    
    def download_bulk(self, url_list_file, output_folder='downloads'):
        """Download multiple videos from URL list"""
        # Create output folder
        if not os.path.exists(output_folder):
            os.makedirs(output_folder)
            print(f"📁 Created folder: {output_folder}")
        
        # Read URLs from file
        try:
            with open(url_list_file, 'r', encoding='utf-8') as f:
                urls = [line.strip() for line in f if line.strip()]
        except FileNotFoundError:
            print(f"❌ File not found: {url_list_file}")
            return
        
        print(f"📋 Found {len(urls)} URLs to download\n")
        
        success_count = 0
        failed_urls = []
        
        for idx, url in enumerate(urls, 1):
            print(f"\n{'='*60}")
            print(f"Processing {idx}/{len(urls)}: {url}")
            print('='*60)
            
            try:
                # Extract video ID for filename
                video_id = self.extract_video_id(url)
                if not video_id:
                    print("❌ Invalid TikTok URL")
                    failed_urls.append(url)
                    continue
                
                # Get download URL
                print("🔍 Getting download URL...")
                download_url = self.get_download_url(url)
                
                if not download_url:
                    print("❌ Could not get download URL")
                    failed_urls.append(url)
                    continue
                
                # Download video
                filename = os.path.join(output_folder, f"tiktok_{video_id}.mp4")
                
                if os.path.exists(filename):
                    print(f"⏭️  File already exists: {filename}")
                    success_count += 1
                    continue
                
                if self.download_video(download_url, filename):
                    success_count += 1
                else:
                    failed_urls.append(url)
                
                # Wait between downloads to avoid rate limiting
                if idx < len(urls):
                    time.sleep(2)
                    
            except Exception as e:
                print(f"❌ Error processing URL: {e}")
                failed_urls.append(url)
        
        # Summary
        print(f"\n{'='*60}")
        print("📊 SUMMARY")
        print('='*60)
        print(f"✅ Success: {success_count}/{len(urls)}")
        print(f"❌ Failed: {len(failed_urls)}/{len(urls)}")
        
        if failed_urls:
            print("\n❌ Failed URLs:")
            for url in failed_urls:
                print(f"  - {url}")
            
            # Save failed URLs to file
            with open('failed_urls.txt', 'w', encoding='utf-8') as f:
                f.write('\n'.join(failed_urls))
            print(f"\n💾 Failed URLs saved to: failed_urls.txt")


def main():
    print("="*60)
    print("🎵 TikTok Bulk Downloader (No Watermark)")
    print("="*60)
    print()
    
    downloader = TikTokDownloader()
    
    # Check if list.txt exists
    if not os.path.exists('list.txt'):
        print("❌ File 'list.txt' not found!")
        print("📝 Please create 'list.txt' and add TikTok URLs (one per line)")
        print("\nExample content of list.txt:")
        print("https://www.tiktok.com/@username/video/1234567890")
        print("https://www.tiktok.com/@username/video/0987654321")
        return
    
    # Start bulk download
    downloader.download_bulk('list.txt', output_folder='downloads')
    
    print("\n✨ Done!")


if __name__ == "__main__":
    main()

