import os
import pandas as pd
import numpy as np
from flask import Flask, render_template, request, flash, redirect, url_for, session, send_file, jsonify
from werkzeug.utils import secure_filename
import json
from datetime import datetime
from io import BytesIO
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import StandardScaler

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
    
    top_ctr = df.nlargest(3, 'ctr')
    top_conversion = df.nlargest(3, 'conversion_rate')
    worst_cpa = df.nlargest(3, 'cpa')
    
    if len(top_ctr) > 0:
        top_campaign = top_ctr.iloc[0]
        if top_campaign['ctr'] > summary['avg_ctr'] * 1.2:
            improvement = ((top_campaign['ctr'] / summary['avg_ctr']) - 1) * 100
            insights.append(f"{top_campaign['campaign_name']} is outperforming average CTR by {improvement:.1f}%. Consider increasing its budget to maximize reach.")
    
    if len(worst_cpa) > 0:
        worst_campaign = worst_cpa.iloc[0]
        if worst_campaign['cpa'] > summary['avg_cpa'] * 1.5:
            insights.append(f"{worst_campaign['campaign_name']} has a high cost per acquisition (${worst_campaign['cpa']:.2f}). Consider pausing or optimizing this campaign.")
    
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
    
    high_imp_low_conv = df[(df['impressions'] > df['impressions'].median()) & (df['conversion_rate'] < df['conversion_rate'].median())]
    if len(high_imp_low_conv) > 0:
        campaign = high_imp_low_conv.iloc[0]
        insights.append(f"{campaign['campaign_name']} is generating high impressions but low conversions. Consider revising ad creative or targeting.")
    
    if len(top_conversion) > 0:
        best_campaign = top_conversion.iloc[0]
        insights.append(f"{best_campaign['campaign_name']} has the highest conversion rate ({best_campaign['conversion_rate']:.2f}%). Use similar messaging and targeting for future campaigns.")
    
    return insights[:5]

def prepare_chart_data(df):
    """Prepare data for Chart.js visualizations"""
    top_campaigns = df.nlargest(10, 'spend').sort_values('cpa')
    
    cpa_chart = {
        'labels': top_campaigns['campaign_name'].tolist(),
        'values': top_campaigns['cpa'].round(2).tolist()
    }
    
    channel_data = df.groupby('channel')['conversions'].sum().reset_index()
    channel_chart = {
        'labels': channel_data['channel'].tolist(),
        'values': channel_data['conversions'].tolist()
    }
    
    return cpa_chart, channel_chart

def filter_by_date_range(df, start_date, end_date):
    """Filter campaigns by date range"""
    df['start_date'] = pd.to_datetime(df['start_date'])
    df['end_date'] = pd.to_datetime(df['end_date'])
    
    if start_date:
        start_dt = pd.to_datetime(start_date)
        df = df[df['start_date'] >= start_dt]
    
    if end_date:
        end_dt = pd.to_datetime(end_date)
        df = df[df['end_date'] <= end_dt]
    
    return df

def generate_ml_predictions(df):
    """
    Generate ML-based predictions for budget optimization and conversion forecasting
    Uses Linear Regression for predictions
    """
    predictions = {
        'budget_recommendations': [],
        'conversion_forecasts': []
    }
    
    if len(df) < 3:
        return predictions
    
    try:
        # Prepare features for ML model
        features = df[['impressions', 'clicks', 'spend']].values
        conversions = df['conversions'].values
        
        # Normalize features
        scaler = StandardScaler()
        features_scaled = scaler.fit_transform(features)
        
        # Train linear regression for conversion prediction
        model = LinearRegression()
        model.fit(features_scaled, conversions)
        
        # Generate budget optimization recommendations
        for idx, row in df.iterrows():
            current_spend = row['spend']
            current_conv = row['conversions']
            cpa = row['cpa']
            
            # Simulate 20% budget increase
            new_spend = current_spend * 1.2
            
            # Predict new conversions with increased budget
            new_features = np.array([[row['impressions'] * 1.15, row['clicks'] * 1.15, new_spend]])
            new_features_scaled = scaler.transform(new_features)
            predicted_conv = max(0, model.predict(new_features_scaled)[0])
            
            if predicted_conv > current_conv and cpa < df['cpa'].median():
                roi_improvement = ((predicted_conv / max(current_conv, 1)) - 1) * 100
                if roi_improvement > 5:
                    predictions['budget_recommendations'].append({
                        'campaign': row['campaign_name'],
                        'current_budget': current_spend,
                        'recommended_budget': new_spend,
                        'expected_conversions': int(predicted_conv),
                        'current_conversions': int(current_conv),
                        'roi_improvement': round(roi_improvement, 1)
                    })
        
        # Generate conversion forecasts by channel
        channel_data = df.groupby('channel').agg({
            'impressions': 'sum',
            'clicks': 'sum',
            'spend': 'sum',
            'conversions': 'sum'
        }).reset_index()
        
        for idx, row in channel_data.iterrows():
            # Project 30-day forecast with 10% growth assumption
            current_conv = row['conversions']
            projected_conv = int(current_conv * 1.1)
            
            predictions['conversion_forecasts'].append({
                'channel': row['channel'],
                'current_conversions': int(current_conv),
                'projected_conversions': projected_conv,
                'growth_rate': 10,
                'confidence': 'Medium'
            })
        
        # Sort by ROI improvement
        predictions['budget_recommendations'] = sorted(
            predictions['budget_recommendations'], 
            key=lambda x: x['roi_improvement'], 
            reverse=True
        )[:5]
        
    except Exception as e:
        print(f"ML prediction error: {e}")
    
    return predictions

def compare_campaigns(df, campaign_names):
    """Compare selected campaigns side by side"""
    comparison_df = df[df['campaign_name'].isin(campaign_names)]
    
    if len(comparison_df) == 0:
        return None
    
    comparison = comparison_df.to_dict('records')
    
    # Calculate comparison insights
    insights = []
    if len(comparison) >= 2:
        # Find best performer
        best_cpa = min(comparison, key=lambda x: x['cpa'])
        worst_cpa = max(comparison, key=lambda x: x['cpa'])
        
        if best_cpa['campaign_name'] != worst_cpa['campaign_name']:
            savings = worst_cpa['cpa'] - best_cpa['cpa']
            insights.append(f"{best_cpa['campaign_name']} has ${savings:.2f} lower CPA than {worst_cpa['campaign_name']}")
        
        best_ctr = max(comparison, key=lambda x: x['ctr'])
        insights.append(f"{best_ctr['campaign_name']} has the best CTR at {best_ctr['ctr']:.2f}%")
        
        best_conv = max(comparison, key=lambda x: x['conversion_rate'])
        insights.append(f"{best_conv['campaign_name']} leads in conversion rate at {best_conv['conversion_rate']:.2f}%")
    
    return {
        'campaigns': comparison,
        'insights': insights
    }

@app.route('/')
def index():
    """Landing page with upload form"""
    return render_template('index.html')

@app.route('/analyze', methods=['POST'])
def analyze():
    """
    Analyze uploaded CSV or sample data
    """
    try:
        use_sample = request.form.get('use_sample') == 'true'
        apply_filter = request.form.get('apply_filter') == 'true'
        
        # If applying date filter, use stored raw data
        if apply_filter and 'raw_campaigns_data' in session:
            df = pd.read_json(session['raw_campaigns_data'])
        elif use_sample:
            df = pd.read_csv('sample_data.csv')
            session['raw_campaigns_data'] = df.to_json()
            session['is_sample_data'] = True
        else:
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
            
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            df = pd.read_csv(filepath)
            session['raw_campaigns_data'] = df.to_json()
            session['is_sample_data'] = False
        
        missing_columns = [col for col in REQUIRED_COLUMNS if col not in df.columns]
        if missing_columns:
            flash(f'Missing required columns: {", ".join(missing_columns)}. Please check your CSV format.', 'error')
            return redirect(url_for('index'))
        
        # Get date range if provided
        start_date = request.form.get('start_date')
        end_date = request.form.get('end_date')
        
        # Apply date filter
        if start_date or end_date:
            df = filter_by_date_range(df, start_date, end_date)
            if len(df) == 0:
                flash('No campaigns found in the specified date range.', 'warning')
                return redirect(url_for('index'))
        
        # Calculate metrics
        df = calculate_metrics(df)
        
        # Store in session for export and comparison
        session['campaigns_data'] = df.to_json()
        
        # Store historical data
        current_summary = generate_summary(df)
        if 'previous_summary' not in session:
            session['previous_summary'] = None
        
        # Save current as previous for next upload
        session['current_summary'] = json.dumps(current_summary)
        
        # Generate summary
        summary = current_summary
        
        # Generate AI insights
        insights = generate_insights(df, summary)
        
        # Generate ML predictions
        ml_predictions = generate_ml_predictions(df)
        
        # Prepare chart data
        cpa_chart, channel_chart = prepare_chart_data(df)
        
        # Sort campaigns by CPA
        campaigns_sorted = df.sort_values('cpa').to_dict('records')
        
        # Get campaign names for comparison dropdown
        campaign_names = df['campaign_name'].tolist()
        
        # Get date range for display
        df['start_date'] = pd.to_datetime(df['start_date'])
        df['end_date'] = pd.to_datetime(df['end_date'])
        date_range = {
            'min_date': df['start_date'].min().strftime('%Y-%m-%d'),
            'max_date': df['end_date'].max().strftime('%Y-%m-%d')
        }
        
        # Calculate historical comparison if available
        historical_comparison = None
        if session.get('previous_summary'):
            prev = json.loads(session['previous_summary'])
            historical_comparison = {
                'spend_change': ((summary['total_spend'] / max(prev['total_spend'], 1)) - 1) * 100,
                'conversions_change': ((summary['total_conversions'] / max(prev['total_conversions'], 1)) - 1) * 100,
                'ctr_change': summary['avg_ctr'] - prev['avg_ctr'],
                'cpa_change': summary['avg_cpa'] - prev['avg_cpa'],
                'previous': prev
            }
        
        # Update previous summary for next comparison
        session['previous_summary'] = session.get('current_summary')
        
        return render_template(
            'results.html',
            summary=summary,
            campaigns=campaigns_sorted,
            insights=insights,
            ml_predictions=ml_predictions,
            cpa_chart_json=json.dumps(cpa_chart),
            channel_chart_json=json.dumps(channel_chart),
            campaign_names=campaign_names,
            date_range=date_range,
            historical_comparison=historical_comparison,
            start_date=start_date or '',
            end_date=end_date or ''
        )
        
    except Exception as e:
        flash(f'Error processing file: {str(e)}. Please ensure your CSV is properly formatted.', 'error')
        return redirect(url_for('index'))

@app.route('/compare', methods=['POST'])
def compare():
    """Compare selected campaigns"""
    try:
        selected_campaigns = request.form.getlist('compare_campaigns')
        
        if len(selected_campaigns) < 2:
            flash('Please select at least 2 campaigns to compare.', 'warning')
            return redirect(request.referrer or url_for('index'))
        
        if len(selected_campaigns) > 3:
            flash('Please select a maximum of 3 campaigns to compare.', 'warning')
            return redirect(request.referrer or url_for('index'))
        
        if 'campaigns_data' not in session:
            flash('No campaign data available. Please upload a CSV first.', 'error')
            return redirect(url_for('index'))
        
        df = pd.read_json(session['campaigns_data'])
        comparison = compare_campaigns(df, selected_campaigns)
        
        if not comparison:
            flash('Could not find selected campaigns.', 'error')
            return redirect(request.referrer or url_for('index'))
        
        return render_template('comparison.html', comparison=comparison)
        
    except Exception as e:
        flash(f'Error comparing campaigns: {str(e)}', 'error')
        return redirect(url_for('index'))

@app.route('/export/excel')
def export_excel():
    """Export campaign data as Excel file"""
    try:
        if 'campaigns_data' not in session:
            flash('No campaign data available. Please upload a CSV first.', 'error')
            return redirect(url_for('index'))
        
        df = pd.read_json(session['campaigns_data'])
        
        # Create Excel file in memory
        output = BytesIO()
        
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            # Campaign metrics sheet
            export_df = df[['campaign_name', 'channel', 'impressions', 'clicks', 'conversions', 
                           'spend', 'ctr', 'conversion_rate', 'cpc', 'cpa']]
            export_df.columns = ['Campaign Name', 'Channel', 'Impressions', 'Clicks', 'Conversions',
                                'Spend ($)', 'CTR (%)', 'Conv. Rate (%)', 'CPC ($)', 'CPA ($)']
            export_df.to_excel(writer, sheet_name='Campaign Metrics', index=False)
            
            # Summary sheet
            summary = generate_summary(df)
            summary_df = pd.DataFrame([{
                'Total Spend': f"${summary['total_spend']:,.2f}",
                'Total Impressions': f"{summary['total_impressions']:,}",
                'Total Clicks': f"{summary['total_clicks']:,}",
                'Total Conversions': f"{summary['total_conversions']:,}",
                'Average CTR': f"{summary['avg_ctr']:.2f}%",
                'Average CPA': f"${summary['avg_cpa']:.2f}"
            }])
            summary_df.to_excel(writer, sheet_name='Summary', index=False)
            
            # Channel performance sheet
            channel_perf = df.groupby('channel').agg({
                'impressions': 'sum',
                'clicks': 'sum',
                'conversions': 'sum',
                'spend': 'sum'
            }).reset_index()
            channel_perf['CPA'] = channel_perf['spend'] / channel_perf['conversions'].replace(0, 1)
            channel_perf.columns = ['Channel', 'Impressions', 'Clicks', 'Conversions', 'Spend ($)', 'CPA ($)']
            channel_perf.to_excel(writer, sheet_name='Channel Performance', index=False)
        
        output.seek(0)
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'marketmind_export_{timestamp}.xlsx'
        
        return send_file(
            output,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=filename
        )
        
    except Exception as e:
        flash(f'Error exporting data: {str(e)}', 'error')
        return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
