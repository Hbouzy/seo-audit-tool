from flask import Flask, render_template, request, jsonify, send_file
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import json
import shutil
import subprocess
import os
from xml.sax.saxutils import escape as xml_escape
from datetime import datetime
from collections import Counter
import re
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.units import inch
from reportlab.lib import colors
from io import BytesIO

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'lighthouse-reports'

# Create lighthouse-reports directory if it doesn't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

def validate_url(url):
    """Validate URL format (http/https only)"""
    try:
        result = urlparse(url)
        return result.scheme in ('http', 'https') and bool(result.netloc)
    except ValueError:
        return False

def fetch_webpage(url):
    """Fetch webpage HTML"""
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'text/html,application/xhtml+xml',
        }
        response = requests.get(url, timeout=15, headers=headers)
        response.raise_for_status()
        # Many servers omit a charset; fall back to the detected encoding
        # so titles and keywords are not garbled.
        if not response.encoding or response.encoding.lower() in ('iso-8859-1', 'latin-1'):
            response.encoding = response.apparent_encoding or 'utf-8'
        return response.text
    except Exception as e:
        return None

def extract_keywords(html):
    """Extract top keywords from HTML content"""
    soup = BeautifulSoup(html, 'html.parser')
    
    # Remove script and style elements
    for tag in soup(['script', 'style']):
        tag.decompose()
    
    text = soup.get_text(separator=' ', strip=True).lower()
    
    # Remove common stop words
    stop_words = {
        'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
        'of', 'with', 'is', 'are', 'was', 'were', 'be', 'been', 'being',
        'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could',
        'should', 'may', 'might', 'must', 'can', 'by', 'as', 'from', 'up',
        'about', 'into', 'through', 'during', 'before', 'after', 'above',
        'below', 'between', 'under', 'again', 'further', 'then', 'once',
        'here', 'there', 'when', 'where', 'why', 'how', 'all', 'each',
        'every', 'both', 'few', 'more', 'most', 'other', 'some', 'such',
        'no', 'nor', 'not', 'only', 'own', 'same', 'so', 'than', 'too',
        'very', 'just', 'that', 'this', 'these', 'those', 'am', 'i', 'you'
    }
    
    # Extract words (2+ characters, alphanumeric)
    words = re.findall(r'\b[a-z]{2,}\b', text)
    
    # Filter stop words and count
    filtered_words = [w for w in words if w not in stop_words and len(w) > 2]
    word_freq = Counter(filtered_words)
    
    # Get top 10 keywords
    top_keywords = word_freq.most_common(10)
    return top_keywords

def calculate_seo_score(seo_results):
    """Calculate overall SEO score (0-100)"""
    score = 0
    max_score = 0
    
    # Title tag (15 points)
    max_score += 15
    if seo_results['title']['exists'] and 30 <= seo_results['title']['length'] <= 60:
        score += 15
    elif seo_results['title']['exists']:
        score += 10
    
    # Meta description (15 points)
    max_score += 15
    if seo_results['meta_description']['exists'] and 120 <= seo_results['meta_description']['length'] <= 160:
        score += 15
    elif seo_results['meta_description']['exists']:
        score += 10
    
    # H1 tags (15 points)
    max_score += 15
    if seo_results['h1_tags']['count'] == 1:
        score += 15
    elif seo_results['h1_tags']['count'] > 0:
        score += 8
    
    # Body text (15 points)
    max_score += 15
    if seo_results['body']['word_count'] > 300:
        score += 15
    elif seo_results['body']['word_count'] > 100:
        score += 8
    
    # Image alt text (20 points)
    max_score += 20
    if seo_results['images']['total'] == 0:
        score += 20
    else:
        alt_percentage = (seo_results['images']['with_alt'] / seo_results['images']['total']) * 100
        if alt_percentage == 100:
            score += 20
        else:
            score += int((alt_percentage / 100) * 20)
    
    # Internal links (20 points)
    max_score += 20
    if seo_results['internal_links']['count'] > 0:
        score += 20
    
    # Calculate percentage
    seo_score = int((score / max_score) * 100) if max_score > 0 else 0
    return seo_score

def analyze_seo(html, url):
    """Perform SEO analysis on HTML"""
    soup = BeautifulSoup(html, 'html.parser')
    results = {}
    
    # Title tag analysis
    title_tag = soup.find('title')
    results['title'] = {
        'exists': title_tag is not None,
        'content': title_tag.get_text() if title_tag else 'Missing',
        'length': len(title_tag.get_text()) if title_tag else 0,
        'status': 'OK' if (title_tag and 30 <= len(title_tag.get_text()) <= 60) else 'Check recommended'
    }
    
    # Meta description analysis
    meta_desc = soup.find('meta', attrs={'name': 'description'})
    results['meta_description'] = {
        'exists': meta_desc is not None,
        'content': meta_desc.get('content', '') if meta_desc else 'Missing',
        'length': len(meta_desc.get('content', '')) if meta_desc else 0,
        'status': 'OK' if (meta_desc and 120 <= len(meta_desc.get('content', '')) <= 160) else 'Check recommended'
    }
    
    # H1 tags analysis
    h1_tags = soup.find_all('h1')
    h1_words = sum(len(h1.get_text().split()) for h1 in h1_tags)
    results['h1_tags'] = {
        'count': len(h1_tags),
        'total_words': h1_words,
        'status': 'OK' if len(h1_tags) == 1 else 'Check recommended'
    }
    
    # Body text word count
    for tag in soup(['script', 'style']):
        tag.decompose()
    body_text = soup.get_text(separator=' ', strip=True)
    body_word_count = len(body_text.split())
    results['body'] = {
        'word_count': body_word_count,
        'status': 'OK' if body_word_count > 300 else 'Content is short'
    }
    
    # Image alt attributes analysis
    images = soup.find_all('img')
    images_with_alt = sum(1 for img in images if img.get('alt'))
    images_without_alt = len(images) - images_with_alt
    results['images'] = {
        'total': len(images),
        'with_alt': images_with_alt,
        'without_alt': images_without_alt,
        'status': 'OK' if images_without_alt == 0 else f'{images_without_alt} images missing alt text'
    }
    
    # Internal links
    base_domain = urlparse(url).netloc
    internal_links = set()
    for link in soup.find_all('a', href=True):
        href = link['href']
        if href.startswith('#') or href.startswith('javascript:'):
            continue
        full_url = urljoin(url, href)
        if urlparse(full_url).netloc == base_domain:
            internal_links.add(full_url)
    
    results['internal_links'] = {
        'count': len(internal_links),
        'status': 'OK' if len(internal_links) > 0 else 'No internal links found'
    }
    
    return results

def run_lighthouse(url):
    """Run Google Lighthouse if the CLI is available; degrade gracefully if not."""
    lighthouse_path = os.environ.get('LIGHTHOUSE_PATH') or shutil.which('lighthouse')
    if not lighthouse_path:
        return {
            "performance": None,
            "accessibility": None,
            "best_practices": None,
            "status": "Lighthouse not installed",
            "error": "Install the Lighthouse CLI (npm install -g lighthouse) to enable page-speed metrics."
        }
    try:
        report_file = os.path.join(app.config['UPLOAD_FOLDER'], 'report.json')

        result = subprocess.run([
            lighthouse_path,
            url,
            "--output=json",
            f"--output-path={report_file}",
            "--preset=desktop",
            "--only-categories=performance,accessibility,best-practices",
            "--quiet",
            "--no-enable-error-reporting",
            "--chrome-flags=--headless"
        ], capture_output=True, text=True, timeout=180)

        if result.returncode != 0:
            return {
                "performance": None,
                "accessibility": None,
                "best_practices": None,
                "status": "Lighthouse failed",
                "error": (result.stderr or result.stdout or "Unknown error").strip()
            }

        if not os.path.exists(report_file):
            return {
                "performance": None,
                "accessibility": None,
                "best_practices": None,
                "status": "Report not generated",
                "error": "report.json was not created."
            }

        with open(report_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        cats = data.get("categories", {})

        return {
            "performance": int(round(cats.get("performance", {}).get("score", 0) * 100)),
            "accessibility": int(round(cats.get("accessibility", {}).get("score", 0) * 100)),
            "best_practices": int(round(cats.get("best-practices", {}).get("score", 0) * 100)),
            "status": "Success"
        }

    except Exception as e:
        return {
            "performance": None,
            "accessibility": None,
            "best_practices": None,
            "status": f"Error: {str(e)}"
        }


@app.route('/')
def index():
    return render_template('index.html')

@app.route('/audit', methods=['POST'])
def audit():
    data = request.get_json(silent=True) or {}
    url = (data.get('url') or '').strip()
    
    # Validate URL
    if not url:
        return jsonify({'error': 'Please enter a URL'}), 400
    
    if not url.startswith(('http://', 'https://')):
        url = 'https://' + url
    
    if not validate_url(url):
        return jsonify({'error': 'Invalid URL format'}), 400
    
    # Fetch webpage
    html = fetch_webpage(url)
    if html is None:
        return jsonify({'error': 'Unable to fetch webpage. Check URL and try again.'}), 400
    
    # Perform SEO analysis
    seo_results = analyze_seo(html, url)
    
    # Extract keywords
    keywords = extract_keywords(html)
    
    # Calculate SEO score
    seo_score = calculate_seo_score(seo_results)
    
    # Run Lighthouse
    lighthouse_results = run_lighthouse(url)
    
    # Store data for PDF download
    report_data = {
        'url': url,
        'seo': seo_results,
        'keywords': keywords,
        'seo_score': seo_score,
        'lighthouse': lighthouse_results,
        'timestamp': datetime.now().isoformat()
    }
    
    # Store in temporary file
    report_file = os.path.join(app.config['UPLOAD_FOLDER'], 'last_report.json')
    with open(report_file, 'w') as f:
        json.dump(report_data, f)
    
    return jsonify(report_data)

@app.route('/download-pdf', methods=['GET'])
def download_pdf():
    """Generate and download PDF report"""
    try:
        report_file = os.path.join(app.config['UPLOAD_FOLDER'], 'last_report.json')
        
        if not os.path.exists(report_file):
            return jsonify({'error': 'No report available'}), 400
        
        with open(report_file, 'r') as f:
            report_data = json.load(f)
        
        # Create PDF
        pdf_buffer = BytesIO()
        doc = SimpleDocTemplate(pdf_buffer, pagesize=letter)
        styles = getSampleStyleSheet()
        story = []
        
        # Custom styles
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#1f2937'),
            spaceAfter=6,
            alignment=1
        )
        
        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontSize=14,
            textColor=colors.HexColor('#374151'),
            spaceAfter=12,
            spaceBefore=12
        )
        
        # Title
        story.append(Paragraph("SEO Audit Report", title_style))
        story.append(Paragraph(f"Website: {xml_escape(str(report_data['url']))}", styles['Normal']))
        story.append(Paragraph(f"Generated: {report_data['timestamp'][:10]}", styles['Normal']))
        story.append(Spacer(1, 0.3*inch))
        
        # SEO Score
        seo_score = report_data.get('seo_score', 0)
        score_color = colors.HexColor('#10b981') if seo_score >= 80 else colors.HexColor('#f59e0b') if seo_score >= 60 else colors.HexColor('#ef4444')
        story.append(Paragraph(f"SEO Score: <font color='{score_color.hexval()}'><b>{seo_score}/100</b></font>", styles['Heading2']))
        story.append(Spacer(1, 0.2*inch))
        
        # On-Page SEO
        story.append(Paragraph("On-Page SEO Analysis", heading_style))
        
        seo = report_data['seo']
        seo_data = [
            ['Element', 'Status', 'Details'],
            ['Title Tag', seo['title']['status'], f"{seo['title']['length']} chars"],
            ['Meta Description', seo['meta_description']['status'], f"{seo['meta_description']['length']} chars"],
            ['H1 Tags', seo['h1_tags']['status'], f"Count: {seo['h1_tags']['count']}"],
            ['Body Content', seo['body']['status'], f"{seo['body']['word_count']} words"],
            ['Images Alt Text', seo['images']['status'], f"{seo['images']['with_alt']}/{seo['images']['total']} with alt"],
            ['Internal Links', seo['internal_links']['status'], f"Total: {seo['internal_links']['count']}"],
        ]
        
        seo_table = Table(seo_data)
        seo_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#374151')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#f9fafb')),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey),
            ('FONTSIZE', (0, 1), (-1, -1), 10),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f9fafb')]),
        ]))
        story.append(seo_table)
        story.append(Spacer(1, 0.3*inch))
        
        # Top Keywords
        story.append(Paragraph("Top Keywords", heading_style))
        keywords = report_data.get('keywords', [])
        if keywords:
            keyword_data = [['Keyword', 'Frequency']]
            for keyword, count in keywords:
                keyword_data.append([keyword, str(count)])
            
            keyword_table = Table(keyword_data)
            keyword_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#374151')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 11),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#f9fafb')),
                ('GRID', (0, 0), (-1, -1), 1, colors.grey),
                ('FONTSIZE', (0, 1), (-1, -1), 10),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f9fafb')]),
            ]))
            story.append(keyword_table)
            story.append(Spacer(1, 0.3*inch))
        
        # Lighthouse Scores
        lighthouse = report_data.get('lighthouse', {})
        if lighthouse.get('status') == 'Success':
            story.append(Paragraph("Page Speed & Quality Metrics (Lighthouse)", heading_style))
            
            lighthouse_data = [
                ['Metric', 'Score'],
                ['Performance', f"{lighthouse.get('performance', 0)}"],
                ['Accessibility', f"{lighthouse.get('accessibility', 0)}"],
                ['Best Practices', f"{lighthouse.get('best_practices', 0)}"],
            ]
            
            lighthouse_table = Table(lighthouse_data)
            lighthouse_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#374151')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#f9fafb')),
                ('GRID', (0, 0), (-1, -1), 1, colors.grey),
                ('FONTSIZE', (0, 1), (-1, -1), 11),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f9fafb')]),
            ]))
            story.append(lighthouse_table)
        
        # Build PDF
        doc.build(story)
        pdf_buffer.seek(0)
        
        return send_file(
            pdf_buffer,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f"SEO_Report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        )
    
    except Exception as e:
        return jsonify({'error': f'PDF generation failed: {str(e)}'}), 500


if __name__ == '__main__':
    app.run(
        host=os.environ.get('HOST', '127.0.0.1'),
        port=int(os.environ.get('PORT', '5000')),
        debug=os.environ.get('FLASK_DEBUG', '').lower() in ('1', 'true', 'yes'),
    )
