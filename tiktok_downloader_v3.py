import requests
import re
import os
import json
import time
from urllib.parse import quote

class TikTokDownloaderV3:
    """
    TikTok Downloader with multiple working API methods (2024/2025)
    """
    def __init__(self):
        self.session = requests.Session()
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        }
        
    def extract_video_id(self, url):
        """Extract video ID from TikTok URL"""
        patterns = [
            r'video/(\d+)',
            r'/v/(\d+)',
            r'tiktok\.com/@[\w.-]+/video/(\d+)',
            r'photo/(\d+)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        
        return None
    
    def clean_url(self, url):
        """Clean TikTok URL"""
        # Remove query parameters
        if '?' in url:
            url = url.split('?')[0]
        return url.strip()
    
    def method_tiksave_api(self, url):
        """Method 1: Using TikSave API"""
        try:
            print("   🔄 Trying TikSave API...")
            
            api_url = "https://tiksave.up.railway.app/api/download"
            
            payload = {
                "url": url
            }
            
            headers = self.headers.copy()
            headers['Content-Type'] = 'application/json'
            
            response = self.session.post(api_url, json=payload, headers=headers, timeout=20)
            
            if response.status_code == 200:
                data = response.json()
                
                if data.get('status') == 'success' or data.get('code') == 0:
                    result = data.get('data', {})
                    
                    # Try different keys for video URL
                    video_url = None
                    if 'play' in result:
                        video_url = result['play']
                    elif 'download_url' in result:
                        video_url = result['download_url']
                    elif 'hdplay' in result:
                        video_url = result['hdplay']
                    elif 'video' in result:
                        video_url = result['video']
                    
                    title = result.get('title', 'video')
                    
                    if video_url:
                        print(f"   ✅ Success with TikSave API")
                        return video_url, title
            
            return None, None
            
        except Exception as e:
            print(f"   ❌ TikSave API error: {e}")
            return None, None
    
    def method_snapsave_api(self, url):
        """Method 2: Using SnapSave style API"""
        try:
            print("   🔄 Trying SnapSave style API...")
            
            api_url = "https://snapsave.app/action.php"
            
            payload = {
                'url': url,
                'lang': 'en'
            }
            
            headers = self.headers.copy()
            headers['Content-Type'] = 'application/x-www-form-urlencoded'
            headers['Origin'] = 'https://snapsave.app'
            headers['Referer'] = 'https://snapsave.app/'
            
            response = self.session.post(api_url, data=payload, headers=headers, timeout=20)
            
            if response.status_code == 200:
                html = response.text
                
                # Extract download URL from response
                # Look for HD or SD video links
                patterns = [
                    r'href="([^"]+)"[^>]*>Download Server \d+ \(HD\)',
                    r'href="([^"]+)"[^>]*>Download Server \d+',
                    r'<a[^>]+href="([^"]+)"[^>]*>\s*Download\s*</a>',
                ]
                
                for pattern in patterns:
                    matches = re.findall(pattern, html, re.IGNORECASE)
                    if matches:
                        # Filter out non-video URLs
                        for match in matches:
                            if 'http' in match and not match.startswith('javascript'):
                                print(f"   ✅ Success with SnapSave API")
                                return match, 'video'
            
            return None, None
            
        except Exception as e:
            print(f"   ❌ SnapSave API error: {e}")
            return None, None
    
    def method_tikmate_api(self, url):
        """Method 3: Using TikMate API"""
        try:
            print("   🔄 Trying TikMate API...")
            
            api_url = "https://api.tikmate.app/api/lookup"
            
            payload = {
                "url": url
            }
            
            headers = self.headers.copy()
            headers['Content-Type'] = 'application/json'
            
            response = self.session.post(api_url, json=payload, headers=headers, timeout=20)
            
            if response.status_code == 200:
                data = response.json()
                
                # Check for video URL in response
                if 'video' in data:
                    video_url = data['video']
                    title = data.get('title', 'video')
                    print(f"   ✅ Success with TikMate API")
                    return video_url, title
                elif 'token' in data:
                    # Need to make second request
                    token = data['token']
                    download_url = f"https://tikmate.app/download/{token}.mp4"
                    print(f"   ✅ Success with TikMate API")
                    return download_url, 'video'
            
            return None, None
            
        except Exception as e:
            print(f"   ❌ TikMate API error: {e}")
            return None, None
    
    def method_tikwm_api(self, url):
        """Method 4: Using TikWM API"""
        try:
            print("   🔄 Trying TikWM API...")
            
            api_url = "https://www.tikwm.com/api/"
            
            payload = {
                "url": url,
                "hd": 1
            }
            
            headers = self.headers.copy()
            
            response = self.session.post(api_url, data=payload, headers=headers, timeout=20)
            
            if response.status_code == 200:
                data = response.json()
                
                if data.get('code') == 0:
                    result = data.get('data', {})
                    
                    # Try HD first, then SD
                    video_url = None
                    if 'hdplay' in result and result['hdplay']:
                        video_url = result['hdplay']
                    elif 'play' in result and result['play']:
                        video_url = result['play']
                    
                    title = result.get('title', 'video')
                    
                    if video_url:
                        print(f"   ✅ Success with TikWM API")
                        return video_url, title
            
            return None, None
            
        except Exception as e:
            print(f"   ❌ TikWM API error: {e}")
            return None, None
    
    def method_musicaldown_api(self, url):
        """Method 5: Using MusicalDown API"""
        try:
            print("   🔄 Trying MusicalDown API...")
            
            # Step 1: Get session
            session_url = "https://musicaldown.com/"
            response = self.session.get(session_url, headers=self.headers, timeout=15)
            
            if response.status_code != 200:
                return None, None
            
            # Extract form data
            html = response.text
            
            # Step 2: Submit URL
            api_url = "https://musicaldown.com/download"
            
            payload = {
                'url': url,
            }
            
            headers = self.headers.copy()
            headers['Content-Type'] = 'application/x-www-form-urlencoded'
            headers['Origin'] = 'https://musicaldown.com'
            headers['Referer'] = 'https://musicaldown.com/'
            
            response = self.session.post(api_url, data=payload, headers=headers, timeout=20)
            
            if response.status_code == 200:
                html = response.text
                
                # Extract download URL
                patterns = [
                    r'href="([^"]+)"[^>]*>\s*Download HD Video',
                    r'href="([^"]+)"[^>]*>\s*Download Video',
                    r'<a[^>]+href="([^"]+)"[^>]*download[^>]*>',
                ]
                
                for pattern in patterns:
                    matches = re.findall(pattern, html, re.IGNORECASE)
                    if matches:
                        for match in matches:
                            if 'http' in match and not match.startswith('javascript'):
                                print(f"   ✅ Success with MusicalDown API")
                                return match, 'video'
            
            return None, None
            
        except Exception as e:
            print(f"   ❌ MusicalDown API error: {e}")
            return None, None
    
    def get_download_url(self, tiktok_url):
        """Try multiple methods to get download URL"""
        
        # Clean URL first
        clean_url = self.clean_url(tiktok_url)
        
        methods = [
            self.method_tikwm_api,
            self.method_tiksave_api,
            self.method_snapsave_api,
            self.method_tikmate_api,
            self.method_musicaldown_api,
        ]
        
        for method in methods:
            try:
                video_url, title = method(clean_url)
                
                if video_url:
                    return video_url, title
                    
            except Exception as e:
                continue
        
        return None, None
    
    def download_video(self, url, filename, max_retries=3):
        """Download video from URL"""
        for attempt in range(max_retries):
            try:
                print(f"📥 Downloading: {os.path.basename(filename)}")
                print(f"   Attempt {attempt + 1}/{max_retries}")
                
                headers = self.headers.copy()
                headers['Referer'] = 'https://www.tiktok.com/'
                
                response = self.session.get(url, headers=headers, stream=True, timeout=30, allow_redirects=True)
                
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
                                    percent = int(100 * downloaded / total_size)
                                    print(f"\r   [{'=' * done}{' ' * (50-done)}] {percent}% ({downloaded}/{total_size} bytes)", end='')
                    
                    print(f"\n✅ Downloaded successfully!")
                    
                    # Verify file size
                    file_size = os.path.getsize(filename)
                    if file_size > 1000:  # At least 1KB
                        return True
                    else:
                        print(f"❌ File too small ({file_size} bytes), might be invalid")
                        os.remove(filename)
                        
                else:
                    print(f"❌ Status code: {response.status_code}")
                    
            except Exception as e:
                print(f"❌ Download error: {e}")
                if attempt < max_retries - 1:
                    print(f"🔄 Retrying in 3 seconds...")
                    time.sleep(3)
        
        return False
    
    def sanitize_filename(self, filename):
        """Sanitize filename"""
        filename = re.sub(r'[<>:"/\\|?*]', '', filename)
        filename = filename.strip()
        if len(filename) > 100:
            filename = filename[:100]
        return filename if filename else 'video'
    
    def download_bulk(self, url_list_file, output_folder='downloads'):
        """Download multiple videos from URL list"""
        
        # Create output folder
        if not os.path.exists(output_folder):
            os.makedirs(output_folder)
            print(f"📁 Created folder: {output_folder}\n")
        
        # Read URLs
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
            print(f"\n{'='*70}")
            print(f"Processing {idx}/{len(urls)}")
            print(f"URL: {url}")
            print('='*70)
            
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
                
                print(f"✅ Found download URL")
                
                # Create filename
                safe_title = self.sanitize_filename(title) if title else 'video'
                filename = os.path.join(output_folder, f"{video_id}_{safe_title[:50]}.mp4")
                
                # If file exists, skip
                if os.path.exists(filename):
                    print(f"⏭️  File already exists, skipping...")
                    success_count += 1
                    continue
                
                # Download
                if self.download_video(download_url, filename):
                    success_count += 1
                else:
                    failed_urls.append(url)
                    # Try to remove failed file
                    if os.path.exists(filename):
                        os.remove(filename)
                
                # Wait between downloads
                if idx < len(urls):
                    wait_time = 2
                    print(f"⏳ Waiting {wait_time} seconds...")
                    time.sleep(wait_time)
                    
            except KeyboardInterrupt:
                print("\n\n⚠️  Interrupted by user!")
                break
            except Exception as e:
                print(f"❌ Error: {e}")
                failed_urls.append(url)
        
        # Summary
        print(f"\n{'='*70}")
        print("📊 DOWNLOAD SUMMARY")
        print('='*70)
        print(f"✅ Success: {success_count}/{len(urls)}")
        print(f"❌ Failed: {len(failed_urls)}/{len(urls)}")
        print(f"📁 Files saved to: {os.path.abspath(output_folder)}")
        
        if failed_urls:
            print(f"\n❌ Failed URLs ({len(failed_urls)}):")
            for url in failed_urls[:10]:  # Show first 10
                print(f"  - {url}")
            if len(failed_urls) > 10:
                print(f"  ... and {len(failed_urls) - 10} more")
            
            # Save failed URLs
            failed_file = 'failed_urls.txt'
            with open(failed_file, 'w', encoding='utf-8') as f:
                f.write('\n'.join(failed_urls))
            print(f"\n💾 All failed URLs saved to: {failed_file}")


def main():
    print("="*70)
    print("🎵 TikTok Bulk Downloader V3 (No Watermark)")
    print("="*70)
    print("Using 5 different API methods for maximum success rate!")
    print()
    
    downloader = TikTokDownloaderV3()
    
    # Check list.txt
    if not os.path.exists('list.txt'):
        print("❌ File 'list.txt' not found!")
        print("\n📝 Create 'list.txt' and add TikTok URLs (one per line)")
        print("\nExample:")
        print("https://www.tiktok.com/@username/video/1234567890")
        print("https://www.tiktok.com/@username/video/0987654321")
        return
    
    # Start download
    try:
        downloader.download_bulk('list.txt', output_folder='downloads')
        print("\n✨ All done!")
    except KeyboardInterrupt:
        print("\n\n⚠️  Process interrupted by user!")
    except Exception as e:
        print(f"\n❌ Fatal error: {e}")


if __name__ == "__main__":
    main()

