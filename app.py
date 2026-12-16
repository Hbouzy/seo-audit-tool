from flask import Flask, render_template, request
import requests
from bs4 import BeautifulSoup

app = Flask(__name__)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/audit', methods=['POST'])
def audit():
    url = request.form['url']
    try:
        response = requests.get(url)
        soup = BeautifulSoup(response.text, 'html.parser')

        seo_results = {
            'title': soup.title.string if soup.title else 'N/A',
            'meta_description': soup.find('meta', attrs={'name': 'description'}),
            'h1': [h1.get_text(strip=True) for h1 in soup.find_all('h1')],
            'word_count': len(soup.get_text().split()),
            'image_alt_issues': len([img for img in soup.find_all('img') if not img.get('alt')]),
        }

        if seo_results['meta_description']:
            seo_results['meta_description'] = seo_results['meta_description'].get('content')

        return render_template('results.html', url=url, seo=seo_results)
    
    except Exception as e:
        return render_template('error.html', error=str(e))

if __name__ == '__main__':
    app.run(debug=True)
