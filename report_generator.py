import logging
from typing import List, Dict
from datetime import datetime


def _create_summary_sheet(ws, invoices: List[Dict], currency: str):
    """Create summary sheet with all invoices - COMPREHENSIVE"""
    from openpyxl.styles import Font, PatternFill, Alignment
    
    # Title
    ws['A1'] = "Invoice Intelligence - Comprehensive Summary Report"
    ws['A1'].font = Font(size=16, bold=True)
    ws['A2'] = f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
    
    # Headers - COMPREHENSIVE
    headers = [
        'File Name', 'Type', 'Vendor', 'Invoice #', 'PO #', 'Date', 'Due Date',
        'Amount', 'Currency', 'Subtotal', 'Tax', 'Tax Rate%', 'Discount', 'Shipping',
        'Tax Deductible', 'Tax Deduct %', 'Items', 'Customer', 'Payment Method', 
        'Payment Terms', 'Vendor Email', 'Vendor Phone', 'Status'
    ]
    ws.append([])  # Empty row
    ws.append(headers)
    
    header_row = ws.max_row
    for col in range(1, len(headers) + 1):
        cell = ws.cell(header_row, col)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        cell.alignment = Alignment(horizontal="center")
    
    # Data rows
    for inv in invoices:
        ws.append([
            inv.get('file_name', 'N/A'),
            inv.get('file_type', 'pdf').upper(),
            inv.get('vendor', 'Unknown'),
            inv.get('invoice_number', 'N/A'),
            inv.get('purchase_order', 'N/A'),
            inv.get('date', 'N/A'),
            inv.get('due_date', 'N/A'),
            inv.get('total_amount') or 0,
            inv.get('currency', currency),
            inv.get('subtotal') or 0,
            inv.get('tax_amount') or 0,
            inv.get('tax_rate') or 0,
            inv.get('discount_amount') or 0,
            inv.get('shipping_amount') or 0,
            inv.get('tax_deductible_total') or 0,
            inv.get('tax_deductible_percentage') or 0,
            len(inv.get('line_items', [])),
            inv.get('customer_name', 'N/A'),
            inv.get('payment_method', 'N/A'),
            inv.get('payment_terms', 'N/A'),
            inv.get('vendor_email', 'N/A'),
            inv.get('vendor_phone', 'N/A'),
            'Success' if inv.get('extraction_success') else 'Failed'
        ])
    
    # Add totals
    ws.append([])
    total_row = ws.max_row
    ws[f'A{total_row}'] = 'TOTAL'
    ws[f'A{total_row}'].font = Font(bold=True)
    ws[f'H{total_row}'] = sum((inv.get('total_amount') or 0) for inv in invoices)
    ws[f'H{total_row}'].font = Font(bold=True)
    ws[f'J{total_row}'] = sum((inv.get('subtotal') or 0) for inv in invoices)
    ws[f'K{total_row}'] = sum((inv.get('tax_amount') or 0) for inv in invoices)
    ws[f'M{total_row}'] = sum((inv.get('discount_amount') or 0) for inv in invoices)
    ws[f'N{total_row}'] = sum((inv.get('shipping_amount') or 0) for inv in invoices)
    ws[f'O{total_row}'] = sum((inv.get('tax_deductible_total') or 0) for inv in invoices)
    ws[f'O{total_row}'].font = Font(bold=True, color="006400")
    
    # Adjust column widths
    column_widths = {
        'A': 25, 'B': 8, 'C': 25, 'D': 15, 'E': 12, 'F': 12, 'G': 12,
        'H': 12, 'I': 10, 'J': 12, 'K': 12, 'L': 10, 'M': 12, 'N': 12,
        'O': 15, 'P': 12, 'Q': 8, 'R': 20, 'S': 15, 'T': 15, 'U': 20, 'V': 15, 'W': 10
    }
    for col, width in column_widths.items():
        ws.column_dimensions[col].width = width
        """
        Report Generator Module
        Creates Excel spreadsheets and PDF reports with visualizations

        """

import pandas as pd
import logging
from typing import List, Dict
from datetime import datetime
import os

logger = logging.getLogger(__name__)


def generate_excel_report(invoices: List[Dict], duplicates: List[Dict], 
                         currency: str = "USD", output_path: str = "output/expenses_data.xlsx") -> str:
    """
    Generate comprehensive Excel report with multiple sheets
    
    Args:
        invoices: List of categorized invoice dictionaries
        duplicates: List of duplicate alerts
        currency: Currency code
        output_path: Path for output file
        
    Returns:
        Path to generated Excel file
    """
    
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from openpyxl.utils import get_column_letter
        
        logger.info("Generating Excel report...")
        
        # Create workbook
        wb = Workbook()
        
        # Remove default sheet
        if 'Sheet' in wb.sheetnames:
            wb.remove(wb['Sheet'])
        
        # Sheet 1: All Invoices Summary
        ws_summary = wb.create_sheet("Summary")
        _create_summary_sheet(ws_summary, invoices, currency)
        
        # Sheet 2: All Line Items
        ws_items = wb.create_sheet("All Line Items")
        _create_line_items_sheet(ws_items, invoices, currency)
        
        # Sheet 3: Category Breakdown
        ws_categories = wb.create_sheet("Category Breakdown")
        _create_category_breakdown_sheet(ws_categories, invoices, currency)
        
        # Sheet 4: Vendor Breakdown
        ws_vendors = wb.create_sheet("Vendor Breakdown")
        _create_vendor_breakdown_sheet(ws_vendors, invoices, currency)
        
        # Sheet 5: Tax Deductible
        ws_tax = wb.create_sheet("Tax Deductible")
        _create_tax_deductible_sheet(ws_tax, invoices, currency)
        
        # Sheet 6: Duplicates (if any)
        if duplicates:
            ws_duplicates = wb.create_sheet("Duplicate Alerts")
            _create_duplicates_sheet(ws_duplicates, duplicates)
        
        # Sheet 7: Detailed Invoice Info (NEW - All extracted fields)
        ws_details = wb.create_sheet("Detailed Info")
        _create_detailed_info_sheet(ws_details, invoices)
        
        # Save workbook
        wb.save(output_path)
        logger.info(f"Excel report saved: {output_path}")
        
        return output_path
        
    except Exception as e:
        logger.error(f"Error generating Excel report: {e}")
        raise


def _create_summary_sheet(ws, invoices: List[Dict], currency: str):
    """Create summary sheet with all invoices"""
    from openpyxl.styles import Font, PatternFill, Alignment
    
    # Title
    ws['A1'] = "Invoice Intelligence - Summary Report"
    ws['A1'].font = Font(size=16, bold=True)
    ws['A2'] = f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
    
    # Headers
    headers = ['File Name', 'Vendor', 'Invoice #', 'Date', 'Amount', 'Currency', 'Tax', 'Items', 'Status']
    ws.append([])  # Empty row
    ws.append(headers)
    
    header_row = ws.max_row
    for col in range(1, len(headers) + 1):
        cell = ws.cell(header_row, col)
        cell.font = Font(bold=True)
        cell.fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        cell.font = Font(color="FFFFFF", bold=True)
        cell.alignment = Alignment(horizontal="center")
    
    # Data rows
    for inv in invoices:
        ws.append([
            inv.get('file_name', 'N/A'),
            inv.get('vendor', 'Unknown'),
            inv.get('invoice_number', 'N/A'),
            inv.get('date', 'N/A'),
            inv.get('total_amount', 0) or 0,
            inv.get('currency', currency),
            inv.get('tax_amount', 0) or 0,
            len(inv.get('line_items', [])),
            'Success' if inv.get('extraction_success') else 'Failed'
        ])
    
    # Add totals
    ws.append([])
    total_row = ws.max_row
    ws[f'A{total_row}'] = 'TOTAL'
    ws[f'A{total_row}'].font = Font(bold=True)
    ws[f'E{total_row}'] = sum(inv.get('total_amount', 0) or 0 for inv in invoices)
    ws[f'E{total_row}'].font = Font(bold=True)
    ws[f'G{total_row}'] = sum(inv.get('tax_amount', 0) or 0 for inv in invoices)
    
    # Adjust column widths
    ws.column_dimensions['A'].width = 25
    ws.column_dimensions['B'].width = 25
    ws.column_dimensions['C'].width = 15
    ws.column_dimensions['D'].width = 12
    ws.column_dimensions['E'].width = 12
    ws.column_dimensions['F'].width = 10
    ws.column_dimensions['G'].width = 12
    ws.column_dimensions['H'].width = 8
    ws.column_dimensions['I'].width = 10


def _create_line_items_sheet(ws, invoices: List[Dict], currency: str):
    """Create sheet with all line items from all invoices"""
    from openpyxl.styles import Font, PatternFill, Alignment
    
    # Title
    ws['A1'] = "All Line Items"
    ws['A1'].font = Font(size=14, bold=True)
    
    # Headers
    headers = ['Invoice File', 'Vendor', 'Date', 'Item Description', 'Category', 'Amount', 'Tax Deductible']
    ws.append([])
    ws.append(headers)
    
    header_row = ws.max_row
    for col in range(1, len(headers) + 1):
        cell = ws.cell(header_row, col)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(start_color="70AD47", end_color="70AD47", fill_type="solid")
        cell.alignment = Alignment(horizontal="center")
    
    # Data rows
    for inv in invoices:
        for item in inv.get('line_items', []):
            ws.append([
                inv.get('file_name', 'N/A'),
                inv.get('vendor', 'Unknown'),
                inv.get('date', 'N/A'),
                item.get('description', 'N/A'),
                item.get('category', 'Other'),
                item.get('amount', 0),
                'Yes' if item.get('tax_deductible', False) else 'No'
            ])
    
    # Adjust column widths
    ws.column_dimensions['A'].width = 20
    ws.column_dimensions['B'].width = 20
    ws.column_dimensions['C'].width = 12
    ws.column_dimensions['D'].width = 40
    ws.column_dimensions['E'].width = 20
    ws.column_dimensions['F'].width = 12
    ws.column_dimensions['G'].width = 15


def _create_category_breakdown_sheet(ws, invoices: List[Dict], currency: str):
    """Create category breakdown sheet"""
    from openpyxl.styles import Font, PatternFill
    from collections import defaultdict
    
    # Title
    ws['A1'] = "Category Breakdown"
    ws['A1'].font = Font(size=14, bold=True)
    
    # Calculate totals by category
    category_totals = defaultdict(float)
    total_amount = 0
    
    for inv in invoices:
        for item in inv.get('line_items', []):
            category = item.get('category', 'Other')
            amount = item.get('amount', 0)
            # Handle None values
            if amount is None:
                amount = 0
            amount = float(amount)
            category_totals[category] += amount
            total_amount += amount
    
    # Headers
    ws.append([])
    ws.append(['Category', 'Total Amount', 'Percentage', '# of Items'])
    
    header_row = ws.max_row
    for col in range(1, 5):
        cell = ws.cell(header_row, col)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(start_color="FFC000", end_color="FFC000", fill_type="solid")
    
    # Sort by amount
    sorted_categories = sorted(category_totals.items(), key=lambda x: x[1], reverse=True)
    
    # Count items per category
    category_counts = defaultdict(int)
    for inv in invoices:
        for item in inv.get('line_items', []):
            category = item.get('category', 'Other')
            category_counts[category] += 1
    
    # Data rows
    for category, amount in sorted_categories:
        percentage = (amount / total_amount * 100) if total_amount > 0 else 0
        count = category_counts[category]
        ws.append([category, amount, f"{percentage:.1f}%", count])
    
    # Total row
    ws.append([])
    ws.append(['TOTAL', total_amount, '100.0%', sum(category_counts.values())])
    last_row = ws.max_row
    ws[f'A{last_row}'].font = Font(bold=True)
    ws[f'B{last_row}'].font = Font(bold=True)
    
    # Adjust widths
    ws.column_dimensions['A'].width = 30
    ws.column_dimensions['B'].width = 15
    ws.column_dimensions['C'].width = 12
    ws.column_dimensions['D'].width = 12


def _create_vendor_breakdown_sheet(ws, invoices: List[Dict], currency: str):
    """Create vendor breakdown sheet"""
    from openpyxl.styles import Font, PatternFill
    from collections import defaultdict
    
    # Title
    ws['A1'] = "Vendor Breakdown"
    ws['A1'].font = Font(size=14, bold=True)
    
    # Calculate totals by vendor
    vendor_totals = defaultdict(float)
    vendor_counts = defaultdict(int)
    
    for inv in invoices:
        vendor = inv.get('vendor', 'Unknown')
        amount = inv.get('total_amount', 0) or 0
        vendor_totals[vendor] += amount
        vendor_counts[vendor] += 1
    
    total_amount = sum(vendor_totals.values())
    
    # Headers
    ws.append([])
    ws.append(['Vendor', 'Total Amount', 'Percentage', '# of Invoices', 'Avg per Invoice'])
    
    header_row = ws.max_row
    for col in range(1, 6):
        cell = ws.cell(header_row, col)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(start_color="5B9BD5", end_color="5B9BD5", fill_type="solid")
    
    # Sort by amount
    sorted_vendors = sorted(vendor_totals.items(), key=lambda x: x[1], reverse=True)
    
    # Data rows
    for vendor, amount in sorted_vendors:
        percentage = (amount / total_amount * 100) if total_amount > 0 else 0
        count = vendor_counts[vendor]
        avg = amount / count if count > 0 else 0
        ws.append([vendor, amount, f"{percentage:.1f}%", count, avg])
    
    # Total row
    ws.append([])
    ws.append(['TOTAL', total_amount, '100.0%', sum(vendor_counts.values()), ''])
    last_row = ws.max_row
    ws[f'A{last_row}'].font = Font(bold=True)
    ws[f'B{last_row}'].font = Font(bold=True)
    
    # Adjust widths
    ws.column_dimensions['A'].width = 30
    ws.column_dimensions['B'].width = 15
    ws.column_dimensions['C'].width = 12
    ws.column_dimensions['D'].width = 15
    ws.column_dimensions['E'].width = 15


def _create_tax_deductible_sheet(ws, invoices: List[Dict], currency: str):
    """Create tax deductible expenses sheet"""
    from openpyxl.styles import Font, PatternFill
    from collections import defaultdict
    
    # Title
    ws['A1'] = "Tax Deductible Expenses"
    ws['A1'].font = Font(size=14, bold=True)
    
    # Calculate tax deductible by category
    category_tax_deductible = defaultdict(float)
    total_tax_deductible = 0
    total_all_expenses = 0
    
    for inv in invoices:
        for item in inv.get('line_items', []):
            amount = item.get('amount', 0)
            total_all_expenses += amount
            
            if item.get('tax_deductible', False):
                category = item.get('category', 'Other')
                category_tax_deductible[category] += amount
                total_tax_deductible += amount
    
    # Headers
    ws.append([])
    ws.append(['Category', 'Tax Deductible Amount', '% of Category Total'])
    
    header_row = ws.max_row
    for col in range(1, 4):
        cell = ws.cell(header_row, col)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(start_color="70AD47", end_color="70AD47", fill_type="solid")
    
    # Sort by amount
    sorted_categories = sorted(category_tax_deductible.items(), key=lambda x: x[1], reverse=True)
    
    # Data rows
    for category, amount in sorted_categories:
        ws.append([category, amount, ''])
    
    # Total row
    ws.append([])
    tax_deductible_percent = (total_tax_deductible / total_all_expenses * 100) if total_all_expenses > 0 else 0
    ws.append(['TOTAL TAX DEDUCTIBLE', total_tax_deductible, f'{tax_deductible_percent:.1f}% of all expenses'])
    last_row = ws.max_row
    ws[f'A{last_row}'].font = Font(bold=True)
    ws[f'B{last_row}'].font = Font(bold=True)
    ws[f'C{last_row}'].font = Font(bold=True, color="70AD47")
    
    # Adjust widths
    ws.column_dimensions['A'].width = 30
    ws.column_dimensions['B'].width = 20
    ws.column_dimensions['C'].width = 20


def _create_duplicates_sheet(ws, duplicates: List[Dict]):
    """Create duplicates alert sheet"""
    from openpyxl.styles import Font, PatternFill
    
    # Title
    ws['A1'] = "⚠️ Potential Duplicate Invoices"
    ws['A1'].font = Font(size=14, bold=True, color="FF0000")
    
    # Headers
    ws.append([])
    ws.append(['Type', 'Invoice 1', 'Invoice 2', 'Details'])
    
    header_row = ws.max_row
    for col in range(1, 5):
        cell = ws.cell(header_row, col)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(start_color="FF0000", end_color="FF0000", fill_type="solid")
    
    # Data rows
    for dup in duplicates:
        ws.append([
            dup.get('type', 'Unknown'),
            dup.get('invoice1', 'N/A'),
            dup.get('invoice2', 'N/A'),
            dup.get('description', 'N/A')
        ])
    
    # Adjust widths
    ws.column_dimensions['A'].width = 20
    ws.column_dimensions['B'].width = 25
    ws.column_dimensions['C'].width = 25
    ws.column_dimensions['D'].width = 40


def _create_detailed_info_sheet(ws, invoices: List[Dict]):
    """Create detailed information sheet with ALL extracted fields"""
    from openpyxl.styles import Font, PatternFill, Alignment
    
    # Title
    ws['A1'] = "Detailed Invoice Information - All Extracted Fields"
    ws['A1'].font = Font(size=14, bold=True)
    ws['A2'] = "Complete extraction of every field found in the invoices"
    
    row = 4
    
    for i, inv in enumerate(invoices, 1):
        # Invoice header
        ws[f'A{row}'] = f"INVOICE {i}: {inv.get('file_name', 'N/A')}"
        ws[f'A{row}'].font = Font(size=12, bold=True, color="FFFFFF")
        ws[f'A{row}'].fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        ws.merge_cells(f'A{row}:D{row}')
        row += 1
        
        # All fields organized by category
        fields = [
            ('BASIC INFORMATION', [
                ('File Type', inv.get('file_type', 'N/A')),
                ('Invoice Number', inv.get('invoice_number', 'N/A')),
                ('Purchase Order', inv.get('purchase_order', 'N/A')),
                ('Date', inv.get('date', 'N/A')),
                ('Due Date', inv.get('due_date', 'N/A')),
            ]),
            ('VENDOR INFORMATION', [
                ('Vendor Name', inv.get('vendor', 'N/A')),
                ('Vendor Address', inv.get('vendor_address', 'N/A')),
                ('Vendor Phone', inv.get('vendor_phone', 'N/A')),
                ('Vendor Email', inv.get('vendor_email', 'N/A')),
                ('Vendor Website', inv.get('vendor_website', 'N/A')),
                ('Vendor Tax ID', inv.get('vendor_tax_id', 'N/A')),
            ]),
            ('CUSTOMER INFORMATION', [
                ('Customer Name', inv.get('customer_name', 'N/A')),
                ('Customer Address', inv.get('customer_address', 'N/A')),
            ]),
            ('AMOUNTS & CURRENCY', [
                ('Currency', inv.get('currency', 'N/A')),
                ('Subtotal', inv.get('subtotal', 'N/A')),
                ('Tax Amount', inv.get('tax_amount', 'N/A')),
                ('Tax Rate', f"{inv.get('tax_rate', 'N/A')}%" if inv.get('tax_rate') else 'N/A'),
                ('Discount', inv.get('discount_amount', 'N/A')),
                ('Shipping', inv.get('shipping_amount', 'N/A')),
                ('Total Amount', inv.get('total_amount', 'N/A')),
                ('Tax Deductible Total', inv.get('tax_deductible_total', 0)),
                ('Tax Deductible %', f"{inv.get('tax_deductible_percentage', 0):.1f}%"),
            ]),
            ('PAYMENT INFORMATION', [
                ('Payment Method', inv.get('payment_method', 'N/A')),
                ('Payment Terms', inv.get('payment_terms', 'N/A')),
                ('Bank Details', str(inv.get('bank_details', 'N/A'))),
            ]),
            ('ADDITIONAL INFORMATION', [
                ('Notes', inv.get('notes', 'N/A')),
                ('Terms & Conditions', inv.get('terms_conditions', 'N/A')),
                ('Line Items Count', len(inv.get('line_items', []))),
            ]),
        ]
        
        for section_title, section_fields in fields:
            # Section header
            ws[f'B{row}'] = section_title
            ws[f'B{row}'].font = Font(bold=True, color="4472C4")
            row += 1
            
            # Section fields
            for field_name, field_value in section_fields:
                ws[f'C{row}'] = field_name
                ws[f'C{row}'].font = Font(italic=True)
                ws[f'D{row}'] = field_value
                row += 1
            
            row += 1  # Empty row between sections
        
        row += 2  # Extra space between invoices
    
    # Adjust widths
    ws.column_dimensions['A'].width = 5
    ws.column_dimensions['B'].width = 25
    ws.column_dimensions['C'].width = 25
    ws.column_dimensions['D'].width = 50


def generate_pdf_report(invoices: List[Dict], currency: str = "USD", 
                       output_path: str = "output/expense_report.pdf") -> str:
    """
    Generate PDF report with visualizations
    
    Args:
        invoices: List of categorized invoices
        currency: Currency code
        output_path: Path for output file
        
    Returns:
        Path to generated PDF file
    """
    
    try:
        import matplotlib
        matplotlib.use('Agg')  # Non-interactive backend
        import matplotlib.pyplot as plt
        from collections import defaultdict
        from reportlab.lib.pagesizes import letter
        from reportlab.pdfgen import canvas
        from reportlab.lib.utils import ImageReader
        from reportlab.lib import colors
        
        logger.info("Generating PDF report...")
        
        # Calculate category breakdown
        category_totals = defaultdict(float)
        total_amount = 0
        
        for inv in invoices:
            for item in inv.get('line_items', []):
                category = item.get('category', 'Other')
                amount = item.get('amount') or 0
                category_totals[category] += amount
                total_amount += amount
        
        # Create charts only if we have data
        if not category_totals or total_amount == 0:
            logger.warning("No data for PDF charts, creating simple report")
            return _generate_simple_pdf(invoices, currency, output_path)
        
        # Create charts
        fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(11, 8.5))
        fig.suptitle('Invoice Intelligence - Expense Report', fontsize=16, fontweight='bold')
        
        # Chart 1: Category Pie Chart
        if category_totals:
            categories = list(category_totals.keys())
            amounts = list(category_totals.values())
            
            ax1.pie(amounts, labels=categories, autopct='%1.1f%%', startangle=90)
            ax1.set_title('Expenses by Category')
        
        # Chart 2: Top Vendors Bar Chart
        vendor_totals = defaultdict(float)
        for inv in invoices:
            vendor = inv.get('vendor', 'Unknown')
            amount = (inv.get('total_amount') or 0)
            vendor_totals[vendor] += amount
        
        if vendor_totals and sum(vendor_totals.values()) > 0:
            top_vendors = sorted(vendor_totals.items(), key=lambda x: x[1], reverse=True)[:10]
            vendors = [v[0][:20] for v in top_vendors]  # Truncate long names
            amounts = [v[1] for v in top_vendors]
            
            ax2.barh(vendors, amounts, color='skyblue')
            ax2.set_xlabel(f'Amount ({currency})')
            ax2.set_title('Top 10 Vendors')
            ax2.invert_yaxis()
        else:
            ax2.text(0.5, 0.5, 'No vendor data', ha='center', va='center', transform=ax2.transAxes)
        
        # Chart 3: Monthly Spending Trend
        monthly_totals = defaultdict(float)
        for inv in invoices:
            if inv.get('date'):
                try:
                    date_obj = datetime.strptime(inv['date'], '%Y-%m-%d')
                    month_key = date_obj.strftime('%Y-%m')
                    amount = (inv.get('total_amount') or 0)
                    monthly_totals[month_key] += amount
                except:
                    pass
        
        if monthly_totals and sum(monthly_totals.values()) > 0:
            sorted_months = sorted(monthly_totals.items())
            months = [m[0] for m in sorted_months]
            amounts = [m[1] for m in sorted_months]
            
            ax3.plot(months, amounts, marker='o', linestyle='-', linewidth=2, color='green')
            ax3.set_xlabel('Month')
            ax3.set_ylabel(f'Amount ({currency})')
            ax3.set_title('Monthly Spending Trend')
            ax3.tick_params(axis='x', rotation=45)
        else:
            ax3.text(0.5, 0.5, 'No date data', ha='center', va='center', transform=ax3.transAxes)
        
        # Chart 4: Summary Statistics
        ax4.axis('off')
        
        # Calculate tax deductible total
        tax_deductible_total = 0
        for inv in invoices:
            for item in inv.get('line_items', []):
                if item.get('tax_deductible', False):
                    tax_deductible_total += item.get('amount', 0)
        
        tax_deductible_percent = (tax_deductible_total / total_amount * 100) if total_amount > 0 else 0
        
        stats_text = f"""SUMMARY STATISTICS

Total Invoices: {len(invoices)}
Total Amount: {currency} {total_amount:,.2f}
Average per Invoice: {currency} {total_amount / len(invoices) if invoices else 0:,.2f}

Tax Deductible: {currency} {tax_deductible_total:,.2f}
Tax Deductible %: {tax_deductible_percent:.1f}%

Number of Categories: {len(category_totals)}
Number of Vendors: {len(vendor_totals)}

Report Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}
"""
        
        ax4.text(0.1, 0.5, stats_text, fontsize=11, verticalalignment='center',
                family='monospace', bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
        
        plt.tight_layout()
        
        # Save chart as temporary image
        chart_path = 'output/temp_chart.png'
        plt.savefig(chart_path, dpi=150, bbox_inches='tight')
        plt.close()
        
        # Create PDF with ReportLab
        c = canvas.Canvas(output_path, pagesize=letter)
        width, height = letter
        
        # Add title
        c.setFont("Helvetica-Bold", 20)
        c.drawString(50, height - 50, "Invoice Intelligence - Expense Report")
        
        c.setFont("Helvetica", 10)
        c.drawString(50, height - 70, f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Add chart image
        img = ImageReader(chart_path)
        c.drawImage(img, 30, height - 650, width=550, height=425, preserveAspectRatio=True)
        
        # Add footer
        c.setFont("Helvetica-Oblique", 8)
        c.drawString(50, 30, "Generated by Invoice Intelligence Widget")
        
        c.save()
        
        # Clean up temp file
        if os.path.exists(chart_path):
            os.remove(chart_path)
        
        logger.info(f"PDF report saved: {output_path}")
        return output_path
        
    except Exception as e:
        logger.error(f"Error generating PDF report: {e}")
        # Create a simple text-based PDF if visualization fails
        return _generate_simple_pdf(invoices, currency, output_path)


def _generate_simple_pdf(invoices: List[Dict], currency: str, output_path: str) -> str:
    """Generate simple text-based PDF if visualization fails"""
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas
    from reportlab.lib.colors import HexColor
    from collections import defaultdict
    
    c = canvas.Canvas(output_path, pagesize=letter)
    width, height = letter
    
    # Title
    c.setFont("Helvetica-Bold", 18)
    c.drawString(50, height - 50, "Invoice Intelligence - Expense Report")
    
    c.setFont("Helvetica", 10)
    c.drawString(50, height - 70, f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    y = height - 110
    
    # Summary
    c.setFont("Helvetica-Bold", 14)
    c.drawString(50, y, "Summary")
    y -= 30
    
    total_amount = sum(inv.get('total_amount', 0) or 0 for inv in invoices)
    
    c.setFont("Helvetica", 11)
    c.drawString(70, y, f"Total Invoices: {len(invoices)}")
    y -= 20
    c.drawString(70, y, f"Total Amount: {currency} {total_amount:,.2f}")
    y -= 40
    
    # Category breakdown
    c.setFont("Helvetica-Bold", 14)
    c.drawString(50, y, "Category Breakdown")
    y -= 25
    
    category_totals = defaultdict(float)
    for inv in invoices:
        for item in inv.get('line_items', []):
            category = item.get('category', 'Other')
            amount = item.get('amount', 0)
            category_totals[category] += amount
    
    c.setFont("Helvetica", 10)
    sorted_categories = sorted(category_totals.items(), key=lambda x: x[1], reverse=True)
    
    for category, amount in sorted_categories[:15]:  # Top 15
        percentage = (amount / total_amount * 100) if total_amount > 0 else 0
        c.drawString(70, y, f"{category}: {currency} {amount:,.2f} ({percentage:.1f}%)")
        y -= 18
        
        if y < 100:  # New page if needed
            c.showPage()
            y = height - 50
            c.setFont("Helvetica", 10)
    
    c.save()
    return output_path


def generate_tax_summary(invoices: List[Dict], tax_year: int, currency: str = "USD",
                        output_path: str = "output/tax_deductible_summary.pdf") -> str:
    """
    Generate tax-deductible expenses summary PDF
    
    Args:
        invoices: List of categorized invoices
        tax_year: Tax year
        currency: Currency code
        output_path: Path for output file
        
    Returns:
        Path to generated PDF file
    """
    
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.pdfgen import canvas
        from reportlab.lib.colors import HexColor
        from collections import defaultdict
        
        logger.info("Generating tax summary...")
        
        c = canvas.Canvas(output_path, pagesize=letter)
        width, height = letter
        
        # Title
        c.setFont("Helvetica-Bold", 20)
        c.drawString(50, height - 50, f"Tax Deductible Expenses - {tax_year}")
        
        c.setFont("Helvetica", 10)
        c.drawString(50, height - 70, f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Disclaimer
        c.setFont("Helvetica-Oblique", 9)
        c.setFillColor(HexColor('#FF0000'))
        disclaimer = "DISCLAIMER: This is for informational purposes only. Consult a tax professional for advice."
        c.drawString(50, height - 90, disclaimer)
        c.setFillColor(HexColor('#000000'))
        
        y = height - 130
        
        # Calculate tax deductible by category
        category_tax_deductible = defaultdict(float)
        total_tax_deductible = 0
        total_all_expenses = 0
        item_count = defaultdict(int)
        
        for inv in invoices:
            for item in inv.get('line_items', []):
                amount = item.get('amount', 0)
                total_all_expenses += amount
                
                if item.get('tax_deductible', False):
                    category = item.get('category', 'Other')
                    category_tax_deductible[category] += amount
                    total_tax_deductible += amount
                    item_count[category] += 1
        
        # Summary box
        c.setFont("Helvetica-Bold", 14)
        c.drawString(50, y, "Summary")
        y -= 25
        
        c.setFont("Helvetica", 11)
        c.drawString(70, y, f"Total Expenses: {currency} {total_all_expenses:,.2f}")
        y -= 20
        
        c.setFont("Helvetica-Bold", 11)
        c.setFillColor(HexColor('#006400'))
        c.drawString(70, y, f"Total Tax Deductible: {currency} {total_tax_deductible:,.2f}")
        c.setFillColor(HexColor('#000000'))
        y -= 20
        
        tax_percent = (total_tax_deductible / total_all_expenses * 100) if total_all_expenses > 0 else 0
        c.setFont("Helvetica", 11)
        c.drawString(70, y, f"Percentage Deductible: {tax_percent:.1f}%")
        y -= 40
        
        # Category breakdown
        c.setFont("Helvetica-Bold", 14)
        c.drawString(50, y, "Tax Deductible Expenses by Category")
        y -= 25
        
        # Table headers
        c.setFont("Helvetica-Bold", 10)
        c.drawString(70, y, "Category")
        c.drawString(280, y, "Amount")
        c.drawString(380, y, "# Items")
        c.drawString(480, y, "% of Total")
        y -= 3
        
        # Line under headers
        c.line(70, y, 550, y)
        y -= 15
        
        # Sort by amount
        sorted_categories = sorted(category_tax_deductible.items(), key=lambda x: x[1], reverse=True)
        
        c.setFont("Helvetica", 10)
        for category, amount in sorted_categories:
            if y < 100:  # New page if needed
                c.showPage()
                c.setFont("Helvetica", 10)
                y = height - 50
            
            percentage = (amount / total_all_expenses * 100) if total_all_expenses > 0 else 0
            count = item_count[category]
            
            # Truncate category name if too long
            display_category = category[:28] + "..." if len(category) > 28 else category
            
            c.drawString(70, y, display_category)
            c.drawString(280, y, f"{currency} {amount:,.2f}")
            c.drawString(380, y, str(count))
            c.drawString(480, y, f"{percentage:.1f}%")
            y -= 18
        
        # Total line
        y -= 5
        c.line(70, y, 550, y)
        y -= 20
        
        c.setFont("Helvetica-Bold", 10)
        c.drawString(70, y, "TOTAL")
        c.drawString(280, y, f"{currency} {total_tax_deductible:,.2f}")
        c.drawString(380, y, str(sum(item_count.values())))
        c.drawString(480, y, f"{tax_percent:.1f}%")
        
        # Important notes
        y -= 50
        if y < 200:
            c.showPage()
            y = height - 50
        
        c.setFont("Helvetica-Bold", 12)
        c.drawString(50, y, "Important Notes:")
        y -= 25
        
        c.setFont("Helvetica", 9)
        notes = [
            "• This summary is based on automated categorization and may contain errors.",
            "• Always consult with a qualified tax professional before filing taxes.",
            "• Keep all original receipts and invoices for tax audit purposes.",
            "• Business meal deductions may be subject to 50% limitation.",
            "• Some categories may require additional documentation or have specific rules.",
            "• State and local tax rules may differ from federal regulations."
        ]
        
        for note in notes:
            c.drawString(70, y, note)
            y -= 18
        
        # Footer
        c.setFont("Helvetica-Oblique", 8)
        c.drawString(50, 30, f"Generated by Invoice Intelligence Widget for Tax Year {tax_year}")
        c.drawString(50, 20, "This document is not a substitute for professional tax advice.")
        
        c.save()
        
        logger.info(f"Tax summary saved: {output_path}")
        return output_path
        
    except Exception as e:
        logger.error(f"Error generating tax summary: {e}")
        raise