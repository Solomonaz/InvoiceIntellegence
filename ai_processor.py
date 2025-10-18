"""
AI Processor Module - WITH FREE API SUPPORT
Handles AI-powered expense categorization and duplicate detection
Supports: Google Gemini, Groq, Hugging Face, OpenAI, Anthropic
"""

import json
import logging
import os
from typing import List, Dict, Optional
from utils import categorize_by_keywords, get_tax_deductible_categories

logger = logging.getLogger(__name__)


def categorize_expenses(invoices: List[Dict], business_category: str = "Other", 
                        api_key: str = "") -> List[Dict]:
    """
    Categorize expenses using AI or fallback to keyword matching
    
    Tries multiple free API providers in order:
    1. Google Gemini (best free option)
    2. Groq (fastest)
    3. Hugging Face
    4. OpenAI (if key provided)
    5. Anthropic (if key provided)
    6. Keyword fallback (no API needed)
    
    Args:
        invoices: List of invoice dictionaries
        business_category: Type of business for context
        api_key: API key (optional - tries env vars)
        
    Returns:
        List of invoices with categorized line items
    """
    
    # Try different AI providers
    providers = [
        ('gemini', _categorize_with_gemini),
        ('groq', _categorize_with_groq),
        ('huggingface', _categorize_with_huggingface),
        ('openai', _categorize_with_openai),
        ('anthropic', _categorize_with_anthropic),
    ]
    
    for provider_name, provider_func in providers:
        try:
            logger.info(f"Attempting AI categorization with {provider_name}...")
            result = provider_func(invoices, business_category)
            if result:
                logger.info(f"Successfully categorized with {provider_name}")
                return result
        except Exception as e:
            logger.warning(f"{provider_name} failed: {e}")
            continue
    
    # Fallback to keyword matching
    logger.warning("All AI providers failed, using keyword-based categorization")
    return _categorize_with_keywords(invoices)


def _categorize_with_gemini(invoices: List[Dict], business_category: str) -> Optional[List[Dict]]:
    """Categorize using Google Gemini API (FREE)"""
    
    api_key = os.environ.get('GEMINI_API_KEY') or os.environ.get('GOOGLE_API_KEY')
    if not api_key:
        return None
    
    try:
        import google.generativeai as genai
        
        genai.configure(api_key=api_key)
        
        # Try models in order of preference
        working_model = None
        for model_name in ['gemini-1.5-flash', 'gemini-1.5-pro', 'gemini-pro', 'gemini-1.0-pro']:
            try:
                working_model = genai.GenerativeModel(model_name)
                # Test if model works
                test_response = working_model.generate_content('Test')
                logger.info(f"Using Gemini model: {model_name}")
                break
            except Exception as e:
                logger.debug(f"Model {model_name} not available: {e}")
                continue
        
        if not working_model:
            logger.error("No Gemini models available")
            return None
        
        tax_deductible_cats = get_tax_deductible_categories()
        
        for invoice in invoices:
            line_items = invoice.get('line_items', [])
            
            if not line_items:
                line_items = [{
                    'description': invoice.get('vendor', 'Unknown vendor'),
                    'amount': invoice.get('total_amount', 0) or 0
                }]
                invoice['line_items'] = line_items
            
            descriptions = [item['description'] for item in line_items]
            
            prompt = f"""You are an expense categorization expert for a {business_category} business.

Categorize each expense into ONE of these categories:
{', '.join(tax_deductible_cats)}, Other

Also determine if each expense is typically tax-deductible (true/false).

Expenses to categorize:
{json.dumps(descriptions, indent=2)}

Return ONLY a JSON array with objects containing: category, tax_deductible
Example: [{{"category": "Office Supplies", "tax_deductible": true}}, ...]
"""
            
            response = working_model.generate_content(prompt)
            result_text = response.text.strip()
            
            # Clean JSON response
            if result_text.startswith('```json'):
                result_text = result_text.split('```json')[1].split('```')[0].strip()
            elif result_text.startswith('```'):
                result_text = result_text.split('```')[1].split('```')[0].strip()
            
            categorizations = json.loads(result_text)
            
            for item, cat_info in zip(line_items, categorizations):
                item['category'] = cat_info.get('category', 'Other')
                item['tax_deductible'] = cat_info.get('tax_deductible', False)
            
            logger.info(f"Gemini categorized {len(line_items)} items for {invoice['file_name']}")
        
        return invoices
        
    except ImportError:
        logger.warning("google-generativeai not installed: pip install google-generativeai")
        return None
    except Exception as e:
        logger.error(f"Gemini API error: {e}")
        return None


def _categorize_with_groq(invoices: List[Dict], business_category: str) -> Optional[List[Dict]]:
    """Categorize using Groq API (FREE, VERY FAST)"""
    
    api_key = os.environ.get('GROQ_API_KEY')
    if not api_key:
        return None
    
    try:
        from groq import Groq
        
        client = Groq(api_key=api_key)
        
        # Try models in order
        working_model = None
        for model_name in ['llama-3.3-70b-versatile', 'llama-3.1-70b-versatile', 'mixtral-8x7b-32768', 'gemma2-9b-it']:
            try:
                # Test if model works
                test_response = client.chat.completions.create(
                    model=model_name,
                    messages=[{"role": "user", "content": "Test"}],
                    max_tokens=5
                )
                working_model = model_name
                logger.info(f"Using Groq model: {model_name}")
                break
            except Exception as e:
                logger.debug(f"Model {model_name} not available: {e}")
                continue
        
        if not working_model:
            logger.error("No Groq models available")
            return None
        
        tax_deductible_cats = get_tax_deductible_categories()
        
        for invoice in invoices:
            line_items = invoice.get('line_items', [])
            
            if not line_items:
                line_items = [{
                    'description': invoice.get('vendor', 'Unknown vendor'),
                    'amount': invoice.get('total_amount', 0) or 0
                }]
                invoice['line_items'] = line_items
            
            descriptions = [item['description'] for item in line_items]
            
            prompt = f"""You are an expense categorization expert for a {business_category} business.

Categorize each expense into ONE of these categories:
{', '.join(tax_deductible_cats)}, Other

Also determine if each expense is typically tax-deductible (true/false).

Expenses to categorize:
{json.dumps(descriptions, indent=2)}

Return ONLY a JSON array with objects containing: category, tax_deductible
Example: [{{"category": "Office Supplies", "tax_deductible": true}}, ...]
"""
            
            response = client.chat.completions.create(
                model=working_model,
                messages=[
                    {"role": "system", "content": "You are an expense categorization expert. Return only valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=1000
            )
            
            result_text = response.choices[0].message.content.strip()
            
            # Clean JSON response
            if result_text.startswith('```json'):
                result_text = result_text.split('```json')[1].split('```')[0].strip()
            elif result_text.startswith('```'):
                result_text = result_text.split('```')[1].split('```')[0].strip()
            
            categorizations = json.loads(result_text)
            
            for item, cat_info in zip(line_items, categorizations):
                item['category'] = cat_info.get('category', 'Other')
                item['tax_deductible'] = cat_info.get('tax_deductible', False)
            
            logger.info(f"Groq categorized {len(line_items)} items for {invoice['file_name']}")
        
        return invoices
        
    except ImportError:
        logger.warning("groq not installed: pip install groq")
        return None
    except Exception as e:
        logger.error(f"Groq API error: {e}")
        return None


def _categorize_with_huggingface(invoices: List[Dict], business_category: str) -> Optional[List[Dict]]:
    """Categorize using Hugging Face API (FREE)"""
    
    api_key = os.environ.get('HUGGINGFACE_API_KEY') or os.environ.get('HF_TOKEN')
    if not api_key:
        return None
    
    try:
        from huggingface_hub import InferenceClient
        
        client = InferenceClient(token=api_key)
        tax_deductible_cats = get_tax_deductible_categories()
        
        for invoice in invoices:
            line_items = invoice.get('line_items', [])
            
            if not line_items:
                line_items = [{
                    'description': invoice.get('vendor', 'Unknown vendor'),
                    'amount': invoice.get('total_amount', 0)
                }]
                invoice['line_items'] = line_items
            
            descriptions = [item['description'] for item in line_items]
            
            prompt = f"""Categorize these business expenses for a {business_category}.
Categories: {', '.join(tax_deductible_cats)}, Other
Expenses: {json.dumps(descriptions)}
Return JSON array: [{{"category": "...", "tax_deductible": true/false}}]"""
            
            # Use chat completion instead of text generation
            response = client.chat_completion(
                messages=[{"role": "user", "content": prompt}],
                model="meta-llama/Llama-3.2-3B-Instruct",  # Updated model
                max_tokens=500
            )
            
            result_text = response.choices[0].message.content.strip()
            
            # Extract JSON from response
            if '```json' in result_text:
                result_text = result_text.split('```json')[1].split('```')[0].strip()
            elif '[' in result_text:
                start = result_text.index('[')
                end = result_text.rindex(']') + 1
                result_text = result_text[start:end]
            
            categorizations = json.loads(result_text)
            
            for item, cat_info in zip(line_items, categorizations):
                item['category'] = cat_info.get('category', 'Other')
                item['tax_deductible'] = cat_info.get('tax_deductible', False)
            
            logger.info(f"HuggingFace categorized {len(line_items)} items for {invoice['file_name']}")
        
        return invoices
        
    except ImportError:
        logger.warning("huggingface_hub not installed: pip install huggingface_hub")
        return None
    except Exception as e:
        logger.error(f"HuggingFace API error: {e}")
        return None


def _categorize_with_openai(invoices: List[Dict], business_category: str) -> Optional[List[Dict]]:
    """Categorize using OpenAI GPT (Limited free trial)"""
    
    api_key = os.environ.get('OPENAI_API_KEY')
    if not api_key:
        return None
    
    try:
        from openai import OpenAI
        
        client = OpenAI(api_key=api_key)
        tax_deductible_cats = get_tax_deductible_categories()
        
        for invoice in invoices:
            line_items = invoice.get('line_items', [])
            
            if not line_items:
                line_items = [{
                    'description': invoice.get('vendor', 'Unknown vendor'),
                    'amount': invoice.get('total_amount', 0)
                }]
                invoice['line_items'] = line_items
            
            descriptions = [item['description'] for item in line_items]
            
            prompt = f"""You are an expense categorization expert for a {business_category} business.

Categorize each expense into ONE of these categories:
{', '.join(tax_deductible_cats)}, Other

Also determine if each expense is typically tax-deductible (true/false).

Expenses to categorize:
{json.dumps(descriptions, indent=2)}

Return ONLY a JSON array with objects containing: category, tax_deductible
Example: [{{"category": "Office Supplies", "tax_deductible": true}}, ...]"""
            
            response = client.chat.completions.create(
                model="gpt-3.5-turbo",  # Cheaper than GPT-4
                messages=[
                    {"role": "system", "content": "You are an expense categorization expert. Return only valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=500
            )
            
            result_text = response.choices[0].message.content.strip()
            
            # Clean JSON
            if result_text.startswith('```json'):
                result_text = result_text.split('```json')[1].split('```')[0].strip()
            elif result_text.startswith('```'):
                result_text = result_text.split('```')[1].split('```')[0].strip()
            
            categorizations = json.loads(result_text)
            
            for item, cat_info in zip(line_items, categorizations):
                item['category'] = cat_info.get('category', 'Other')
                item['tax_deductible'] = cat_info.get('tax_deductible', False)
            
            logger.info(f"OpenAI categorized {len(line_items)} items for {invoice['file_name']}")
        
        return invoices
        
    except ImportError:
        logger.warning("openai not installed: pip install openai")
        return None
    except Exception as e:
        logger.error(f"OpenAI API error: {e}")
        return None


def _categorize_with_anthropic(invoices: List[Dict], business_category: str) -> Optional[List[Dict]]:
    """Categorize using Anthropic Claude (Limited free credit)"""
    
    api_key = os.environ.get('ANTHROPIC_API_KEY')
    if not api_key:
        return None
    
    try:
        from anthropic import Anthropic
        
        client = Anthropic(api_key=api_key)
        tax_deductible_cats = get_tax_deductible_categories()
        
        for invoice in invoices:
            line_items = invoice.get('line_items', [])
            
            if not line_items:
                line_items = [{
                    'description': invoice.get('vendor', 'Unknown vendor'),
                    'amount': invoice.get('total_amount', 0)
                }]
                invoice['line_items'] = line_items
            
            descriptions = [item['description'] for item in line_items]
            
            prompt = f"""Categorize these expenses for a {business_category} business into: {', '.join(tax_deductible_cats)}, Other

Expenses: {json.dumps(descriptions)}

Return only JSON: [{{"category": "...", "tax_deductible": true/false}}]"""
            
            response = client.messages.create(
                model="claude-3-haiku-20240307",  # Cheapest model
                max_tokens=500,
                messages=[{"role": "user", "content": prompt}]
            )
            
            result_text = response.content[0].text.strip()
            
            # Clean JSON
            if result_text.startswith('```json'):
                result_text = result_text.split('```json')[1].split('```')[0].strip()
            elif result_text.startswith('```'):
                result_text = result_text.split('```')[1].split('```')[0].strip()
            
            categorizations = json.loads(result_text)
            
            for item, cat_info in zip(line_items, categorizations):
                item['category'] = cat_info.get('category', 'Other')
                item['tax_deductible'] = cat_info.get('tax_deductible', False)
            
            logger.info(f"Anthropic categorized {len(line_items)} items for {invoice['file_name']}")
        
        return invoices
        
    except ImportError:
        logger.warning("anthropic not installed: pip install anthropic")
        return None
    except Exception as e:
        logger.error(f"Anthropic API error: {e}")
        return None


def _categorize_with_keywords(invoices: List[Dict]) -> List[Dict]:
    """Fallback categorization using keyword matching (NO API NEEDED)"""
    
    tax_deductible_cats = get_tax_deductible_categories()
    
    for invoice in invoices:
        line_items = invoice.get('line_items', [])
        
        if not line_items:
            line_items = [{
                'description': invoice.get('vendor', 'Unknown vendor'),
                'amount': invoice.get('total_amount', 0)
            }]
            invoice['line_items'] = line_items
        
        for item in line_items:
            category = categorize_by_keywords(item['description'])
            item['category'] = category
            item['tax_deductible'] = category in tax_deductible_cats
        
        logger.info(f"Keyword categorized {len(line_items)} items for {invoice['file_name']}")
    
    return invoices


def detect_duplicates(invoices: List[Dict]) -> List[Dict]:
    """
    Detect potential duplicate invoices
    
    Compares invoices based on:
    - Same vendor
    - Similar amount (within 5%)
    - Date within 7 days
    - Same invoice number
    
    Args:
        invoices: List of invoice dictionaries
        
    Returns:
        List of duplicate alert dictionaries
    """
    
    duplicates = []
    
    for i, inv1 in enumerate(invoices):
        for j, inv2 in enumerate(invoices[i+1:], start=i+1):
            
            # Check invoice number match
            if (inv1.get('invoice_number') and inv2.get('invoice_number') and
                inv1['invoice_number'] == inv2['invoice_number']):
                duplicates.append({
                    'type': 'invoice_number',
                    'invoice1': inv1['file_name'],
                    'invoice2': inv2['file_name'],
                    'invoice_number': inv1['invoice_number'],
                    'description': f"Same invoice number: {inv1['invoice_number']}"
                })
                continue
            
            # Check vendor + amount + date match
            vendor_match = (inv1.get('vendor') and inv2.get('vendor') and
                          inv1['vendor'].lower() == inv2['vendor'].lower())
            
            amount1 = inv1.get('total_amount', 0) or 0
            amount2 = inv2.get('total_amount', 0) or 0
            
            amount_match = False
            if amount1 > 0 and amount2 > 0:
                diff_percent = abs(amount1 - amount2) / max(amount1, amount2) * 100
                amount_match = diff_percent <= 5
            
            date_match = False
            if inv1.get('date') and inv2.get('date'):
                try:
                    from datetime import datetime
                    date1 = datetime.strptime(inv1['date'], '%Y-%m-%d')
                    date2 = datetime.strptime(inv2['date'], '%Y-%m-%d')
                    days_diff = abs((date1 - date2).days)
                    date_match = days_diff <= 7
                except:
                    pass
            
            if vendor_match and amount_match and date_match:
                duplicates.append({
                    'type': 'vendor_amount_date',
                    'invoice1': inv1['file_name'],
                    'invoice2': inv2['file_name'],
                    'vendor': inv1['vendor'],
                    'amount': amount1,
                    'date1': inv1.get('date'),
                    'date2': inv2.get('date'),
                    'description': f"Potential duplicate: {inv1['vendor']} - {amount1:.2f}"
                })
    
    logger.info(f"Detected {len(duplicates)} potential duplicate(s)")
    return duplicates