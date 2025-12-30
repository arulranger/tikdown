import requests
import re
import os
import json
from urllib.parse import quote
import time

class TikTokDownloaderV2:
    """
    Alternative TikTok Downloader using different methods
    """
    def __init__(self):
        self.session = requests.Session()
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': '*/*',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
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
    
    def method_1_tikwm(self, url):
        """Method 1: Using tikwm.com API"""
        try:
            api_url = "https://www.tikwm.com/api/"
            
            data = {
                "url": url,
                "hd": 1
            }
            
            response = self.session.post(api_url, data=data, headers=self.headers, timeout=15)
            
            if response.status_code == 200:
                result = response.json()
                
                if result.get('code') == 0:
                    data = result.get('data', {})
                    
                    # Try HD first, then SD
                    if 'hdplay' in data and data['hdplay']:
                        return data['hdplay'], data.get('title', 'video')
                    elif 'play' in data and data['play']:
                        return data['play'], data.get('title', 'video')
            
            return None, None
            
        except Exception as e:
            print(f"Method 1 error: {e}")
            return None, None
    
    def method_2_snaptik(self, url):
        """Method 2: Using SnapTik style scraping"""
        try:
            # Get video page
            response = self.session.get(url, headers=self.headers, timeout=15)
            
            if response.status_code != 200:
                return None, None
            
            html = response.text
            
            # Extract JSON data from script tag
            pattern = r'<script id="__UNIVERSAL_DATA_FOR_REHYDRATION__" type="application/json">(.*?)</script>'
            match = re.search(pattern, html, re.DOTALL)
            
            if match:
                json_str = match.group(1)
                data = json.loads(json_str)
                
                # Navigate through the JSON structure
                if '__DEFAULT_SCOPE__' in data:
                    scope = data['__DEFAULT_SCOPE__']
                    
                    # Try to find video data
                    if 'webapp.video-detail' in scope:
                        video_detail = scope['webapp.video-detail']
                        
                        if 'itemInfo' in video_detail and 'itemStruct' in video_detail['itemInfo']:
                            item = video_detail['itemInfo']['itemStruct']
                            
                            # Get video URL without watermark
                            if 'video' in item:
                                video_data = item['video']
                                
                                # Try downloadAddr first (no watermark)
                                if 'downloadAddr' in video_data:
                                    video_url = video_data['downloadAddr']
                                    title = item.get('desc', 'video')
                                    return video_url, title
                                
                                # Fallback to playAddr
                                if 'playAddr' in video_data:
                                    video_url = video_data['playAddr']
                                    title = item.get('desc', 'video')
                                    return video_url, title
            
            return None, None
            
        except Exception as e:
            print(f"Method 2 error: {e}")
            return None, None
    
    def method_3_direct_api(self, url):
        """Method 3: Direct TikTok API call"""
        try:
            video_id = self.extract_video_id(url)
            if not video_id:
                return None, None
            
            # TikTok API endpoint
            api_url = f"https://api16-normal-c-useast1a.tiktokv.com/aweme/v1/feed/?aweme_id={video_id}"
            
            headers = self.headers.copy()
            headers['Host'] = 'api16-normal-c-useast1a.tiktokv.com'
            
            response = self.session.get(api_url, headers=headers, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                
                if 'aweme_list' in data and len(data['aweme_list']) > 0:
                    item = data['aweme_list'][0]
                    
                    if 'video' in item:
                        video_data = item['video']
                        title = item.get('desc', 'video')
                        
                        # Try download_addr (no watermark)
                        if 'download_addr' in video_data and 'url_list' in video_data['download_addr']:
                            return video_data['download_addr']['url_list'][0], title
                        
                        # Fallback to play_addr
                        if 'play_addr' in video_data and 'url_list' in video_data['play_addr']:
                            return video_data['play_addr']['url_list'][0], title
            
            return None, None
            
        except Exception as e:
            print(f"Method 3 error: {e}")
            return None, None
    
    def method_4_ssstik(self, url):
        """Method 4: Using SSSTik API style"""
        try:
            # Step 1: Get token from ssstik-like service
            tt_url = "https://ssstik.io/abc?url=dl"
            
            payload = {
                'id': url,
                'locale': 'en',
                'tt': 'dmF1cw'
            }
            
            headers = self.headers.copy()
            headers['Content-Type'] = 'application/x-www-form-urlencoded; charset=UTF-8'
            headers['Origin'] = 'https://ssstik.io'
            headers['Referer'] = 'https://ssstik.io/'
            headers['HX-Request'] = 'true'
            headers['HX-Target'] = 'target'
            headers['HX-Current-URL'] = 'https://ssstik.io/en'
            
            response = self.session.post(tt_url, data=payload, headers=headers, timeout=15)
            
            if response.status_code == 200:
                html = response.text
                
                # Extract download link without watermark
                # Look for "without watermark" link
                pattern = r'<a[^>]*href="([^"]*)"[^>]*>.*?without watermark.*?</a>'
                match = re.search(pattern, html, re.IGNORECASE | re.DOTALL)
                
                if match:
                    download_url = match.group(1)
                    return download_url, 'video'
                
                # Alternative pattern
                pattern = r'<a[^>]*class="[^"]*download[^"]*"[^>]*href="([^"]*)"'
                matches = re.findall(pattern, html, re.IGNORECASE)
                
                if matches:
                    return matches[0], 'video'
            
            return None, None
            
        except Exception as e:
            print(f"Method 4 error: {e}")
            return None, None
    
    def get_download_url(self, tiktok_url):
        """Try multiple methods to get download URL"""
        methods = [
            ("TikWM API", self.method_1_tikwm),
            ("Page Scraping", self.method_2_snaptik),
            ("Direct API", self.method_3_direct_api),
            ("SSSTik Style", self.method_4_ssstik),
        ]
        
        for method_name, method_func in methods:
            try:
                print(f"   🔄 Trying {method_name}...")
                video_url, title = method_func(tiktok_url)
                
                if video_url:
                    print(f"   ✅ Success with {method_name}")
                    return video_url, title
                    
            except Exception as e:
                print(f"   ❌ {method_name} failed: {e}")
                continue
        
        return None, None
    
    def download_video(self, url, filename, max_retries=3):
        """Download video from URL"""
        for attempt in range(max_retries):
            try:
                print(f"📥 Downloading: {filename} (Attempt {attempt + 1}/{max_retries})")
                
                headers = self.headers.copy()
                headers['Referer'] = 'https://www.tiktok.com/'
                headers['Range'] = 'bytes=0-'
                
                response = self.session.get(url, headers=headers, stream=True, timeout=30)
                
                if response.status_code in [200, 206]:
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
                    print(f"🔄 Retrying in 3 seconds...")
                    time.sleep(3)
        
        return False
    
    def sanitize_filename(self, filename):
        """Sanitize filename to remove invalid characters"""
        # Remove invalid characters
        filename = re.sub(r'[<>:"/\\|?*]', '', filename)
        # Limit length
        if len(filename) > 100:
            filename = filename[:100]
        return filename
    
    def download_bulk(self, url_list_file, output_folder='downloads'):
        """Download multiple videos from URL list"""
        # Create output folder
        if not os.path.exists(output_folder):
            os.makedirs(output_folder)
            print(f"📁 Created folder: {output_folder}")
        
        # Read URLs from file
        try:
            with open(url_list_file, 'r', encoding='utf-8') as f:
                urls = [line.strip() for line in f if line.strip() and not line.startswith('#')]
        except FileNotFoundError:
            print(f"❌ File not found: {url_list_file}")
            return
        
        print(f"📋 Found {len(urls)} URLs to download\n")
        
        success_count = 0
        failed_urls = []
        
        for idx, url in enumerate(urls, 1):
            print(f"\n{'='*60}")
            print(f"Processing {idx}/{len(urls)}")
            print(f"URL: {url}")
            print('='*60)
            
            try:
                # Extract video ID
                video_id = self.extract_video_id(url)
                if not video_id:
                    print("❌ Invalid TikTok URL")
                    failed_urls.append(url)
                    continue
                
                # Get download URL
                print("🔍 Getting download URL...")
                download_url, title = self.get_download_url(url)
                
                if not download_url:
                    print("❌ Could not get download URL from any method")
                    failed_urls.append(url)
                    continue
                
                # Create filename
                safe_title = self.sanitize_filename(title) if title else 'video'
                filename = os.path.join(output_folder, f"{video_id}_{safe_title[:50]}.mp4")
                
                # Check if already downloaded
                if os.path.exists(filename):
                    print(f"⏭️  File already exists: {filename}")
                    success_count += 1
                    continue
                
                # Download
                if self.download_video(download_url, filename):
                    success_count += 1
                else:
                    failed_urls.append(url)
                
                # Wait between downloads
                if idx < len(urls):
                    wait_time = 3
                    print(f"⏳ Waiting {wait_time} seconds before next download...")
                    time.sleep(wait_time)
                    
            except Exception as e:
                print(f"❌ Error processing URL: {e}")
                failed_urls.append(url)
        
        # Summary
        print(f"\n{'='*60}")
        print("📊 DOWNLOAD SUMMARY")
        print('='*60)
        print(f"✅ Success: {success_count}/{len(urls)}")
        print(f"❌ Failed: {len(failed_urls)}/{len(urls)}")
        print(f"📁 Downloaded to: {output_folder}")
        
        if failed_urls:
            print("\n❌ Failed URLs:")
            for url in failed_urls:
                print(f"  - {url}")
            
            # Save failed URLs
            failed_file = 'failed_urls.txt'
            with open(failed_file, 'w', encoding='utf-8') as f:
                f.write('\n'.join(failed_urls))
            print(f"\n💾 Failed URLs saved to: {failed_file}")


def main():
    print("="*60)
    print("🎵 TikTok Bulk Downloader V2 (No Watermark)")
    print("="*60)
    print("Multiple methods for better success rate!")
    print()
    
    downloader = TikTokDownloaderV2()
    
    # Check if list.txt exists
    if not os.path.exists('list.txt'):
        print("❌ File 'list.txt' not found!")
        print("📝 Please create 'list.txt' and add TikTok URLs (one per line)")
        print("\nExample:")
        print("https://www.tiktok.com/@username/video/1234567890")
        return
    
    # Start download
    downloader.download_bulk('list.txt', output_folder='downloads')
    
    print("\n✨ All done!")


if __name__ == "__main__":
    main()

