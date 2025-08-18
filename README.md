# KRA Receipt/Invoice Scraper API

A Flask-based API for scraping KRA ETR receipts and ITAX invoice checker pages.

## Features

- Scrape ETIMS receipts from KRA Electronic Tax Register
- Scrape ITAX invoices from KRA invoice checker
- RESTful API for easy integration
- Docker support for containerization
- Ready for deployment on Render.com

## Requirements

- Python 3.9+
- Flask
- Requests
- BeautifulSoup4
- Docker (for containerized deployment)

## Local Development

### Using Python Directly

1. Clone the repository
2. Install dependencies:
   ```
   pip install -r requirements.txt
   ```
3. Run the application:
   ```
   python app.py
   ```
4. The API will be available at http://localhost:5000

### Using Docker

1. Build and run the Docker container:
   ```
   docker build -t kra-scraper .
   docker run -p 5000:5000 kra-scraper
   ```

### Using Docker Compose

1. Run the service using docker-compose:
   ```
   docker-compose up
   ```

## API Usage

### Endpoints

- `GET /health`: Health check endpoint
- `GET /`: Home page with API usage instructions
- `POST /scrape`: Main endpoint for scraping KRA URLs

### Example Request

```bash
curl -X POST http://localhost:5000/scrape \
  -H "Content-Type: application/json" \
  -d '{"url": "https://etims.kra.go.ke/common/link/etims/receipt/indexEtimsReceiptData?Data=P051644460I00IYWBVLX3XSITCYVU"}'
```

### Example Response

```json
{
  "success": true,
  "data_type": "etims_receipt",
  "url": "https://etims.kra.go.ke/common/link/etims/receipt/indexEtimsReceiptData?Data=P051644460I00IYWBVLX3XSITCYVU",
  "data": {
    "company_name": "MORAN PHARMACY LIMITED",
    "pin": "P051644460I",
    "invoice_number": "KRACU0300000080/21550",
    "total": "2500"
  }
}
```

## Deployment on Render.com

### Using the Render Dashboard

1. Create a new Web Service on Render
2. Choose "Docker" as the environment
3. Connect your GitHub repository
4. Set the following:
   - Name: kra-scraper-api (or your preferred name)
   - Environment: Docker
   - Branch: main (or your preferred branch)
   - Plan: Free (or your preferred plan)
5. Click "Create Web Service"

### Using the render.yaml Blueprint

Alternatively, you can use the included render.yaml file:

1. Create a new Blueprint Instance on Render
2. Connect your GitHub repository
3. Render will automatically detect the render.yaml file and set up the service

## Testing

The repository includes a test script that can be used to test the API functionality:

```bash
python test.py etims  # Test ETIMS receipt scraping
python test.py itax   # Test ITAX invoice scraping
```

### Using curl

You can also test the API directly using curl commands:

**Test ETIMS Receipt:**
```bash
curl -X POST "http://127.0.0.1:5000/scrape" \
  -H "Content-Type: application/json" \
  -d "{\"url\": \"https://etims.kra.go.ke/common/link/etims/receipt/indexEtimsReceiptData?Data=P051644460I00IYWBVLX3XSITCYVU\"}"
```

**Test ITAX Invoice:**
```bash
curl -X POST "http://127.0.0.1:5000/scrape" \
  -H "Content-Type: application/json" \
  -d "{\"url\": \"https://itax.kra.go.ke/KRA-Portal/invoiceChk.htm?actionCode=loadPage&invoiceNo=0010195720000240721\"}"
```

**Health Check:**
```bash
curl -X GET "http://127.0.0.1:5000/health"
```

## License

MIT
