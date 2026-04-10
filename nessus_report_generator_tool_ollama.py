import pandas as pd
import subprocess
from datetime import datetime
import sys
import time

# -----------------------------
# CONFIG
# -----------------------------
MODELS = {
    "1": "phi3",
    "2": "deepseek-r1:8b"
}

# -----------------------------
# COOL HEADER / LOADER
# -----------------------------
def loader(msg="Processing"):
    for _ in range(3):
        for frame in ["|", "/", "-", "\\"]:
            sys.stdout.write(f"\r{msg} {frame}")
            sys.stdout.flush()
            time.sleep(0.2)
    print("\rDone!        ")

# -----------------------------
# OLLAMA CALL
# -----------------------------
def query_model(model, prompt):
    result = subprocess.run(
        ["ollama", "run", model],
        input=prompt.encode(),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )
    return result.stdout.decode()

# -----------------------------
# LOAD CSV
# -----------------------------
def load_csv(path):
    return pd.read_csv(path)

# -----------------------------
# DATA PROCESSING
# -----------------------------
def summarize_data(df):
    summary = {}

    summary['severity'] = df['Risk'].value_counts().to_dict()
    summary['top_hosts'] = df.groupby('Host').size().sort_values(ascending=False).head(5).to_dict()
    summary['top10'] = list(df['Name'].value_counts().head(10).index)
    summary['subnets'] = list(set([".".join(ip.split('.')[:3]) + ".0/24" for ip in df['Host']]))

    return summary

# -----------------------------
# GROUPED OBSERVATIONS
# -----------------------------
def grouped_observations(df):
    grouped = df.groupby(['Risk', 'Name'])
    result = ""

    for (risk, name), group in grouped:
        hosts = group['Host'].nunique()
        result += f"<h3>[{risk}] {name}</h3>"
        result += f"<p>Affected Hosts: {hosts}</p>"
        result += f"<p>Description: {group['Description'].iloc[0]}</p>"
        result += f"<p>Solution: {group['Solution'].iloc[0]}</p>"

    return result

# -----------------------------
# APPENDIX
# -----------------------------
def appendix(df):
    cols = ['Host','Port','Name','Risk','Description','Solution']
    sub = df[cols]
    html = sub.to_html(index=False)
    return html

# -----------------------------
# BAR CHART
# -----------------------------
def generate_bar_chart(severity):
    return f"""
    <canvas id='chart'></canvas>
    <script src='https://cdn.jsdelivr.net/npm/chart.js'></script>
    <script>
    new Chart(document.getElementById('chart'), {{
        type: 'bar',
        data: {{
            labels: {list(severity.keys())},
            datasets: [{{
                label: 'Severity Distribution',
                data: {list(severity.values())}
            }}]
        }},
        options: {{
            plugins: {{ title: {{ display: true, text: 'Severity Distribution' }} }},
            scales: {{
                y: {{ beginAtZero: true, title: {{ display: true, text: 'Count' }} }},
                x: {{ title: {{ display: true, text: 'Severity' }} }}
            }}
        }}
    }});
    </script>
    """

# -----------------------------
# HTML GENERATOR
# -----------------------------
def generate_html(summary, exec_summary, observations, appendix_html):
    today = datetime.now().strftime("%Y-%m-%d")
    chart = generate_bar_chart(summary['severity'])

    return f"""
    <html>
    <head>
    <style>
    @page {{ size: A4; margin: 20mm; }}
    body {{ font-family: 'Segoe UI'; background: linear-gradient(to right,#1e3c72,#2a5298); margin:0; }}
    .page {{ width:210mm; min-height:297mm; margin:20px auto; background:white; padding:40px; box-shadow:0 0 10px rgba(0,0,0,0.5); page-break-after:always; }}
    h1,h2 {{ text-align:center; }}
    </style>
    </head>
    <body>

    <div class='page'>
        <h1>Vulnerability Assessment Report</h1>
        <p>Date: {today}</p>
        <p>Client: {{CLIENT_NAME}}</p>
    </div>

    <div class='page'>
        <h2>Index</h2>
        <ul>
            <li>Executive Summary</li>
            <li>Detailed Observations</li>
            <li>Appendix</li>
        </ul>
    </div>

    <div class='page'>
        <h2>Executive Summary</h2>
        <p>{exec_summary}</p>

        <h3>Top 10 Issues</h3>
        <ul>{''.join([f'<li>{i}</li>' for i in summary['top10']])}</ul>

        <h3>Top Hosts</h3>
        <ul>{''.join([f'<li>{k}: {v}</li>' for k,v in summary['top_hosts'].items()])}</ul>

        {chart}
    </div>

    <div class='page'>
        <h2>Detailed Observations</h2>
        {observations}
    </div>

    <div class='page'>
        <h2>Appendix</h2>
        {appendix_html}
    </div>

    </body>
    </html>
    """

# -----------------------------
# MAIN
# -----------------------------
def main():
    print("Select Model:\n1. Phi-3\n2. DeepSeek")
    model_choice = input("Choice: ")
    model = MODELS.get(model_choice)

    if not model:
        print("Invalid model")
        return

    csv_path = input("Enter CSV path: ")

    loader("Loading CSV")
    df = load_csv(csv_path)

    loader("Processing Data")
    summary = summarize_data(df)

    prompt = f"""
You are a senior penetration tester writing for a CISO.

Write a professional executive summary.
Include:
- Business impact
- Risk overview
- Strategic recommendations
- Mention placeholders like {{CLIENT_NAME}}, {{SCAN_DATE}}

Data:
Severity: {summary['severity']}
Top Hosts: {summary['top_hosts']}
Subnets: {summary['subnets']}
"""

    loader("Generating Executive Summary")
    exec_summary = query_model(model, prompt)

    loader("Generating Observations")
    observations = grouped_observations(df)

    loader("Building Appendix")
    appendix_html = appendix(df)

    loader("Generating HTML Report")
    html = generate_html(summary, exec_summary, observations, appendix_html)

    with open("report.html","w") as f:
        f.write(html)

    print("\nReport Generated: report.html")

    # Feedback loop
    change = input("Do you want to modify the report? (yes/no): ")
    if change.lower() == "yes":
        user_prompt = input("Enter your changes: ")
        new_content = query_model(model, f"Modify this report as per: {user_prompt}\n\n{html}")
        with open("report_updated.html","w") as f:
            f.write(new_content)
        print("Updated report generated: report_updated.html")


if __name__ == "__main__":
    main()
