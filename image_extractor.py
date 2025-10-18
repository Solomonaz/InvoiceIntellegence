"""
Image Extractor Module
Handles extraction of text from invoice images (JPG, PNG) using OCR
"""

import logging
from typing import Dict, Optional
from PIL import Image
import io

logger = logging.getLogger(__name__)


def extract_text_from_image(image_path: str) -> Optional[str]:
    """
    Extract text from image using OCR (Tesseract)
    
    Args:
        image_path: Path to image file (JPG, PNG)
        
    Returns:
        Extracted text or None if failed
    """
    try:
        import pytesseract
        from PIL import Image
        
        # Open and preprocess image
        img = Image.open(image_path)
        
        # Convert to RGB if needed
        if img.mode != 'RGB':
            img = img.convert('RGB')
        
        # Perform OCR
        text = pytesseract.image_to_string(img, config='--psm 6')
        
        logger.info(f"Extracted {len(text)} characters from {image_path}")
        return text
        
    except ImportError:
        logger.error("pytesseract not installed. Install with: pip install pytesseract")
        logger.error("Also install Tesseract-OCR: https://github.com/tesseract-ocr/tesseract")
        return None
    except Exception as e:
        logger.error(f"Error extracting text from image {image_path}: {e}")
        return None


def extract_invoice_data_from_image(image_path: str) -> Dict:
    """
    Extract invoice data from image file using OCR
    
    Args:
        image_path: Path to image file
        
    Returns:
        Dictionary with extracted invoice data
    """
    try:
        # Extract text using OCR
        text = extract_text_from_image(image_path)
        
        if not text:
            return {
                'file_path': image_path,
                'file_name': image_path.split('/')[-1],
                'extraction_success': False,
                'error': 'OCR failed to extract text'
            }
        
        # Use the same parsing logic as PDF extractor
        from pdf_extractor import InvoiceExtractor
        
        # Create a temporary parser with the extracted text
        invoice_data = {
            'file_path': image_path,
            'file_name': image_path.split('/')[-1].replace('\\', '/').split('/')[-1],
            'invoice_number': _extract_invoice_number_from_text(text),
            'date': _extract_date_from_text(text),
            'vendor': _extract_vendor_from_text(text),
            'total_amount': None,
            'currency': None,
            'tax_amount': _extract_tax_from_text(text),
            'line_items': _extract_line_items_from_text(text),
            'raw_text': text[:500],
            'extraction_success': True,
            'file_type': 'image'
        }
        
        # Extract total amount and currency
        amount, currency = _extract_total_amount_from_text(text)
        invoice_data['total_amount'] = amount
        invoice_data['currency'] = currency
        
        logger.info(f"Successfully extracted data from image {image_path}")
        return invoice_data
        
    except Exception as e:
        logger.error(f"Error processing image {image_path}: {e}")
        return {
            'file_path': image_path,
            'file_name': image_path.split('/')[-1],
            'extraction_success': False,
            'error': str(e),
            'file_type': 'image'
        }


def _extract_invoice_number_from_text(text: str) -> Optional[str]:
    """Extract invoice number from OCR text"""
    import re
    
    patterns = [
        r'Invoice\s*#?\s*:?\s*([A-Z0-9\-]+)',
        r'Invoice\s+Number\s*:?\s*([A-Z0-9\-]+)',
        r'INV\s*#?\s*:?\s*([A-Z0-9\-]+)',
        r'Bill\s+Number\s*:?\s*([A-Z0-9\-]+)',
        r'#\s*([A-Z0-9]{4,})',
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1).strip()
    
    return None


def _extract_date_from_text(text: str) -> Optional[str]:
    """Extract date from OCR text"""
    import re
    from datetime import datetime
    
    patterns = [
        r'Date\s*:?\s*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
        r'Invoice\s+Date\s*:?\s*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
        r'(\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{4})',
        r'(\d{4}[/-]\d{1,2}[/-]\d{1,2})',
        r'Date\s*:?\s*([A-Z][a-z]+\s+\d{1,2},?\s+\d{4})',
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            date_str = match.group(1).strip()
            try:
                for fmt in ['%m/%d/%Y', '%d/%m/%Y', '%Y-%m-%d', '%m-%d-%Y', 
                           '%d-%m-%Y', '%B %d, %Y', '%b %d, %Y', '%d %B %Y', '%d %b %Y']:
                    try:
                        parsed_date = datetime.strptime(date_str, fmt)
                        return parsed_date.strftime('%Y-%m-%d')
                    except ValueError:
                        continue
            except Exception:
                pass
            return date_str
    
    return None


def _extract_vendor_from_text(text: str) -> Optional[str]:
    """Extract vendor name from OCR text"""
    import re
    
    lines = text.split('\n')[:10]
    
    patterns = [
        r'From\s*:?\s*(.+)',
        r'Vendor\s*:?\s*(.+)',
        r'Supplier\s*:?\s*(.+)',
        r'Company\s*:?\s*(.+)',
    ]
    
    for pattern in patterns:
        for line in lines:
            match = re.search(pattern, line, re.IGNORECASE)
            if match:
                vendor = match.group(1).strip()
                vendor = re.sub(r'[^\w\s&\.-]', '', vendor)
                if len(vendor) > 2 and len(vendor) < 100:
                    return vendor
    
    # Fallback: first substantial line
    for line in lines:
        line = line.strip()
        if (len(line) > 3 and len(line) < 100 and 
            not re.search(r'invoice|bill|page|date|total', line, re.IGNORECASE)):
            if re.search(r'[A-Z&]', line):
                return line
    
    return None


def _extract_total_amount_from_text(text: str):
    """Extract total amount and currency from OCR text"""
    import re
    
    currency_patterns = {
        'USD': r'\$',
        'EUR': r'€',
        'GBP': r'£',
        'JPY': r'¥',
        'CAD': r'C\$|CAD',
        'AUD': r'A\$|AUD',
    }
    
    total_patterns = [
        r'Total\s*:?\s*([£$€¥]?)\s*([\d,]+\.?\d*)',
        r'Amount\s+Due\s*:?\s*([£$€¥]?)\s*([\d,]+\.?\d*)',
        r'Grand\s+Total\s*:?\s*([£$€¥]?)\s*([\d,]+\.?\d*)',
        r'Balance\s+Due\s*:?\s*([£$€¥]?)\s*([\d,]+\.?\d*)',
        r'Invoice\s+Total\s*:?\s*([£$€¥]?)\s*([\d,]+\.?\d*)',
    ]
    
    lines = text.split('\n')[-20:]
    search_text = '\n'.join(lines)
    
    for pattern in total_patterns:
        match = re.search(pattern, search_text, re.IGNORECASE)
        if match:
            currency_symbol = match.group(1)
            amount_str = match.group(2).replace(',', '')
            
            try:
                amount = float(amount_str)
                
                currency = 'USD'
                for curr_code, curr_pattern in currency_patterns.items():
                    if re.search(curr_pattern, currency_symbol):
                        currency = curr_code
                        break
                
                return amount, currency
            except ValueError:
                continue
    
    return None, None


def _extract_tax_from_text(text: str) -> Optional[float]:
    """Extract tax amount from OCR text"""
    import re
    
    tax_patterns = [
        r'Tax\s*:?\s*[£$€¥]?\s*([\d,]+\.?\d*)',
        r'VAT\s*:?\s*[£$€¥]?\s*([\d,]+\.?\d*)',
        r'Sales\s+Tax\s*:?\s*[£$€¥]?\s*([\d,]+\.?\d*)',
        r'GST\s*:?\s*[£$€¥]?\s*([\d,]+\.?\d*)',
    ]
    
    for pattern in tax_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            try:
                return float(match.group(1).replace(',', ''))
            except ValueError:
                continue
    
    return None


def _extract_line_items_from_text(text: str) -> list:
    """Extract line items from OCR text"""
    import re
    
    line_items = []
    lines = text.split('\n')
    
    item_pattern = r'(.+?)\s+([£$€¥]?\s*[\d,]+\.?\d{2})\s*$'
    
    in_items_section = False
    for line in lines:
        line = line.strip()
        
        if re.search(r'description|item|product|service|qty|quantity', line, re.IGNORECASE):
            in_items_section = True
            continue
        
        if re.search(r'subtotal|total|tax|discount', line, re.IGNORECASE):
            in_items_section = False
        
        if in_items_section:
            match = re.search(item_pattern, line)
            if match:
                description = match.group(1).strip()
                amount_str = match.group(2).replace(',', '').replace('$', '').replace('€', '').replace('£', '').replace('¥', '').strip()
                
                try:
                    amount = float(amount_str)
                    if 0 < amount < 1000000:
                        line_items.append({
                            'description': description,
                            'amount': amount
                        })
                except ValueError:
                    continue
    
    return line_items