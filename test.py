import requests
import json
import sys

def scrape_kra_receipt(url, api_endpoint="https://etimsitax-scraper.onrender.com/scrape"):
    """
    Send a URL to the KRA scraper API and get the parsed data
    
    Args:
        url (str): The KRA URL to scrape (ETIMS or ITAX)
        api_endpoint (str): The scraper API endpoint
        
    Returns:
        dict: The parsed data from the receipt/invoice
    """
    payload = {"url": url}
    
    try:
        response = requests.post(api_endpoint, json=payload)
        response.raise_for_status()
        result = response.json()
        
        if result.get("success"):
            print(f"Successfully scraped {result.get('data_type')} from {url}")
            return result
        else:
            print(f"API returned an error: {result.get('error')}")
            return result
    except requests.exceptions.RequestException as e:
        print(f"API request error: {e}")
        return {
            "success": False,
            "error": str(e),
            "data_type": "error",
            "url": url,
            "data": {}
        }

def main():
    # Example URLs
    etims_url = "https://etims.kra.go.ke/common/link/etims/receipt/indexEtimsReceiptData?Data=P051644460I00IYWBVLX3XSITCYVU"
    itax_url = "https://itax.kra.go.ke/KRA-Portal/invoiceChk.htm?actionCode=loadPage&invoiceNo=0010195720000240721"
    
    # Use command line args if provided
    if len(sys.argv) > 1:
        if sys.argv[1] == 'etims':
            urls = [etims_url]
        elif sys.argv[1] == 'itax':
            urls = [itax_url]
        else:
            urls = [sys.argv[1]]
    else:
        urls = [etims_url, itax_url]
    
    for url in urls:
        if 'etims' in url:
            print("\n=== Testing ETIMS Receipt ===")
        else:
            print("\n=== Testing ITAX Invoice ===")
            
        result = scrape_kra_receipt(url)
        
        # Print the full result for debugging
        print("\nRaw API Response:")
        print(json.dumps(result, indent=2))
        
        if result.get("success"):
            data = result.get("data", {})
            print("\nExtracted Data:")
            for key, value in data.items():
                if key != 'items' and key != 'qr_code_base64':  # Skip long fields
                    print(f"  {key}: {value}")
            
            if 'items' in data:
                print(f"\n  Items: {len(data['items'])} found")
                for i, item in enumerate(data['items']):
                    print(f"    Item {i+1}: {item}")

if __name__ == "__main__":
    main()