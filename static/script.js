const urlInput = document.getElementById('url-input');
const auditBtn = document.getElementById('audit-btn');
const errorMessage = document.getElementById('error-message');
const loadingIndicator = document.getElementById('loading');
const resultsSection = document.getElementById('results-section');
const newAuditBtn = document.getElementById('new-audit-btn');
const downloadPdfBtn = document.getElementById('download-pdf-btn');

// Declare the downloadPDF function
function downloadPDF() {
    console.log('[v0] Downloading PDF report');
    
    // Show loading state on button
    const originalText = downloadPdfBtn.textContent;
    downloadPdfBtn.textContent = '⏳ Generating PDF...';
    downloadPdfBtn.disabled = true;
    
    fetch('/download-pdf')
        .then(response => {
            if (!response.ok) {
                throw new Error('PDF download failed');
            }
            return response.blob();
        })
        .then(blob => {
            // Create a download link
            const url = window.URL.createObjectURL(blob);
            const link = document.createElement('a');
            link.href = url;
            link.download = `SEO_Report_${new Date().toISOString().split('T')[0]}.pdf`;
            document.body.appendChild(link);
            link.click();
            window.URL.revokeObjectURL(url);
            document.body.removeChild(link);
            
            console.log('[v0] PDF downloaded successfully');
            
            // Reset button
            downloadPdfBtn.textContent = originalText;
            downloadPdfBtn.disabled = false;
        })
        .catch(error => {
            console.error('[v0] PDF download error:', error);
            alert('Failed to download PDF: ' + error.message);
            
            // Reset button
            downloadPdfBtn.textContent = originalText;
            downloadPdfBtn.disabled = false;
        });
}

// Event listeners
auditBtn.addEventListener('click', performAudit);
newAuditBtn.addEventListener('click', resetForm);
downloadPdfBtn.addEventListener('click', downloadPDF);

urlInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter') {
        performAudit();
    }
});

function performAudit() {
    const url = urlInput.value.trim();

    // Clear previous errors
    errorMessage.style.display = 'none';
    errorMessage.textContent = '';

    console.log('[v0] Starting audit for URL:', url);

    if (!url) {
        showError('Please enter a URL');
        console.error('[v0] No URL provided');
        return;
    }

    // Hide results and show loading
    resultsSection.style.display = 'none';
    loadingIndicator.style.display = 'block';

    console.log('[v0] Sending fetch request to /audit endpoint');

    // Send request to backend
    fetch('/audit', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ url: url }),
    })
        .then((response) => {
            console.log('[v0] Response received, status:', response.status);
            if (!response.ok) {
                return response.json().then((data) => {
                    console.error('[v0] Backend error:', data.error);
                    throw new Error(data.error || 'An error occurred');
                });
            }
            return response.json();
        })
        .then((data) => {
            console.log('[v0] Data received from backend:', data);
            console.log('[v0] Lighthouse status:', data.lighthouse.status);
            console.log('[v0] Lighthouse data:', data.lighthouse);
            displayResults(data);
            loadingIndicator.style.display = 'none';
        })
        .catch((error) => {
            console.error('[v0] Fetch error:', error.message);
            console.error('[v0] Full error:', error);
            showError(error.message);
            loadingIndicator.style.display = 'none';
        });
}

function displayResults(data) {
    // Display URL
    document.getElementById('result-url').textContent = data.url;

    // Display SEO Score
    const seoScore = data.seo_score || 0;
    document.getElementById('seo-score-value').textContent = seoScore;
    document.getElementById('seo-score-bar').style.width = seoScore + '%';
    
    // Color score bar based on value
    const scoreBar = document.getElementById('seo-score-bar');
    if (seoScore >= 80) {
        scoreBar.style.background = '#10b981'; // Green
        document.getElementById('seo-score-feedback').textContent = 'Excellent SEO score! Your site is well optimized.';
    } else if (seoScore >= 60) {
        scoreBar.style.background = '#f59e0b'; // Amber
        document.getElementById('seo-score-feedback').textContent = 'Good SEO score. Consider improvements in flagged areas.';
    } else {
        scoreBar.style.background = '#ef4444'; // Red
        document.getElementById('seo-score-feedback').textContent = 'SEO score needs improvement. Review recommendations above.';
    }

    // SEO Results
    const seo = data.seo;

    // Title Tag
    document.getElementById('title-status').textContent = seo.title.exists ? 'Present' : 'Missing';
    document.getElementById('title-status').className = getStatusClass(seo.title.status);
    document.getElementById('title-content').textContent = seo.title.content;
    document.getElementById('title-length').textContent = seo.title.length;

    // Meta Description
    document.getElementById('meta-status').textContent = seo.meta_description.exists ? 'Present' : 'Missing';
    document.getElementById('meta-status').className = getStatusClass(seo.meta_description.status);
    document.getElementById('meta-content').textContent = seo.meta_description.content;
    document.getElementById('meta-length').textContent = seo.meta_description.length;

    // H1 Tags
    document.getElementById('h1-status').textContent = seo.h1_tags.status;
    document.getElementById('h1-status').className = getStatusClass(seo.h1_tags.status);
    document.getElementById('h1-count').textContent = seo.h1_tags.count;
    document.getElementById('h1-words').textContent = seo.h1_tags.total_words;

    // Body Text
    document.getElementById('body-words').textContent = seo.body.word_count;
    document.getElementById('body-status').textContent = seo.body.status;
    document.getElementById('body-status').className = getStatusClass(seo.body.status);

    // Images
    document.getElementById('img-total').textContent = seo.images.total;
    document.getElementById('img-with-alt').textContent = seo.images.with_alt;
    document.getElementById('img-without-alt').textContent = seo.images.without_alt;
    document.getElementById('img-status').textContent = seo.images.status;
    document.getElementById('img-status').className = getStatusClass(seo.images.status);

    // Internal Links
    document.getElementById('links-count').textContent = seo.internal_links.count;
    document.getElementById('links-status').textContent = seo.internal_links.status;
    document.getElementById('links-status').className = getStatusClass(seo.internal_links.status);

    // Display Top Keywords
    const keywordsList = document.getElementById('keywords-list');
    keywordsList.innerHTML = '';
    
    if (data.keywords && data.keywords.length > 0) {
        data.keywords.forEach((keyword, index) => {
            const keywordCard = document.createElement('div');
            keywordCard.style.cssText = `
                background: #f3f4f6;
                padding: 12px;
                border-radius: 6px;
                border-left: 4px solid #3b82f6;
                display: flex;
                justify-content: space-between;
                align-items: center;
            `;
            keywordCard.innerHTML = `
                <div>
                    <div style="font-weight: 600; color: #1f2937;">${keyword[0]}</div>
                    <div style="font-size: 12px; color: #6b7280;">Frequency: ${keyword[1]}</div>
                </div>
                <div style="font-size: 20px; font-weight: bold; color: #3b82f6;">#${index + 1}</div>
            `;
            keywordsList.appendChild(keywordCard);
        });
    } else {
        keywordsList.innerHTML = '<p style="grid-column: 1/-1; text-align: center; color: #6b7280;">No keywords extracted</p>';
    }

    // Lighthouse Results
    const lighthouse = data.lighthouse;
    if (lighthouse.status === 'Success' && lighthouse.performance !== null) {
        document.getElementById('lighthouse-results').style.display = 'block';
        document.getElementById('lighthouse-error').style.display = 'none';
        document.getElementById('lighthouse-performance').textContent = lighthouse.performance + '%';
        document.getElementById('lighthouse-accessibility').textContent = lighthouse.accessibility + '%';
        document.getElementById('lighthouse-best-practices').textContent = lighthouse.best_practices + '%';
    } else {
        document.getElementById('lighthouse-results').style.display = 'none';
        document.getElementById('lighthouse-error').style.display = 'block';
    }

    // Show results
    resultsSection.style.display = 'block';
    resultsSection.scrollIntoView({ behavior: 'smooth' });
}

function showError(message) {
    errorMessage.textContent = message;
    errorMessage.style.display = 'block';
}

function getStatusClass(status) {
    if (status === 'OK') {
        return 'status-ok';
    } else if (status.includes('Check recommended') || status.includes('short') || status.includes('no')) {
        return 'status-warning';
    } else if (status.includes('missing')) {
        return 'status-error';
    }
    return '';
}

function resetForm() {
    urlInput.value = '';
    urlInput.focus();
    resultsSection.style.display = 'none';
    errorMessage.style.display = 'none';
    loadingIndicator.style.display = 'none';
}
