"""
Utility functions for Invoice Intelligence Widget
Handles file operations, logging, and helper functions
"""

import os
import glob
from datetime import datetime
from typing import List
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def get_uploaded_invoice_files() -> List[str]:
    """
    Get list of uploaded invoice files (PDF and images) from Abyss environment
    
    In Abyss, when you create a file input field named "invoices",
    uploaded files will be saved as:
    - Single file: invoices.pdf, invoices.jpg, invoices.png
    - Multiple files: invoices.pdf, invoices_1.jpg, invoices_2.png, etc.
    
    Supports: PDF, JPG, JPEG, PNG
    
    Returns:
        List of file paths to invoice files
    """
    invoice_files = []
    
    # Supported file extensions
    supported_extensions = ['.pdf', '.jpg', '.jpeg', '.png']
    
    # Pattern 1: Look for files named "invoices" with any supported extension
    base_names = ['invoices', 'invoice']
    
    for base_name in base_names:
        for ext in supported_extensions:
            filename = f"{base_name}{ext}"
            if os.path.exists(filename):
                invoice_files.append(filename)
                logger.info(f"Found invoice file: {filename}")
                
                # Look for numbered versions (multiple uploads)
                index = 1
                while True:
                    numbered_file = f"{base_name}_{index}{ext}"
                    if os.path.exists(numbered_file):
                        invoice_files.append(numbered_file)
                        logger.info(f"Found invoice file: {numbered_file}")
                        index += 1
                    else:
                        break
    
    # Fallback: Look for any supported file in current directory
    if not invoice_files:
        for ext in supported_extensions:
            all_files = glob.glob(f'*{ext}')
            invoice_files.extend(all_files)
        logger.info(f"No invoices.* found, using all supported files: {len(invoice_files)}")
    
    # Remove duplicates while preserving order
    seen = set()
    unique_files = []
    for f in invoice_files:
        if f not in seen:
            seen.add(f)
            unique_files.append(f)
    
    logger.info(f"Total invoice files found: {len(unique_files)}")
    return unique_files


def ensure_output_directory():
    """Ensure output directory exists"""
    if not os.path.exists('output'):
        os.makedirs('output')
        logger.info("Created output directory")


def log_message(message: str, level: str = "INFO"):
    """
    Log a message to both console and log file in output folder
    
    Args:
        message: Message to log
        level: Log level (INFO, WARNING, ERROR)
    """
    log_level = getattr(logging, level.upper(), logging.INFO)
    logger.log(log_level, message)
    
    # Also write to processing log in output folder
    ensure_output_directory()
    log_file = os.path.join('output', 'processing_log.txt')
    try:
        with open(log_file, 'a', encoding='utf-8') as f:
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            f.write(f"[{timestamp}] {level}: {message}\n")
    except Exception as e:
        logger.warning(f"Could not write to log file: {e}")


def write_output_file(filename: str, content: str):
    """
    Write text content to output file
    
    Args:
        filename: Name of file (will be placed in output/)
        content: Content to write
    """
    ensure_output_directory()
    filepath = os.path.join('output', filename)
    try:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        logger.info(f"Written output file: {filepath}")
    except Exception as e:
        logger.error(f"Failed to write {filepath}: {e}")
        raise


def format_currency(amount: float, currency: str = "USD") -> str:
    """
    Format amount as currency string
    
    Args:
        amount: Numeric amount
        currency: Currency code
        
    Returns:
        Formatted currency string
    """
    symbols = {
        'USD': '$',
        'EUR': '€',
        'GBP': '£',
        'JPY': '¥',
        'CAD': 'C$',
        'AUD': 'A$',
        'INR': '₹',
        'CHF': 'CHF',
        'CNY': '¥',
    }
    
    symbol = symbols.get(currency, currency + ' ')
    return f"{symbol}{amount:,.2f}"


def get_tax_deductible_categories() -> List[str]:
    """
    Get list of commonly tax-deductible expense categories
    
    Returns:
        List of category names
    """
    return [
        'Office Supplies',
        'Software & Subscriptions',
        'Marketing & Advertising',
        'Professional Services',
        'Business Travel',
        'Business Meals',
        'Equipment & Hardware',
        'Utilities',
        'Internet & Phone',
        'Insurance',
        'Bank Fees',
        'Education & Training',
        'Shipping & Delivery',
        'Rent & Lease',
        'Repairs & Maintenance',
        'Legal & Accounting',
        'Licenses & Permits',
        'Office Rent'
    ]


def categorize_by_keywords(description: str) -> str:
    """
    Basic keyword-based categorization fallback
    Used when AI categorization is not available
    
    Args:
        description: Item description
        
    Returns:
        Category name
    """
    if not description:
        return 'Other'
        
    description_lower = description.lower()
    
    category_keywords = {
        'Office Supplies': ['paper', 'pen', 'pencil', 'staples', 'stapler', 'notebook', 'folder', 'supplies', 'envelopes', 'tape', 'clips', 'binder'],
        'Software & Subscriptions': ['software', 'license', 'subscription', 'cloud', 'saas', 'app', 'microsoft', 'adobe', 'google workspace', 'dropbox', 'slack'],
        'Marketing & Advertising': ['ad', 'advertising', 'marketing', 'promotion', 'social media', 'facebook', 'google ads', 'campaign', 'seo', 'content'],
        'Professional Services': ['consulting', 'consultant', 'legal', 'accounting', 'professional', 'service', 'attorney', 'lawyer', 'cpa', 'bookkeeping'],
        'Business Travel': ['flight', 'hotel', 'airfare', 'lodging', 'car rental', 'uber', 'lyft', 'taxi', 'airline', 'accommodation', 'travel', 'trip'],
        'Business Meals': ['restaurant', 'lunch', 'dinner', 'breakfast', 'meal', 'catering', 'food', 'coffee', 'cafe', 'dining'],
        'Equipment & Hardware': ['computer', 'laptop', 'monitor', 'printer', 'hardware', 'equipment', 'keyboard', 'mouse', 'desk', 'chair', 'phone'],
        'Utilities': ['electric', 'electricity', 'water', 'gas', 'utility', 'power', 'heating', 'cooling', 'sewage'],
        'Internet & Phone': ['internet', 'phone', 'mobile', 'cellular', 'broadband', 'wifi', 'telecommunications', 'verizon', 'at&t', 'comcast'],
        'Shipping & Delivery': ['shipping', 'delivery', 'postage', 'freight', 'courier', 'fedex', 'ups', 'usps', 'dhl', 'package'],
        'Insurance': ['insurance', 'liability', 'coverage', 'premium', 'policy', 'workers comp'],
        'Rent & Lease': ['rent', 'lease', 'rental', 'office space', 'property'],
        'Education & Training': ['training', 'course', 'education', 'seminar', 'workshop', 'conference', 'certification', 'tuition', 'learning'],
        'Bank Fees': ['bank fee', 'service charge', 'transaction fee', 'wire transfer', 'overdraft'],
        'Repairs & Maintenance': ['repair', 'maintenance', 'fix', 'cleaning', 'janitorial'],
    }
    
    for category, keywords in category_keywords.items():
        for keyword in keywords:
            if keyword in description_lower:
                return category
    
    return 'Other'


def create_success_message(num_invoices: int, total_amount: float, currency: str = "USD", 
                          num_duplicates: int = 0, failed_count: int = 0) -> str:
    """
    Create success message for output
    
    Args:
        num_invoices: Number of processed invoices
        total_amount: Total amount across all invoices
        currency: Currency code
        num_duplicates: Number of duplicate invoices detected
        failed_count: Number of failed extractions
        
    Returns:
        Formatted success message
    """
    message = f"""
╔══════════════════════════════════════════════════════════════════╗
║          INVOICE INTELLIGENCE - PROCESSING COMPLETE              ║
╚══════════════════════════════════════════════════════════════════╝

✅ SUCCESS! Your invoices have been processed.

📊 SUMMARY:
   • Invoices processed: {num_invoices}
   • Total amount: {format_currency(total_amount, currency)}
"""
    
    if failed_count > 0:
        message += f"   • Failed extractions: {failed_count}\n"
    
    if num_duplicates > 0:
        message += f"   ⚠️  Potential duplicates: {num_duplicates}\n"
    
    message += f"""
📁 GENERATED FILES:

   1. expenses_data.xlsx
      Complete structured data with all invoices, categories, and analysis
      
   2. expense_report.pdf
      Visual report with charts and category breakdown
      
   3. tax_deductible_summary.pdf
      Summary of tax-deductible expenses by category
      
   4. processing_summary.txt
      Detailed breakdown of all processed invoices
      
   5. processing_log.txt
      Technical log of the processing steps

💡 TIP: Open expenses_data.xlsx in Excel for detailed analysis and editing.

"""
    
    if num_duplicates > 0:
        message += f"⚠️  WARNING: {num_duplicates} potential duplicate invoice(s) detected.\n"
        message += "   Check the 'Duplicates' sheet in expenses_data.xlsx\n\n"
    
    message += "✨ Thank you for using Invoice Intelligence!\n"
    
    return message


def create_error_message(error: str, suggestions: List[str] = None) -> str:
    """
    Create formatted error message
    
    Args:
        error: Error description
        suggestions: List of suggestions to fix
        
    Returns:
        Formatted error message
    """
    message = f"""
╔══════════════════════════════════════════════════════════════════╗
║          INVOICE INTELLIGENCE - ERROR                            ║
╚══════════════════════════════════════════════════════════════════╝

❌ ERROR: {error}

"""
    
    if suggestions:
        message += "💡 SUGGESTIONS TO FIX:\n\n"
        for i, suggestion in enumerate(suggestions, 1):
            message += f"   {i}. {suggestion}\n"
        message += "\n"
    
    message += """
📝 TROUBLESHOOTING:

   • Check processing_log.txt in output folder for details
   • Ensure PDFs are not password-protected
   • Verify PDFs contain actual invoice data
   • Try enabling OCR if invoices are scanned images
   
   If the problem persists, please contact support.
"""
    
    return message


def sanitize_filename(filename: str) -> str:
    """
    Remove unsafe characters from filename
    
    Args:
        filename: Original filename
        
    Returns:
        Sanitized filename
    """
    import re
    # Remove unsafe characters
    safe = re.sub(r'[^\w\s\-\.]', '', filename)
    # Replace spaces with underscores
    safe = safe.replace(' ', '_')
    # Remove multiple underscores
    safe = re.sub(r'_+', '_', safe)
    return safe


def get_file_size(file_path: str) -> str:
    """
    Get human-readable file size
    
    Args:
        file_path: Path to file
        
    Returns:
        Formatted file size
    """
    try:
        size_bytes = os.path.getsize(file_path)
        
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.1f} TB"
    except Exception:
        return "Unknown"