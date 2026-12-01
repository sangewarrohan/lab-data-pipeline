"""Typer CLI for Lab Data Pipeline."""

import logging
from pathlib import Path
from typing import Annotated, Optional

import typer
from rich.console import Console
from rich.table import Table

from lab_pipeline.pipeline import (
    run_full_pipeline,
    run_generate_only,
    run_validate_only,
    run_load_only,
    run_reports_only,
    run_charts_only,
    run_report_only,
)
from lab_pipeline.config import settings

app = typer.Typer(
    name="lab-pipeline",
    help="Lab Data Pipeline - Process synthetic lab/clinic CSV data through validation, PostgreSQL, and HTML reports.",
    add_completion=False,
    rich_markup_mode="rich",
)

console = Console()


def setup_logging(level: str = "INFO"):
    """Configure logging."""
    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%H:%M:%S",
    )


@app.callback()
def main(
    log_level: Annotated[
        str,
        typer.Option("--log-level", "-l", help="Logging level", case_sensitive=False),
    ] = "INFO",
):
    """Lab Data Pipeline CLI."""
    setup_logging(log_level)
    settings.output_dir.mkdir(parents=True, exist_ok=True)


@app.command()
def run(
    num_rows: Annotated[int, typer.Option("--rows", "-n", help="Number of synthetic rows to generate")] = 1000,
    bad_ratio: Annotated[float, typer.Option("--bad-ratio", "-b", help="Ratio of invalid rows (0.0-1.0)")] = 0.1,
    seed: Annotated[Optional[int], typer.Option("--seed", "-s", help="Random seed for reproducibility")] = None,
    csv_path: Annotated[Optional[Path], typer.Option("--csv", "-c", help="Path to existing CSV (skip generation)")] = None,
    output: Annotated[Optional[Path], typer.Option("--output", "-o", help="Output HTML report path")] = None,
):
    """Run the complete pipeline: generate → migrate → load → report → charts → HTML."""
    console.rule("[bold blue]Lab Data Pipeline - Full Run[/bold blue]")

    try:
        result = run_full_pipeline(
            num_rows=num_rows,
            bad_ratio=bad_ratio,
            seed=seed,
            csv_path=csv_path,
            output_path=output,
        )

        _print_summary(result)
        console.print(f"\n[green]✓[/green] Report saved to: [bold]{result['report_path']}[/bold]")

    except Exception as e:
        console.print(f"\n[red]✗ Pipeline failed:[/red] {e}")
        raise typer.Exit(1)


@app.command()
def generate(
    num_rows: Annotated[int, typer.Option("--rows", "-n", help="Number of rows to generate")] = 1000,
    bad_ratio: Annotated[float, typer.Option("--bad-ratio", "-b", help="Ratio of invalid rows")] = 0.1,
    seed: Annotated[Optional[int], typer.Option("--seed", "-s", help="Random seed")] = None,
    output: Annotated[Optional[Path], typer.Option("--output", "-o", help="Output CSV path")] = None,
):
    """Generate synthetic lab data CSV."""
    console.rule("[bold blue]Generate Synthetic Data[/bold blue]")

    try:
        csv_path = run_generate_only(
            num_rows=num_rows,
            bad_ratio=bad_ratio,
            seed=seed,
            output_path=output,
        )
        console.print(f"[green]✓[/green] Generated: [bold]{csv_path}[/bold] ({num_rows} rows)")
    except Exception as e:
        console.print(f"[red]✗ Generation failed:[/red] {e}")
        raise typer.Exit(1)


@app.command()
def validate(
    csv_path: Annotated[Path, typer.Argument(help="Path to CSV file to validate")],
):
    """Validate CSV data and show validation results."""
    console.rule("[bold blue]Validate Data[/bold blue]")

    try:
        result = run_validate_only(csv_path)

        console.print(f"Total rows: {result['total_rows']}")
        console.print(f"Valid rows: {result['valid_rows']}")
        console.print(f"Invalid rows: {result['invalid_rows']}")

        if result['errors']:
            table = Table(title="Validation Errors", show_header=True)
            table.add_column("Error Type", style="cyan")
            table.add_column("Count", style="red", justify="right")

            for error, count in result['errors'].items():
                table.add_row(error, str(count))

            console.print(table)
        else:
            console.print("[green]✓ No validation errors[/green]")

    except Exception as e:
        console.print(f"[red]✗ Validation failed:[/red] {e}")
        raise typer.Exit(1)


@app.command()
def load(
    csv_path: Annotated[Path, typer.Argument(help="Path to CSV file to load")],
):
    """Load CSV data into PostgreSQL."""
    console.rule("[bold blue]Load Data to PostgreSQL[/bold blue]")

    try:
        result = run_load_only(csv_path)

        console.print(f"[green]✓[/green] Loaded {result['inserted']} rows")
        console.print(f"  Skipped (duplicates): {result['skipped']}")
        console.print(f"  Validation errors logged: {result['validation_errors']}")

    except Exception as e:
        console.print(f"[red]✗ Load failed:[/red] {e}")
        raise typer.Exit(1)


@app.command()
def report(
    output: Annotated[Optional[Path], typer.Option("--output", "-o", help="Output HTML report path")] = None,
):
    """Generate HTML report from existing database data."""
    console.rule("[bold blue]Generate HTML Report[/bold blue]")

    try:
        report_path = run_report_only(output)
        console.print(f"[green]✓[/green] Report saved to: [bold]{report_path}[/bold]")

    except Exception as e:
        console.print(f"[red]✗ Report generation failed:[/red] {e}")
        raise typer.Exit(1)


@app.command()
def reports():
    """Run SQL reports and show summary."""
    console.rule("[bold blue]SQL Reports[/bold blue]")

    try:
        results = run_reports_only()

        table = Table(show_header=True)
        table.add_column("Report", style="cyan")
        table.add_column("Rows", style="green", justify="right")

        for name, count in results.items():
            table.add_row(name, str(count))

        console.print(table)

    except Exception as e:
        console.print(f"[red]✗ Reports failed:[/red] {e}")
        raise typer.Exit(1)


@app.command()
def charts():
    """Generate charts and show summary."""
    console.rule("[bold blue]Generate Charts[/bold blue]")

    try:
        chart_names = run_charts_only()

        console.print(f"[green]✓[/green] Generated {len(chart_names)} charts:")
        for name in chart_names:
            console.print(f"  • {name}")

    except Exception as e:
        console.print(f"[red]✗ Charts failed:[/red] {e}")
        raise typer.Exit(1)


@app.command()
def migrate():
    """Run database migrations."""
    console.rule("[bold blue]Run Migrations[/bold blue]")

    try:
        from lab_pipeline.load import run_migrations
        run_migrations()
        console.print("[green]✓[/green] Migrations completed")
    except Exception as e:
        console.print(f"[red]✗ Migrations failed:[/red] {e}")
        raise typer.Exit(1)


def _print_summary(result: dict):
    """Print pipeline run summary."""
    table = Table(title="Pipeline Summary", show_header=True)
    table.add_column("Step", style="cyan")
    table.add_column("Details", style="green")

    table.add_row("CSV", result["csv_path"])
    table.add_row("Report", result["report_path"])
    table.add_row("Loaded", f"{result['load_result']['inserted']} rows (skipped {result['load_result']['skipped']})")
    table.add_row("Validation Errors", str(result['load_result']['validation_errors']))

    for report_name, row_count in result["reports"].items():
        table.add_row(f"Report: {report_name}", f"{row_count} rows")

    for chart_name in result["charts"]:
        table.add_row(f"Chart: {chart_name}", "generated")

    console.print(table)


if __name__ == "__main__":
    app()