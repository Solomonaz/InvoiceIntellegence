"""
PDF Extractor Module
Handles extraction of text, tables, and metadata from invoice PDFs
"""

import fitz  # PyMuPDF (installed as PyMuPDF, imported as fitz)
import re
from datetime import datetime
from typing import Dict, List, Optional, Tuple
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class InvoiceExtractor:
    """Extracts structured data from invoice PDFs"""
    
    def __init__(self, pdf_path: str):
        self.pdf_path = pdf_path
        self.doc = None
        self.text = ""
        
    def __enter__(self):
        """Context manager entry"""
        self.doc = fitz.open(self.pdf_path)
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - ensure PDF is closed"""
        if self.doc:
            self.doc.close()
    
    def extract_all_text(self) -> str:
        """Extract all text from the PDF"""
        try:
            text_content = []
            for page_num in range(len(self.doc)):
                page = self.doc[page_num]
                text_content.append(page.get_text())
            
            self.text = "\n".join(text_content)
            return self.text
        except Exception as e:
            logger.error(f"Error extracting text: {e}")
            return ""
    
    def extract_invoice_number(self) -> Optional[str]:
        """Extract invoice number using regex patterns"""
        if not self.text:
            self.extract_all_text()
        
        patterns = [
            r'Invoice\s*#?\s*:?\s*([A-Z0-9\-]+)',
            r'Invoice\s+Number\s*:?\s*([A-Z0-9\-]+)',
            r'INV\s*#?\s*:?\s*([A-Z0-9\-]+)',
            r'Bill\s+Number\s*:?\s*([A-Z0-9\-]+)',
            r'#\s*([A-Z0-9]{4,})',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, self.text, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        
        return None
    
    def extract_date(self) -> Optional[str]:
        """Extract invoice date"""
        if not self.text:
            self.extract_all_text()
        
        # Common date patterns
        patterns = [
            r'Date\s*:?\s*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
            r'Invoice\s+Date\s*:?\s*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
            r'(\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{4})',
            r'(\d{4}[/-]\d{1,2}[/-]\d{1,2})',
            r'Date\s*:?\s*([A-Z][a-z]+\s+\d{1,2},?\s+\d{4})',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, self.text, re.IGNORECASE)
            if match:
                date_str = match.group(1).strip()
                # Attempt to normalize date format
                try:
                    # Try multiple date formats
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
    
    def extract_vendor_name(self) -> Optional[str]:
        """Extract vendor/supplier name"""
        if not self.text:
            self.extract_all_text()
        
        # Usually vendor name is at the top of the invoice
        lines = self.text.split('\n')[:10]  # Check first 10 lines
        
        # Look for common patterns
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
                    # Clean up vendor name
                    vendor = re.sub(r'[^\w\s&\.-]', '', vendor)
                    if len(vendor) > 2 and len(vendor) < 100:
                        return vendor
        
        # If no pattern found, try to get the first non-empty line that looks like a company
        for line in lines:
            line = line.strip()
            if (len(line) > 3 and len(line) < 100 and 
                not re.search(r'invoice|bill|page|date|total', line, re.IGNORECASE)):
                # Check if it looks like a company name (has capital letters or &)
                if re.search(r'[A-Z&]', line):
                    return line
        
        return None
    
    def extract_total_amount(self) -> Tuple[Optional[float], Optional[str]]:
        """Extract total amount and currency"""
        if not self.text:
            self.extract_all_text()
        
        # Common currency symbols and codes
        currency_patterns = {
            'USD': r'\$',
            'EUR': r'€',
            'GBP': r'£',
            'JPY': r'¥',
            'CAD': r'C\$|CAD',
            'AUD': r'A\$|AUD',
        }
        
        # Patterns for total amount
        total_patterns = [
            r'Total\s*:?\s*([£$€¥]?)\s*([\d,]+\.?\d*)',
            r'Amount\s+Due\s*:?\s*([£$€¥]?)\s*([\d,]+\.?\d*)',
            r'Grand\s+Total\s*:?\s*([£$€¥]?)\s*([\d,]+\.?\d*)',
            r'Balance\s+Due\s*:?\s*([£$€¥]?)\s*([\d,]+\.?\d*)',
            r'Invoice\s+Total\s*:?\s*([£$€¥]?)\s*([\d,]+\.?\d*)',
        ]
        
        # Look for total in the last 20 lines (totals are usually at the bottom)
        lines = self.text.split('\n')[-20:]
        search_text = '\n'.join(lines)
        
        for pattern in total_patterns:
            match = re.search(pattern, search_text, re.IGNORECASE)
            if match:
                currency_symbol = match.group(1)
                amount_str = match.group(2).replace(',', '')
                
                try:
                    amount = float(amount_str)
                    
                    # Determine currency
                    currency = 'USD'  # Default
                    for curr_code, curr_pattern in currency_patterns.items():
                        if re.search(curr_pattern, currency_symbol):
                            currency = curr_code
                            break
                    
                    return amount, currency
                except ValueError:
                    continue
        
        return None, None
    
    def extract_line_items(self) -> List[Dict]:
        """Extract line items/products from invoice"""
        if not self.text:
            self.extract_all_text()
        
        line_items = []
        lines = self.text.split('\n')
        
        # Look for line items (description + amount pattern)
        # Pattern: Any text followed by an amount
        item_pattern = r'(.+?)\s+([£$€¥]?\s*[\d,]+\.?\d{2})\s*$'
        
        in_items_section = False
        for line in lines:
            line = line.strip()
            
            # Start looking for items after common headers
            if re.search(r'description|item|product|service|qty|quantity', line, re.IGNORECASE):
                in_items_section = True
                continue
            
            # Stop at total/subtotal
            if re.search(r'subtotal|total|tax|discount', line, re.IGNORECASE):
                in_items_section = False
            
            if in_items_section:
                match = re.search(item_pattern, line)
                if match:
                    description = match.group(1).strip()
                    amount_str = match.group(2).replace(',', '').replace('$', '').replace('€', '').replace('£', '').replace('¥', '').strip()
                    
                    try:
                        amount = float(amount_str)
                        if 0 < amount < 1000000:  # Reasonable amount range
                            line_items.append({
                                'description': description,
                                'amount': amount
                            })
                    except ValueError:
                        continue
        
        return line_items
    
    def extract_tax_amount(self) -> Optional[float]:
        """Extract tax amount"""
        if not self.text:
            self.extract_all_text()
        
        tax_patterns = [
            r'Tax\s*:?\s*[£$€¥]?\s*([\d,]+\.?\d*)',
            r'VAT\s*:?\s*[£$€¥]?\s*([\d,]+\.?\d*)',
            r'Sales\s+Tax\s*:?\s*[£$€¥]?\s*([\d,]+\.?\d*)',
            r'GST\s*:?\s*[£$€¥]?\s*([\d,]+\.?\d*)',
        ]
        
        for pattern in tax_patterns:
            match = re.search(pattern, self.text, re.IGNORECASE)
            if match:
                try:
                    return float(match.group(1).replace(',', ''))
                except ValueError:
                    continue
        
        return None


def extract_invoice_data(pdf_path: str) -> Dict:
    """
    Main function to extract all relevant data from an invoice PDF
    
    Args:
        pdf_path: Path to the PDF file
        
    Returns:
        Dictionary containing extracted invoice data
    """
    try:
        with InvoiceExtractor(pdf_path) as extractor:
            # Extract all data
            text = extractor.extract_all_text()
            
            invoice_data = {
                'file_path': pdf_path,
                'file_name': pdf_path.split('/')[-1],
                'invoice_number': extractor.extract_invoice_number(),
                'date': extractor.extract_date(),
                'vendor': extractor.extract_vendor_name(),
                'total_amount': None,
                'currency': None,
                'tax_amount': extractor.extract_tax_amount(),
                'line_items': extractor.extract_line_items(),
                'raw_text': text[:500],  # First 500 chars for AI processing
                'extraction_success': True
            }
            
            # Extract total amount and currency
            amount, currency = extractor.extract_total_amount()
            invoice_data['total_amount'] = amount
            invoice_data['currency'] = currency
            
            logger.info(f"Successfully extracted data from {pdf_path}")
            return invoice_data
            
    except Exception as e:
        logger.error(f"Error processing {pdf_path}: {e}")
        return {
            'file_path': pdf_path,
            'file_name': pdf_path.split('/')[-1],
            'extraction_success': False,
            'error': str(e)
        }


def extract_multiple_invoices(file_paths: List[str], enable_ocr: bool = False) -> List[Dict]:
    """
    Extract data from multiple invoice files (PDF and images)
    
    Args:
        file_paths: List of paths to invoice files (PDF, JPG, PNG)
        enable_ocr: Whether to use OCR for scanned PDFs
        
    Returns:
        List of dictionaries containing extracted data
    """
    results = []
    
    for file_path in file_paths:
        logger.info(f"Processing: {file_path}")
        
        # Determine file type
        file_ext = file_path.lower().split('.')[-1]
        
        if file_ext == 'pdf':
            # Process PDF file
            invoice_data = extract_invoice_data(file_path)
            
            # If extraction failed and OCR is enabled, try OCR
            if (not invoice_data.get('extraction_success') or 
                not invoice_data.get('total_amount')) and enable_ocr:
                logger.info(f"Attempting OCR extraction for {file_path}")
                try:
                    ocr_text = extract_with_ocr(file_path)
                    if ocr_text:
                        invoice_data['raw_text'] = ocr_text[:500]
                        logger.info(f"OCR extraction completed for {file_path}")
                except Exception as e:
                    logger.warning(f"OCR extraction failed: {e}")
            
        elif file_ext in ['jpg', 'jpeg', 'png']:
            # Process image file
            from image_extractor import extract_invoice_data_from_image
            invoice_data = extract_invoice_data_from_image(file_path)
            
        else:
            # Unsupported file type
            logger.warning(f"Unsupported file type: {file_path}")
            invoice_data = {
                'file_path': file_path,
                'file_name': file_path.split('/')[-1],
                'extraction_success': False,
                'error': f'Unsupported file type: {file_ext}'
            }
        
        results.append(invoice_data)
    
    logger.info(f"Processed {len(results)} files")
    return results


def validate_extraction(invoice_data: Dict) -> Dict:
    """
    Validate extracted data and calculate completeness score
    
    Args:
        invoice_data: Dictionary with extracted invoice data
        
    Returns:
        Dictionary with validation results
    """
    required_fields = ['invoice_number', 'date', 'vendor', 'total_amount']
    
    validation = {
        'is_valid': True,
        'completeness_score': 0,
        'missing_fields': [],
        'warnings': []
    }
    
    # Check required fields
    present_fields = 0
    for field in required_fields:
        if invoice_data.get(field):
            present_fields += 1
        else:
            validation['missing_fields'].append(field)
    
    validation['completeness_score'] = (present_fields / len(required_fields)) * 100
    
    # Add warnings for missing critical data
    if not invoice_data.get('vendor'):
        validation['warnings'].append('Vendor name not found - may affect categorization')
    
    if not invoice_data.get('total_amount'):
        validation['warnings'].append('Total amount not found - manual review needed')
    
    if validation['completeness_score'] < 50:
        validation['is_valid'] = False
        validation['warnings'].append('Low data completeness - consider OCR or manual entry')
    
    return validation


# Helper function for OCR (optional - requires pytesseract)
def extract_with_ocr(pdf_path: str) -> str:
    """
    Extract text from scanned PDF using OCR
    Requires: pytesseract and poppler-utils
    
    Args:
        pdf_path: Path to PDF file
        
    Returns:
        Extracted text
    """
    try:
        import pytesseract
        from pdf2image import convert_from_path
        
        # Convert PDF to images
        images = convert_from_path(pdf_path)
        
        # Extract text from each page
        text_parts = []
        for i, image in enumerate(images):
            text = pytesseract.image_to_string(image)
            text_parts.append(text)
        
        return '\n'.join(text_parts)
        
    except ImportError:
        logger.warning("OCR libraries not available. Install pytesseract and pdf2image.")
        return ""
    except Exception as e:
        logger.error(f"OCR extraction failed: {e}")
        return ""