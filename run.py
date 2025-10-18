"""
Invoice Intelligence Widget - Main Entry Point
Abyss Widget for extracting and analyzing invoice data from PDFs

This widget processes invoice PDFs and generates:
- Structured Excel data
- Visual PDF reports
- Tax-deductible summaries
"""

import os
import sys
import json
from datetime import datetime

# Load environment variables from .env file (for local development)
try:
    from dotenv import load_dotenv
    load_dotenv()  # This loads API keys from .env file
except ImportError:
    pass  # dotenv not installed, will use system environment variables

# Import our modules
from pdf_extractor import extract_multiple_invoices
from ai_processor import categorize_expenses, detect_duplicates
from report_generator import generate_excel_report, generate_pdf_report, generate_tax_summary
from utils import (
    log_message, 
    ensure_output_directory,
    create_success_message,
    create_error_message,
    write_output_file,
    get_uploaded_invoice_files
)


def main():
    """Main execution function for Invoice Intelligence Widget"""
    
    try:
        # Initialize
        log_message("=" * 60)
        log_message("INVOICE INTELLIGENCE WIDGET - STARTING")
        log_message("=" * 60)
        
        ensure_output_directory()
        
        # ===== GET INPUTS FROM ENVIRONMENT VARIABLES =====
        # These correspond to the widget interface fields
        
        # File inputs - Abyss handles file uploads
        # Files are saved with the name you specify in the interface
        # If you named the file input "invoices", files will be saved as:
        # invoices.pdf, invoices_1.pdf, invoices_2.pdf, etc.
        invoice_files = get_uploaded_invoice_files()
        
        # Select field: Business category
        business_category = os.environ.get('business_category', 'Other')
        
        # Number field: Tax year
        tax_year = os.environ.get('tax_year', str(datetime.now().year))
        try:
            tax_year = int(tax_year)
        except ValueError:
            tax_year = datetime.now().year
        
        # Select field: Currency
        currency = os.environ.get('currency', 'USD')
        
        # Checkbox: Enable OCR
        enable_ocr = os.environ.get('enable_ocr', 'false').lower() in ['true', '1', 'yes']
        
        # Get API key for AI processing (set via Abyss secrets/env)
        api_key = os.environ.get('OPENAI_API_KEY', '')
        
        # Log configuration
        log_message(f"Business Category: {business_category}")
        log_message(f"Tax Year: {tax_year}")
        log_message(f"Currency: {currency}")
        log_message(f"OCR Enabled: {enable_ocr}")
        log_message(f"API Key Present: {'Yes' if api_key else 'No'}")
        log_message(f"Found {len(invoice_files)} invoice file(s)")
        
        # ===== VALIDATION =====
        if not invoice_files:
            error_msg = create_error_message(
                "No invoice PDF files found",
                [
                    "Please upload at least one invoice PDF",
                    "Ensure files are in PDF format",
                    "Check that file upload was successful"
                ]
            )
            write_output_file('result.txt', error_msg)
            log_message("No PDF files found", "ERROR")
            return
        
        # ===== STEP 1: EXTRACT DATA FROM PDFS =====
        log_message(f"Starting extraction from {len(invoice_files)} file(s)...")
        
        invoice_data = extract_multiple_invoices(invoice_files, enable_ocr=enable_ocr)
        
        successful_extractions = [inv for inv in invoice_data if inv.get('extraction_success')]
        failed_extractions = len(invoice_data) - len(successful_extractions)
        
        log_message(f"Successfully extracted: {len(successful_extractions)}/{len(invoice_data)} invoices")
        
        if failed_extractions > 0:
            log_message(f"Failed extractions: {failed_extractions}", "WARNING")
        
        if not successful_extractions:
            error_msg = create_error_message(
                "Failed to extract data from all invoices",
                [
                    "PDFs may be scanned images - try enabling OCR",
                    "Ensure PDFs are not password protected",
                    "Check if PDFs contain actual invoice data",
                    "Try uploading different invoice files"
                ]
            )
            write_output_file('result.txt', error_msg)
            log_message("All extractions failed", "ERROR")
            return
        
        # ===== STEP 2: AI CATEGORIZATION =====
        log_message("Categorizing expenses with AI...")
        
        categorized_data = categorize_expenses(
            successful_extractions, 
            business_category=business_category,
            api_key=api_key
        )
        
        log_message(f"Categorized {len(categorized_data)} invoices")
        
        # ===== STEP 3: DUPLICATE DETECTION =====
        log_message("Detecting duplicate invoices...")
        
        duplicate_alerts = detect_duplicates(categorized_data)
        
        if duplicate_alerts:
            log_message(f"Found {len(duplicate_alerts)} potential duplicate(s)", "WARNING")
        else:
            log_message("No duplicates detected")
        
        # ===== STEP 4: GENERATE REPORTS =====
        log_message("Generating Excel report...")
        excel_path = generate_excel_report(
            categorized_data, 
            duplicate_alerts,
            currency=currency,
            output_path='output/expenses_data.xlsx'
        )
        log_message(f"Excel report created: {excel_path}")
        
        log_message("Generating PDF report...")
        pdf_path = generate_pdf_report(
            categorized_data,
            currency=currency,
            output_path='output/expense_report.pdf'
        )
        log_message(f"PDF report created: {pdf_path}")
        
        log_message("Generating tax-deductible summary...")
        tax_path = generate_tax_summary(
            categorized_data,
            tax_year=tax_year,
            currency=currency,
            output_path='output/tax_deductible_summary.pdf'
        )
        log_message(f"Tax summary created: {tax_path}")
        
        # ===== STEP 5: CREATE SUMMARY =====
        total_amount = sum(inv.get('total_amount', 0) or 0 for inv in categorized_data)
        
        # Detailed summary
        summary = generate_detailed_summary(
            categorized_data, 
            duplicate_alerts, 
            currency, 
            tax_year
        )
        write_output_file('processing_summary.txt', summary)
        
        # Success message
        success_msg = create_success_message(
            num_invoices=len(successful_extractions),
            total_amount=total_amount,
            currency=currency,
            num_duplicates=len(duplicate_alerts),
            failed_count=failed_extractions
        )
        write_output_file('result.txt', success_msg)
        
        # ===== COMPLETION =====
        log_message("=" * 60)
        log_message("PROCESSING COMPLETE - SUCCESS!")
        log_message("=" * 60)
        log_message(f"Total invoices processed: {len(successful_extractions)}")
        log_message(f"Total amount: {currency} {total_amount:,.2f}")
        log_message(f"Duplicates detected: {len(duplicate_alerts)}")
        log_message("All output files created successfully")
        
    except Exception as e:
        # Handle any unexpected errors
        error_msg = create_error_message(
            f"Unexpected error: {str(e)}",
            [
                "Check processing_log.txt for details",
                "Ensure all required dependencies are installed",
                "Verify invoice PDFs are valid",
                "Contact support if issue persists"
            ]
        )
        write_output_file('result.txt', error_msg)
        log_message(f"FATAL ERROR: {e}", "ERROR")
        
        import traceback
        log_message(traceback.format_exc(), "ERROR")
        sys.exit(1)


def generate_detailed_summary(invoices, duplicates, currency, tax_year):
    """Generate detailed processing summary"""
    
    summary = []
    summary.append("=" * 70)
    summary.append("INVOICE INTELLIGENCE - DETAILED PROCESSING SUMMARY")
    summary.append("=" * 70)
    summary.append("")
    
    # Overview
    total_amount = sum((inv.get('total_amount') or 0) for inv in invoices)
    summary.append(f"Processed Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    summary.append(f"Total Invoices: {len(invoices)}")
    summary.append(f"Total Amount: {currency} {total_amount:,.2f}")
    summary.append(f"Tax Year: {tax_year}")
    summary.append("")
    
    # Category breakdown
    from collections import defaultdict
    category_totals = defaultdict(float)
    
    for inv in invoices:
        for item in inv.get('line_items', []):
            category = item.get('category', 'Uncategorized')
            amount = item.get('amount') or 0
            category_totals[category] += amount
    
    if category_totals:
        summary.append("EXPENSE BREAKDOWN BY CATEGORY:")
        summary.append("-" * 70)
        for category, amount in sorted(category_totals.items(), key=lambda x: x[1], reverse=True):
            percentage = (amount / total_amount * 100) if total_amount > 0 else 0
            summary.append(f"  {category:<30} {currency} {amount:>10,.2f}  ({percentage:>5.1f}%)")
        summary.append("")
    
    # Vendor breakdown
    vendor_totals = defaultdict(float)
    for inv in invoices:
        vendor = inv.get('vendor', 'Unknown')
        amount = (inv.get('total_amount') or 0)
        vendor_totals[vendor] += amount
    
    summary.append("TOP VENDORS:")
    summary.append("-" * 70)
    top_vendors = sorted(vendor_totals.items(), key=lambda x: x[1], reverse=True)[:10]
    for vendor, amount in top_vendors:
        summary.append(f"  {vendor:<40} {currency} {amount:>10,.2f}")
    summary.append("")
    
    # Duplicates
    if duplicates:
        summary.append("⚠️  DUPLICATE ALERTS:")
        summary.append("-" * 70)
        for dup in duplicates:
            summary.append(f"  • {dup['description']}")
        summary.append("")
    
    # Individual invoices
    summary.append("INDIVIDUAL INVOICES:")
    summary.append("-" * 70)
    for i, inv in enumerate(invoices, 1):
        summary.append(f"\n{i}. {inv['file_name']}")
        summary.append(f"   Vendor: {inv.get('vendor', 'Unknown')}")
        summary.append(f"   Invoice #: {inv.get('invoice_number', 'N/A')}")
        summary.append(f"   Date: {inv.get('date', 'N/A')}")
        inv_amount = (inv.get('total_amount') or 0)
        summary.append(f"   Amount: {inv.get('currency', currency)} {inv_amount:,.2f}")
        summary.append(f"   Line Items: {len(inv.get('line_items', []))}")
        tax_amount = (inv.get('tax_amount') or 0)
        summary.append(f"   Tax: {inv.get('currency', currency)} {tax_amount:,.2f}")
    
    summary.append("")
    summary.append("=" * 70)
    summary.append("Generated by Invoice Intelligence Widget")
    summary.append("=" * 70)
    
    return "\n".join(summary)


if __name__ == "__main__":
    main()