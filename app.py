from flask import Flask, request, jsonify
from flask_cors import CORS
import requests
from bs4 import BeautifulSoup
import json
import re
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, 
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Configure CORS
CORS(app, 
     origins=["https://scanner-pwa-production.up.railway.app", "http://localhost:3000", "https://bcl-scanner-app.vercel.app"],
     methods=["GET", "POST", "OPTIONS"],
     allow_headers=["Content-Type", "Authorization"])

def scrape_etims_receipt(url):
    """Scrape data from an ETIMS receipt URL - ignoring item details"""
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        response = requests.get(url, timeout=15, headers=headers)
        response.raise_for_status()
    except requests.exceptions.RequestException as e:
        logger.error(f"Failed to fetch ETIMS URL: {e}")
        return {"error": f"Failed to fetch URL: {str(e)}"}
    
    # Parse the HTML content
    soup = BeautifulSoup(response.text, 'html.parser')
    
    # Initialize a dictionary to store the receipt data
    receipt_data = {}
    
    try:
        # Extract all text from the receipt
        receipt_text = soup.get_text()
        
        # Extract company information (based on image 2)
        company_match = re.search(r'^\s*(.*?)\s*\n\s*PIN\s*:\s*(.*?)\s*$', receipt_text, re.MULTILINE)
        if company_match:
            receipt_data['company_name'] = company_match.group(1).strip()
            receipt_data['pin'] = company_match.group(2).strip()
        
        # Extract invoice number
        invoice_match = re.search(r'Invoice Number\s*:\s*(.*?)\s*$', receipt_text, re.MULTILINE)
        if invoice_match:
            receipt_data['invoice_number'] = invoice_match.group(1).strip()
        
        # Extract client information
        client_pin_match = re.search(r'CLIENT PIN\s*:\s*(.*?)\s*$', receipt_text, re.MULTILINE)
        if client_pin_match:
            receipt_data['client_pin'] = client_pin_match.group(1).strip()
        
        client_name_match = re.search(r'CLIENT NAME\s*:\s*(.*?)\s*$', receipt_text, re.MULTILINE)
        if client_name_match:
            receipt_data['client_name'] = client_name_match.group(1).strip()
        
        # Extract totals (only the ones visible in image 2)
        total_match = re.search(r'TOTAL\s*:\s*(\d+(?:,\d+)*(?:\.\d+)?)', receipt_text)
        if total_match:
            receipt_data['total'] = total_match.group(1).strip().replace(',', '')
        
        # Extract the specific tax amounts shown in image 2
        tax_patterns = [
            (r'TOTAL AMOUNT A-Ex\s*:\s*(\d+(?:,\d+)*(?:\.\d+)?)', 'total_amount_a_ex'),
            (r'TOTAL AMOUNT B-16%\s*:\s*(\d+(?:,\d+)*(?:\.\d+)?)', 'total_amount_b_16'),
            (r'TOTAL AMOUNT C-0%\s*:\s*(\d+(?:,\d+)*(?:\.\d+)?)', 'total_amount_c_0'),
            (r'TOTAL AMOUNT E-8%\s*:\s*(\d+(?:,\d+)*(?:\.\d+)?)', 'total_amount_e_8'),
            (r'TOTAL TAX-A-Ex\s*:\s*(\d+(?:,\d+)*(?:\.\d+)?)', 'total_tax_a_ex'),
            (r'TOTAL TAX-B-16%\s*:\s*(\d+(?:,\d+)*(?:\.\d+)?)', 'total_tax_b_16'),
            (r'TOTAL TAX-C-0%\s*:\s*(\d+(?:,\d+)*(?:\.\d+)?)', 'total_tax_c_0'),
            (r'TOTAL TAX-E-8%\s*:\s*(\d+(?:,\d+)*(?:\.\d+)?)', 'total_tax_e_8'),
            (r'TOTAL TAX\s*:\s*(\d+(?:,\d+)*(?:\.\d+)?)', 'total_tax')
        ]
        
        for pattern, key in tax_patterns:
            match = re.search(pattern, receipt_text)
            if match:
                receipt_data[key] = match.group(1).strip().replace(',', '')
        
        # Extract payment method
        cash_match = re.search(r'CASH\s*:\s*(\d+(?:,\d+)*(?:\.\d+)?)', receipt_text)
        if cash_match:
            receipt_data['cash'] = cash_match.group(1).strip().replace(',', '')
        
        # Extract item count
        item_number_match = re.search(r'ITEM NUMBER\s*:\s*(\d+)', receipt_text)
        if item_number_match:
            receipt_data['item_number'] = item_number_match.group(1).strip()
        
        # Extract SCU information (based on image 2)
        date_match = re.search(r'Date\s*:\s*(\d{2}/\d{2}/\d{4}\s+\d{2}:\d{2}:\d{2})', receipt_text)
        if date_match:
            receipt_data['date'] = date_match.group(1).strip()
        
        scu_match = re.search(r'Control Unit Number\s*:\s*(.*?)\s*$', receipt_text, re.MULTILINE)
        if scu_match:
            receipt_data['control_unit_number'] = scu_match.group(1).strip()
        
        # Extract invoice number again (in the SCU section)
        invoice_scu_match = re.search(r'INVOICE NUMBER\s*:\s*(.*?)\s*$', receipt_text, re.MULTILINE)
        if invoice_scu_match:
            receipt_data['invoice_number_scu'] = invoice_scu_match.group(1).strip()
        
        internal_data_match = re.search(r'Internal Data\s*:\s*(.*?)\s*$', receipt_text, re.MULTILINE)
        if internal_data_match:
            receipt_data['internal_data'] = internal_data_match.group(1).strip()
        
        signature_match = re.search(r'Receipt Signature\s*:\s*(.*?)\s*$', receipt_text, re.MULTILINE)
        if signature_match:
            receipt_data['receipt_signature'] = signature_match.group(1).strip()
        
        receipt_number_match = re.search(r'Receipt Number\s*:\s*(.*?)\s*$', receipt_text, re.MULTILINE)
        if receipt_number_match:
            receipt_data['receipt_number'] = receipt_number_match.group(1).strip()
        
    except Exception as e:
        logger.error(f"Error parsing ETIMS receipt: {e}")
        receipt_data['parsing_error'] = str(e)
    
    # Create the wrapped response
    return {
        "data_type": "etims_receipt",
        "url": url,
        "data": receipt_data,
        "success": True
    }

def extract_all_table_data(tables):
    """Extract ALL data from tables without filtering"""
    all_data = {}
    structured_data = []
    
    for table_idx, table in enumerate(tables):
        table_info = {
            'table_index': table_idx,
            'rows': []
        }
        
        rows = table.find_all('tr')
        for row_idx, row in enumerate(rows):
            cells = row.find_all(['td', 'th'])
            if cells:
                row_data = []
                for cell_idx, cell in enumerate(cells):
                    cell_text = cell.get_text().strip()
                    if cell_text:  # Only add non-empty cells
                        row_data.append({
                            'cell_index': cell_idx,
                            'text': cell_text,
                            'html': str(cell)
                        })
                
                if row_data:  # Only add rows that have data
                    table_info['rows'].append({
                        'row_index': row_idx,
                        'cells': row_data
                    })
        
        if table_info['rows']:  # Only add tables that have data
            structured_data.append(table_info)
    
    return structured_data

def parse_structured_data_to_fields(structured_data):
    """Parse structured table data into meaningful fields"""
    fields = {}
    
    for table in structured_data:
        for row in table['rows']:
            cells = row['cells']
            
            # Process each row to find label-value pairs
            for i in range(len(cells)):
                cell_text = cells[i]['text']
                
                # Check if this cell looks like a label
                if ':' in cell_text or any(keyword in cell_text.lower() for keyword in [
                    'control unit', 'invoice number', 'trader system', 'invoice date', 
                    'total', 'amount', 'supplier', 'name', 'taxable', 'tax'
                ]):
                    
                    # Clean the label
                    label = cell_text.replace(':', '').strip()
                    
                    # Look for the value in the next cell(s)
                    value = ""
                    
                    # Method 1: Value in the same cell (after colon)
                    if ':' in cell_text:
                        parts = cell_text.split(':', 1)
                        if len(parts) > 1:
                            value = parts[1].strip()
                    
                    # Method 2: Value in the next cell
                    if not value and i + 1 < len(cells):
                        next_cell_text = cells[i + 1]['text']
                        # Check if next cell looks like a value (contains numbers or short text)
                        if (next_cell_text and len(next_cell_text) < 100 and 
                            (any(char.isdigit() for char in next_cell_text) or len(next_cell_text.split()) <= 10)):
                            value = next_cell_text
                    
                    # Method 3: Value in the cell 2 positions ahead (for 4-column layouts)
                    if not value and i + 2 < len(cells):
                        value_cell_text = cells[i + 2]['text']
                        if (value_cell_text and len(value_cell_text) < 100):
                            value = value_cell_text
                    
                    # If we found a value, store it
                    if value:
                        # Create a clean field name
                        field_name = re.sub(r'[^a-zA-Z0-9_]', '_', label.lower()).strip('_')
                        field_name = re.sub(r'_+', '_', field_name)  # Remove multiple underscores
                        
                        # Clean the value
                        clean_value = value.strip()
                        
                        # Store the field
                        fields[field_name] = clean_value
                        logger.info(f"Found field: {field_name} = {clean_value}")
    
    return fields

def structure_invoice_data(raw_data):
    """
    Structure the raw scraped data into a clean invoice format
    """
    # Initialize the structured invoice
    structured_invoice = {
        "invoice": {
            "control_unit_invoice_number": None,
            "trader_system_invoice_no": None,
            "invoice_date": None,
            "supplier_name": None,
            "financial_details": {
                "total_taxable_amount": None,
                "total_tax_amount": None,
                "total_invoice_amount": None
            }
        }
    }
    
    # Map raw field names to structured fields
    field_mapping = {
        # Control Unit Invoice Number variations
        'control_unit_invoice_number': 'control_unit_invoice_number',
        
        # Trader System Invoice variations
        'trader_system_invoice_no': 'trader_system_invoice_no',
        'trader_system_invoice_number': 'trader_system_invoice_no',
        
        # Invoice Date variations
        'invoice_date': 'invoice_date',
        
        # Supplier Name variations
        'supplier_name': 'supplier_name',
        
        # Financial amounts
        'total_taxable_amount': 'total_taxable_amount',
        'total_tax_amount': 'total_tax_amount', 
        'total_invoice_amount': 'total_invoice_amount'
    }
    
    # Extract and map the data
    for raw_key, clean_value in raw_data.items():
        # Clean the raw key to match our mapping
        clean_key = raw_key.lower().strip()
        
        if clean_key in field_mapping:
            mapped_field = field_mapping[clean_key]
            
            # Handle financial fields
            if mapped_field in ['total_taxable_amount', 'total_tax_amount', 'total_invoice_amount']:
                try:
                    # Convert to float, removing commas
                    amount = float(str(clean_value).replace(',', ''))
                    structured_invoice['invoice']['financial_details'][mapped_field] = amount
                except (ValueError, TypeError):
                    structured_invoice['invoice']['financial_details'][mapped_field] = clean_value
            else:
                # Handle non-financial fields
                structured_invoice['invoice'][mapped_field] = clean_value
    
    return structured_invoice

def scrape_itax_invoice(url):
    """Scrape ALL data from an ITAX invoice checker URL"""
    session = requests.Session()
    
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        }
        response = session.get(url, timeout=15, headers=headers)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        logger.info("Starting comprehensive ITAX invoice scraping")
        
        # Method 1: Extract ALL table data
        tables = soup.find_all('table')
        logger.info(f"Found {len(tables)} tables")
        
        # Get structured data from all tables
        structured_data = extract_all_table_data(tables)
        
        # Parse structured data into fields
        parsed_fields = parse_structured_data_to_fields(structured_data)
        
        # Method 2: Extract from raw text as backup
        page_text = soup.get_text()
        text_fields = {}
        
        # Find all patterns that look like "Label: Value" or "Label Value"
        label_value_patterns = [
            r'([A-Za-z][A-Za-z\s]+?):\s*([^\n\r]+)',  # Label: Value
            r'([A-Za-z][A-Za-z\s]+?)\s+([A-Z0-9][A-Z0-9\s\./\-]+?)(?=\s*[A-Z][a-z]|\s*$|\n)',  # Label Value
        ]
        
        for pattern in label_value_patterns:
            matches = re.findall(pattern, page_text)
            for match in matches:
                label, value = match
                label = label.strip()
                value = value.strip()
                
                # Filter for relevant looking labels
                if (len(label) > 2 and len(value) > 0 and len(label) < 50 and len(value) < 100 and
                    any(keyword in label.lower() for keyword in [
                        'control', 'invoice', 'trader', 'date', 'total', 'amount', 'supplier', 'name', 'tax'
                    ])):
                    
                    field_name = re.sub(r'[^a-zA-Z0-9_]', '_', label.lower()).strip('_')
                    field_name = re.sub(r'_+', '_', field_name)
                    text_fields[field_name] = value
        
        # Method 3: Look for numbers that might be amounts
        number_patterns = [
            r'(\d+(?:,\d+)*(?:\.\d+)?)',  # Any number with commas/decimals
        ]
        
        numbers_found = []
        for pattern in number_patterns:
            matches = re.findall(pattern, page_text)
            for match in matches:
                if len(match) > 2:  # Skip single/double digits
                    numbers_found.append(match)
        
        # Combine all methods
        final_data = {}
        
        # Start with parsed fields (most accurate)
        final_data.update(parsed_fields)
        
        # Add text fields that aren't already present
        for key, value in text_fields.items():
            if key not in final_data:
                final_data[key] = value
        
        # Structure the invoice data using the new function
        structured_invoice = structure_invoice_data(final_data)
        
        # Add debug information
        debug_info = {
            'tables_found': len(tables),
            'structured_tables': len(structured_data),
            'parsed_fields_count': len(parsed_fields),
            'text_fields_count': len(text_fields),
            'numbers_found': numbers_found[:10],  # First 10 numbers
            'raw_fields': list(final_data.keys())  # Show what raw fields were found
        }
        
        logger.info(f"Scraping complete. Found {len(final_data)} raw fields")
        logger.info(f"Structured invoice: {structured_invoice}")
        
        return {
            "data_type": "itax_invoice",
            "url": url,
            "data": structured_invoice,
            "debug": debug_info,
            "success": True
        }
        
    except Exception as e:
        logger.error(f"Error scraping ITAX invoice: {e}")
        return {
            "data_type": "itax_invoice",
            "url": url,
            "error": str(e),
            "data": {},
            "success": False
        }

def determine_url_type(url):
    """Determine the type of URL (ETIMS or ITAX) based on URL pattern"""
    if 'etims.kra.go.ke' in url:
        return 'etims'
    elif 'itax.kra.go.ke' in url and 'invoiceChk' in url:
        return 'itax'
    else:
        return 'unknown'

def scrape_kra_url(url):
    """Scrape data from a KRA URL (either ETIMS or ITAX)"""
    url_type = determine_url_type(url)
    
    if url_type == 'etims':
        return scrape_etims_receipt(url)
    elif url_type == 'itax':
        return scrape_itax_invoice(url)
    else:
        return {
            "data_type": "unknown",
            "url": url,
            "error": 'Unsupported URL type. Only ETIMS receipt URLs and ITAX invoice checker URLs are supported.',
            "data": {},
            "success": False
        }

@app.route('/scrape', methods=['POST', 'OPTIONS'])
def scrape():
    """API endpoint to scrape a KRA URL"""
    # Handle preflight OPTIONS request
    if request.method == 'OPTIONS':
        return '', 200
    
    data = request.get_json()
    
    if not data or 'url' not in data:
        return jsonify({
            "success": False,
            "error": 'URL is required',
            "data": {}
        }), 400
    
    url = data['url']
    logger.info(f"Received scrape request for URL: {url}")
    
    try:
        result = scrape_kra_url(url)
        
        # For ITAX invoices, print the clean structured data to console
        if result.get('data_type') == 'itax_invoice' and result.get('success'):
            print("\n" + "="*50)
            print("STRUCTURED INVOICE DATA:")
            print("="*50)
            print(json.dumps(result['data'], indent=2))
            print("="*50 + "\n")
        
        return jsonify(result)
    except Exception as e:
        logger.error(f"Error processing request: {e}")
        return jsonify({
            "success": False,
            "error": str(e),
            "data_type": "error",
            "url": url,
            "data": {}
        }), 500

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({'status': 'OK', 'message': 'KRA Scraper API is running'})

@app.route('/', methods=['GET'])
def home():
    """Home endpoint with usage instructions"""
    return jsonify({
        'name': 'KRA Receipt/Invoice Scraper API',
        'description': 'API for scraping KRA ETR receipts and ITAX invoice checker pages',
        'version': '1.1.0',
        'cors_enabled': True,
        'usage': {
            'endpoint': '/scrape',
            'method': 'POST',
            'body': {
                'url': 'The KRA URL to scrape (ETIMS receipt or ITAX invoice checker)'
            }
        }
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)
