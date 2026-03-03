#!/usr/bin/env python3
"""
Script to check if DNS CNAME is properly configured
"""

import subprocess
import sys

def check_dns(domain):
    """Check if DNS CNAME is configured"""
    
    print(f"Checking DNS configuration for: {domain}")
    print("-" * 50)
    
    # Check CNAME record
    command = f"nslookup -type=CNAME {domain}"
    
    try:
        result = subprocess.run(command, shell=True, capture_output=True, text=True)
        
        if "ghs.googlehosted.com" in result.stdout:
            print("✅ DNS CNAME is configured correctly!")
            print("✅ Points to: ghs.googlehosted.com")
            return True
        else:
            print("❌ DNS CNAME not found or incorrect")
            print("Expected: ghs.googlehosted.com")
            print("Actual output:")
            print(result.stdout)
            return False
            
    except Exception as e:
        print(f"❌ Error checking DNS: {e}")
        return False

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python check_dns.py your-subdomain.saiuniversity.edu.in")
        sys.exit(1)
    
    domain = sys.argv[1]
    
    if check_dns(domain):
        print("\n🎉 DNS is ready! You can now set up domain mapping in Google Cloud.")
    else:
        print("\n⏳ DNS not ready yet. Wait for domain admin to configure CNAME record.")