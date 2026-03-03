#!/usr/bin/env python3
"""
Check current IP addresses for Cloud Run service
"""
import subprocess
import json

def get_cloud_run_ips():
    try:
        # Get service details
        result = subprocess.run([
            'gcloud', 'run', 'services', 'describe', 'mysaiu-app',
            '--region=us-central1',
            '--format=json'
        ], capture_output=True, text=True, check=True)
        
        service_data = json.loads(result.stdout)
        url = service_data.get('status', {}).get('url', '')
        
        print(f"Current Cloud Run URL: {url}")
        
        # Extract domain from URL
        if url.startswith('https://'):
            domain = url[8:]  # Remove https://
            print(f"Domain: {domain}")
            
            # Use nslookup to get IP addresses
            try:
                result = subprocess.run(['nslookup', domain], 
                                      capture_output=True, text=True, check=True)
                print(f"\nDNS Lookup Results:")
                print(result.stdout)
            except subprocess.CalledProcessError as e:
                print(f"DNS lookup failed: {e}")
                
    except subprocess.CalledProcessError as e:
        print(f"Error getting Cloud Run service info: {e}")
        print("Make sure you're authenticated with gcloud")

if __name__ == "__main__":
    get_cloud_run_ips()