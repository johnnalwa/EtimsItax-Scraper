// Main function to fetch and parse invoice data from URL
async function parseInvoiceFromUrl(url, options = {}) {
    try {
        const htmlContent = await fetchHtmlFromUrl(url, options);
        const invoiceData = parseInvoiceHtml(htmlContent);
        return {
            success: true,
            data: invoiceData,
            url: url
        };
    } catch (error) {
        return {
            success: false,
            error: error.message,
            url: url
        };
    }
}

// Function to fetch HTML content from URL
async function fetchHtmlFromUrl(url, options = {}) {
    const defaultOptions = {
        method: 'GET',
        headers: {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        },
        timeout: 10000, // 10 seconds timeout
        ...options
    };

    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), defaultOptions.timeout);

    try {
        const response = await fetch(url, {
            ...defaultOptions,
            signal: controller.signal
        });

        clearTimeout(timeoutId);

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status} - ${response.statusText}`);
        }

        const contentType = response.headers.get('content-type');
        if (!contentType || !contentType.includes('text/html')) {
            throw new Error('Response is not HTML content');
        }

        return await response.text();
    } catch (error) {
        clearTimeout(timeoutId);
        if (error.name === 'AbortError') {
            throw new Error('Request timeout');
        }
        throw error;
    }
}

// Function to parse invoice HTML content
function parseInvoiceHtml(htmlContent) {
    // Create a temporary DOM element to parse the HTML
    const parser = new DOMParser();
    const doc = parser.parseFromString(htmlContent, 'text/html');
    
    // Find the main table with the specified class
    const mainTable = doc.querySelector('table.tab3.whitepapartdBig');
    if (!mainTable) {
        throw new Error('Invoice table with class "tab3 whitepapartdBig" not found');
    }
    
    // Find the inner data table
    const dataTable = mainTable.querySelector('table[width="100%"]');
    if (!dataTable) {
        throw new Error('Inner data table not found');
    }
    
    const invoiceData = {};
    const rows = dataTable.querySelectorAll('tr');
    
    rows.forEach(row => {
        const cells = row.querySelectorAll('td');
        
        // Process cells in pairs (label, value)
        for (let i = 0; i < cells.length; i += 2) {
            if (i + 1 < cells.length) {
                const labelCell = cells[i];
                const valueCell = cells[i + 1];
                
                if (labelCell && valueCell) {
                    const label = labelCell.textContent.trim();
                    const value = valueCell.textContent.trim();
                    
                    // Only process cells that contain bold labels
                    if (labelCell.querySelector('b') && label && value) {
                        const key = normalizeKey(label);
                        invoiceData[key] = parseValue(value);
                    }
                }
            }
        }
    });
    
    // Handle special cases for cells that might span multiple columns
    handleSpecialCases(dataTable, invoiceData);
    
    return invoiceData;
}

// Helper function to normalize field names for JSON keys
function normalizeKey(label) {
    return label
        .replace(/\b\w/g, l => l.toUpperCase()) // Title case
        .replace(/\s+/g, '') // Remove spaces
        .replace(/[^\w]/g, ''); // Remove non-word characters
}

// Helper function to parse values (numbers, dates, etc.)
function parseValue(value) {
    // Try to parse as number if it looks like one
    if (/^\d+(\.\d+)?$/.test(value)) {
        return parseFloat(value);
    }
    
    // Try to parse as date if it looks like one (DD/MM/YYYY)
    if (/^\d{2}\/\d{2}\/\d{4}$/.test(value)) {
        return value; // Keep as string for now, could convert to Date object if needed
    }
    
    return value;
}

// Helper function to handle special cases in table parsing
function handleSpecialCases(table, data) {
    const rows = table.querySelectorAll('tr');
    
    rows.forEach(row => {
        const cells = row.querySelectorAll('td');
        
        // Handle cases where there might be more than 2 cells per row
        if (cells.length > 2) {
            // Check for tax and invoice amount row structure
            for (let i = 0; i < cells.length; i++) {
                const cell = cells[i];
                const text = cell.textContent.trim();
                
                if (cell.querySelector('b')) {
                    const label = text;
                    
                    // Look for the corresponding value in subsequent cells
                    for (let j = i + 1; j < cells.length; j++) {
                        const valueCell = cells[j];
                        const value = valueCell.textContent.trim();
                        
                        if (value && !valueCell.querySelector('b')) {
                            const key = normalizeKey(label);
                            if (!data[key]) { // Only set if not already set
                                data[key] = parseValue(value);
                            }
                            break;
                        }
                    }
                }
            }
        }
    });
}

// Batch processing function for multiple URLs
async function parseInvoicesFromUrls(urls, options = {}) {
    const results = [];
    const concurrency = options.concurrency || 3; // Process 3 URLs at a time
    
    for (let i = 0; i < urls.length; i += concurrency) {
        const batch = urls.slice(i, i + concurrency);
        const batchPromises = batch.map(url => parseInvoiceFromUrl(url, options));
        const batchResults = await Promise.allSettled(batchPromises);
        
        batchResults.forEach((result, index) => {
            if (result.status === 'fulfilled') {
                results.push(result.value);
            } else {
                results.push({
                    success: false,
                    error: result.reason.message,
                    url: batch[index]
                });
            }
        });
    }
    
    return results;
}

// Utility function to validate URL
function isValidUrl(string) {
    try {
        new URL(string);
        return true;
    } catch (_) {
        return false;
    }
}

// Usage examples:

// Single URL parsing
async function example1() {
    const url = 'https://itax.kra.go.ke/KRA-Portal/invoiceChk.htm?actionCode=loadPage&invoiceNo=0010192930000065647';
    const result = await parseInvoiceFromUrl(url);
    
    if (result.success) {
        console.log('Invoice data:', result.data);
    } else {
        console.error('Error:', result.error);
    }
}

// Multiple URLs parsing
async function example2() {
    const urls = [
        'https://example.com/invoice1',
        'https://example.com/invoice2',
        'https://example.com/invoice3'
    ];
    
    const results = await parseInvoicesFromUrls(urls);
    
    results.forEach((result, index) => {
        console.log(`URL ${index + 1}:`, result.success ? result.data : result.error);
    });
}

// With custom options
async function example3() {
    const url = 'https://example.com/invoice-page';
    const options = {
        timeout: 15000, // 15 seconds
        headers: {
            'Authorization': 'Bearer your-token-here',
            'Custom-Header': 'value'
        }
    };
    
    const result = await parseInvoiceFromUrl(url, options);
    return result;
}

// Export functions for use in modules
if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        parseInvoiceFromUrl,
        fetchHtmlFromUrl,
        parseInvoiceHtml,
        parseInvoicesFromUrls,
        isValidUrl
    };
}