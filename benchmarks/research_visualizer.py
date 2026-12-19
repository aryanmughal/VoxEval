
from html import escape  # Import safe HTML text escaping
from statistics import mean  # Import descriptive mean calculation


class ResearchVisualizer:

    @staticmethod
    def context_groups(observations):

        groups = {}  # Initialize context performance groups

        for item in observations:

            if item["experiment_type"] != "context_length":

                continue  # Exclude unrelated experiment designs

            if item["study_role"] != "full_experiment":

                continue  # Exclude pilot observations

            if item["eligible_for_analysis"] is not True:

                continue  # Exclude ineligible inference observations

            target = item["target_tokens"]  # Retrieve the planned context condition

            latency = item["total_latency_seconds"]  # Retrieve total inference latency

            if target is None or latency is None:

                continue  # Preserve missing measurements without fabrication

            groups.setdefault(
                target,
                [],
            ).append(latency)  # Group latency by context condition

        return [
            {
                "target": target,
                "count": len(values),
                "mean_latency": mean(values),
            }
            for target, values in sorted(groups.items())
        ]  # Return descriptive context performance statistics

    @staticmethod
    def build_context_chart(groups):

        if not groups:

            return "<p>No eligible context measurements.</p>"  # Handle unavailable chart data

        maximum = max(
            item["mean_latency"]
            for item in groups
        ) or 1.0  # Determine the chart scaling factor

        bars = []  # Initialize chart HTML storage

        for item in groups:

            width = (
                item["mean_latency"] / maximum * 100
            )  # Scale the horizontal latency bar

            bars.append(
                f"""
                <div class="chart-row">
                    <div>{item['target']} tokens</div>
                    <div class="track">
                        <div class="bar"
                             style="width:{width:.2f}%">
                        </div>
                    </div>
                    <div>{item['mean_latency']:.3f} s</div>
                </div>
                """
            )  # Generate one descriptive chart row

        return "".join(bars)  # Return the complete chart

    def render(self, directory, summary, observations):

        groups = self.context_groups(
            observations
        )  # Calculate full-experiment context statistics

        chart = self.build_context_chart(
            groups
        )  # Generate the context latency visualization

        rows = []  # Initialize research table rows

        for item in observations:

            cells = [
                item["experiment_type"],
                item["study_role"],
                item["condition"] or item["mode"],
                item["target_tokens"],
                item["ttft_seconds"],
                item["total_latency_seconds"],
                item["tokens_per_second"],
                item["success"],
            ]  # Select common research table fields

            rows.append(
                "<tr>"
                + "".join(
                    f"<td>{escape(str(value)) if value is not None else '—'}</td>"
                    for value in cells
                )
                + "</tr>"
            )  # Generate escaped research table cells

        limitations = "".join(
            f"<li>{escape(item)}</li>"
            for item in summary["limitations"]
        )  # Generate the research limitations section

        html = f"""
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport"
                  content="width=device-width, initial-scale=1">
            <title>VoxEval AI Research Report</title>

            <style>
                body {{
                    font-family: Arial, sans-serif;
                    background: #f1f5f9;
                    color: #172033;
                    margin: 0;
                    padding: 30px;
                }}

                main {{
                    max-width: 1200px;
                    margin: auto;
                }}

                header {{
                    background: #10243c;
                    color: white;
                    padding: 30px;
                    border-radius: 12px;
                }}

                section {{
                    background: white;
                    padding: 24px;
                    margin-top: 20px;
                    border-radius: 12px;
                    border: 1px solid #dbe3ed;
                }}

                .cards {{
                    display: grid;
                    grid-template-columns:
                        repeat(auto-fit, minmax(180px, 1fr));
                    gap: 16px;
                    margin-top: 20px;
                }}

                .card {{
                    background: white;
                    padding: 20px;
                    border-radius: 10px;
                    border: 1px solid #dbe3ed;
                }}

                .value {{
                    font-size: 30px;
                    font-weight: bold;
                    color: #2563eb;
                    margin-top: 10px;
                }}

                .chart-row {{
                    display: grid;
                    grid-template-columns: 110px 1fr 90px;
                    align-items: center;
                    gap: 12px;
                    margin: 18px 0;
                }}

                .track {{
                    background: #e2e8f0;
                    border-radius: 5px;
                    overflow: hidden;
                }}

                .bar {{
                    background: #2563eb;
                    height: 22px;
                }}

                .table-container {{
                    overflow-x: auto;
                }}

                table {{
                    border-collapse: collapse;
                    width: 100%;
                    font-size: 13px;
                }}

                th, td {{
                    text-align: left;
                    padding: 12px;
                    border-bottom: 1px solid #e2e8f0;
                }}

                th {{
                    background: #10243c;
                    color: white;
                }}

                tr:nth-child(even) {{
                    background: #f8fafc;
                }}

                li {{
                    margin-bottom: 8px;
                }}
            </style>
        </head>

        <body>
            <main>
                <header>
                    <h1>VoxEval AI</h1>
                    <p>Consolidated LLM Performance Research Report</p>
                    <small>
                        Report ID: {escape(summary['report_id'])}
                    </small>
                </header>

                <div class="cards">
                    <div class="card">
                        Total observations
                        <div class="value">
                            {summary['observation_count']}
                        </div>
                    </div>

                    <div class="card">
                        Successful observations
                        <div class="value">
                            {summary['successful_observations']}
                        </div>
                    </div>

                    <div class="card">
                        Full experiment observations
                        <div class="value">
                            {summary['full_experiment_observations']}
                        </div>
                    </div>

                    <div class="card">
                        Pilot observations
                        <div class="value">
                            {summary['pilot_observations']}
                        </div>
                    </div>
                </div>

                <section>
                    <h2>Context Length vs Mean Total Latency</h2>
                    <p>
                        Eligible observations from the original
                        full context experiment only.
                    </p>
                    {chart}
                </section>

                <section>
                    <h2>Consolidated Research Observations</h2>

                    <div class="table-container">
                        <table>
                            <thead>
                                <tr>
                                    <th>Experiment</th>
                                    <th>Study role</th>
                                    <th>Condition</th>
                                    <th>Context target</th>
                                    <th>TTFT (s)</th>
                                    <th>Total latency (s)</th>
                                    <th>Tokens/s</th>
                                    <th>Success</th>
                                </tr>
                            </thead>

                            <tbody>
                                {''.join(rows)}
                            </tbody>
                        </table>
                    </div>
                </section>

                <section>
                    <h2>Research Limitations</h2>
                    <ul>{limitations}</ul>
                </section>
            </main>
        </body>
        </html>
        """  # Construct the standalone research dashboard

        path = directory / "research_report.html"  # Define the HTML report path

        path.write_text(
            html,
            encoding="utf-8",
        )  # Save the standalone research report

        return path  # Return the generated visualization path
