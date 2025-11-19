import os
import pandas as pd
from flask import Flask, render_template, request, flash, redirect, url_for
from werkzeug.utils import secure_filename
import json

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET")

# Configure upload settings
UPLOAD_FOLDER = '/tmp/uploads'
ALLOWED_EXTENSIONS = {'csv'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Ensure upload folder exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Required CSV columns
REQUIRED_COLUMNS = ['campaign_name', 'channel', 'impressions', 'clicks', 'conversions', 'spend', 'start_date', 'end_date']

def allowed_file(filename):
    """Check if file has allowed extension"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def calculate_metrics(df):
    """
    Calculate marketing metrics for each campaign
    - CTR = clicks / impressions
    - Conversion Rate = conversions / clicks
    - CPC = spend / clicks
    - CPA = spend / conversions
    """
    # Avoid division by zero
    df['ctr'] = df.apply(lambda row: (row['clicks'] / row['impressions'] * 100) if row['impressions'] > 0 else 0, axis=1)
    df['conversion_rate'] = df.apply(lambda row: (row['conversions'] / row['clicks'] * 100) if row['clicks'] > 0 else 0, axis=1)
    df['cpc'] = df.apply(lambda row: row['spend'] / max(row['clicks'], 1), axis=1)
    df['cpa'] = df.apply(lambda row: row['spend'] / max(row['conversions'], 1), axis=1)
    
    return df

def generate_summary(df):
    """Generate summary statistics across all campaigns"""
    summary = {
        'total_spend': df['spend'].sum(),
        'total_impressions': int(df['impressions'].sum()),
        'total_clicks': int(df['clicks'].sum()),
        'total_conversions': int(df['conversions'].sum()),
        'avg_ctr': df['ctr'].mean(),
        'avg_cpa': df['cpa'].mean()
    }
    return summary

def generate_insights(df, summary):
    """
    Generate rule-based "AI insights" based on campaign performance
    These are simulated insights using simple rules, not real ML
    """
    insights = []
    
    # Sort campaigns by various metrics
    top_ctr = df.nlargest(3, 'ctr')
    top_conversion = df.nlargest(3, 'conversion_rate')
    worst_cpa = df.nlargest(3, 'cpa')
    
    # Insight 1: Top CTR performers
    if len(top_ctr) > 0:
        top_campaign = top_ctr.iloc[0]
        if top_campaign['ctr'] > summary['avg_ctr'] * 1.2:  # 20% above average
            improvement = ((top_campaign['ctr'] / summary['avg_ctr']) - 1) * 100
            insights.append(f"{top_campaign['campaign_name']} is outperforming average CTR by {improvement:.1f}%. Consider increasing its budget to maximize reach.")
    
    # Insight 2: Poor conversion efficiency
    if len(worst_cpa) > 0:
        worst_campaign = worst_cpa.iloc[0]
        if worst_campaign['cpa'] > summary['avg_cpa'] * 1.5:  # 50% worse than average
            insights.append(f"{worst_campaign['campaign_name']} has a high cost per acquisition (${worst_campaign['cpa']:.2f}). Consider pausing or optimizing this campaign.")
    
    # Insight 3: Channel performance comparison
    channel_performance = df.groupby('channel').agg({
        'conversions': 'sum',
        'spend': 'sum'
    }).reset_index()
    channel_performance['channel_cpa'] = channel_performance['spend'] / channel_performance['conversions'].replace(0, 1)
    
    if len(channel_performance) > 1:
        best_channel = channel_performance.loc[channel_performance['channel_cpa'].idxmin()]
        worst_channel = channel_performance.loc[channel_performance['channel_cpa'].idxmax()]
        if best_channel['channel'] != worst_channel['channel']:
            insights.append(f"{best_channel['channel']} campaigns are delivering cheaper conversions (${best_channel['channel_cpa']:.2f} CPA) compared to {worst_channel['channel']} (${worst_channel['channel_cpa']:.2f} CPA).")
    
    # Insight 4: High impression but low conversion campaigns
    high_imp_low_conv = df[(df['impressions'] > df['impressions'].median()) & (df['conversion_rate'] < df['conversion_rate'].median())]
    if len(high_imp_low_conv) > 0:
        campaign = high_imp_low_conv.iloc[0]
        insights.append(f"{campaign['campaign_name']} is generating high impressions but low conversions. Consider revising ad creative or targeting.")
    
    # Insight 5: Best overall performer
    if len(top_conversion) > 0:
        best_campaign = top_conversion.iloc[0]
        insights.append(f"{best_campaign['campaign_name']} has the highest conversion rate ({best_campaign['conversion_rate']:.2f}%). Use similar messaging and targeting for future campaigns.")
    
    return insights[:5]  # Return top 5 insights

def prepare_chart_data(df):
    """Prepare data for Chart.js visualizations"""
    # Limit to top 10 campaigns by spend for readability
    top_campaigns = df.nlargest(10, 'spend').sort_values('cpa')
    
    # Chart 1: CPA per campaign
    cpa_chart = {
        'labels': top_campaigns['campaign_name'].tolist(),
        'values': top_campaigns['cpa'].round(2).tolist()
    }
    
    # Chart 2: Conversions by channel
    channel_data = df.groupby('channel')['conversions'].sum().reset_index()
    channel_chart = {
        'labels': channel_data['channel'].tolist(),
        'values': channel_data['conversions'].tolist()
    }
    
    return cpa_chart, channel_chart

@app.route('/')
def index():
    """Landing page with upload form"""
    return render_template('index.html')

@app.route('/analyze', methods=['POST'])
def analyze():
    """
    Analyze uploaded CSV or sample data
    - Validate CSV format
    - Calculate metrics
    - Generate insights
    - Render dashboard
    """
    try:
        # Check if using sample data
        use_sample = request.form.get('use_sample') == 'true'
        
        if use_sample:
            # Load sample data
            df = pd.read_csv('sample_data.csv')
        else:
            # Check if file was uploaded
            if 'file' not in request.files:
                flash('No file selected. Please upload a CSV file.', 'error')
                return redirect(url_for('index'))
            
            file = request.files['file']
            
            if file.filename == '':
                flash('No file selected. Please upload a CSV file.', 'error')
                return redirect(url_for('index'))
            
            if not allowed_file(file.filename):
                flash('Invalid file type. Please upload a CSV file.', 'error')
                return redirect(url_for('index'))
            
            # Save and read the uploaded file
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            df = pd.read_csv(filepath)
        
        # Validate required columns
        missing_columns = [col for col in REQUIRED_COLUMNS if col not in df.columns]
        if missing_columns:
            flash(f'Missing required columns: {", ".join(missing_columns)}. Please check your CSV format.', 'error')
            return redirect(url_for('index'))
        
        # Calculate metrics
        df = calculate_metrics(df)
        
        # Generate summary
        summary = generate_summary(df)
        
        # Generate AI insights
        insights = generate_insights(df, summary)
        
        # Prepare chart data
        cpa_chart, channel_chart = prepare_chart_data(df)
        
        # Sort campaigns by CPA (best performers first)
        campaigns_sorted = df.sort_values('cpa').to_dict('records')
        
        # Render results page
        return render_template(
            'results.html',
            summary=summary,
            campaigns=campaigns_sorted,
            insights=insights,
            cpa_chart_json=json.dumps(cpa_chart),
            channel_chart_json=json.dumps(channel_chart)
        )
        
    except Exception as e:
        flash(f'Error processing file: {str(e)}. Please ensure your CSV is properly formatted.', 'error')
        return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
