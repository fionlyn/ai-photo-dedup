"""CLI interface for ai-photo-dedup."""

from __future__ import annotations

import sys

import click
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn
from rich.table import Table

from ai_photo_dedup.core import PhotoDedup

console = Console()


@click.group()
@click.version_option()
def main():
    """📸 AI Photo Dedup — Find and remove duplicate photos with AI."""
    pass


@main.command()
@click.argument("directory", type=click.Path(exists=True))
@click.option("--engine", type=click.Choice(["hash", "clip", "hybrid"]), default="hash",
              help="Similarity engine.")
@click.option("--threshold", type=float, default=0.95, help="Similarity threshold (0.0-1.0).")
@click.option("--clean", "do_clean", is_flag=True, help="Move duplicates to trash.")
@click.option("--dry-run", is_flag=True, help="Preview only, don't move files.")
@click.option("--interactive", is_flag=True, help="Review groups interactively.")
@click.option("--output", type=click.Path(), help="Export report (JSON/CSV).")
@click.option("--recursive/--no-recursive", default=True, help="Scan subdirectories.")
@click.option("--min-size", default="0", help="Minimum file size (e.g., 100KB).")
@click.option("--exclude-dir", multiple=True, help="Directories to exclude.")
@click.option("--workers", type=int, default=None, help="Parallel workers.")
def scan(directory, engine, threshold, do_clean, dry_run, interactive, output,
         recursive, min_size, exclude_dir, workers):
    """Scan a directory for duplicate photos."""

    min_bytes = _parse_size(min_size)

    console.print(Panel.fit(
        f"[bold blue]📸 AI Photo Dedup[/bold blue]\n"
        f"Engine: [cyan]{engine}[/cyan] | Threshold: [cyan]{threshold}[/cyan]\n"
        f"Directory: [green]{directory}[/green]",
        border_style="blue",
    ))

    dedup = PhotoDedup(
        engine=engine,
        threshold=threshold,
        recursive=recursive,
        min_size=min_bytes,
        exclude_dirs=list(exclude_dir) if exclude_dir else None,
        workers=workers,
    )

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("Scanning...", total=None)
        result = dedup.scan(directory)
        progress.update(task, completed=True)

    # Summary
    _print_summary(result)

    if not result.groups:
        console.print("\n[green]✨ No duplicates found! Your photos are unique.[/green]")
        return

    # Show groups
    if interactive:
        _interactive_review(result.groups, dedup)
    else:
        _print_groups(result.groups)

    # Export
    if output:
        fmt = "csv" if output.endswith(".csv") else "json"
        dedup.export_report(result, output, fmt=fmt)
        console.print(f"\n[green]📄 Report exported to {output}[/green]")

    # Clean
    if do_clean or dry_run:
        removed = dedup.clean(result.groups, dry_run=dry_run)
        if dry_run:
            console.print(f"\n[yellow]🔍 Dry run: would remove {len(removed)} files[/yellow]")
        else:
            console.print(f"\n[green]🗑️  Moved {len(removed)} duplicates to trash[/green]")


@main.command()
@click.option("--port", type=int, default=7860, help="Web UI port.")
@click.option("--share", is_flag=True, help="Create public Gradio link.")
def web(port, share):
    """Launch the Web UI (Gradio)."""
    try:
        from ai_photo_dedup.webui import launch_webui
        launch_webui(port=port, share=share)
    except ImportError:
        console.print("[red]Web UI requires gradio. Install with: pip install ai-photo-dedup[web][/red]")
        sys.exit(1)


def _print_summary(result):
    """Print scan summary."""
    table = Table(title="📊 Scan Summary", show_header=False, border_style="dim")
    table.add_column("Metric", style="bold")
    table.add_column("Value", style="cyan")

    table.add_row("Photos scanned", str(result.total_scanned))
    table.add_row("Duplicate groups", str(len(result.groups)))
    table.add_row("Total duplicates", str(result.total_duplicates))
    table.add_row("Wasted space", result.human_wasted)
    table.add_row("Scan time", f"{result.scan_time_seconds:.1f}s")
    table.add_row("Engine", result.engine)

    console.print(table)


def _print_groups(groups, max_show=20):
    """Print duplicate groups."""
    console.print(f"\n[bold]📂 Duplicate Groups[/bold] (showing {min(len(groups), max_show)} of {len(groups)})\n")

    for i, group in enumerate(groups[:max_show]):
        best = group.best
        console.print(f"[bold green]Group {i+1}[/bold green] — {len(group.photos)} photos")
        console.print(f"  ✅ Keep: [green]{best.path}[/green] ({best.human_size}, {best.width}x{best.height})")
        for dup in group.duplicates:
            sim_pct = f"{dup.similarity*100:.0f}%"
            console.print(f"  ❌ Dup:  [red]{dup.path}[/red] ({dup.human_size}, sim={sim_pct})")
        console.print()


def _interactive_review(groups, dedup):
    """Interactive review of duplicate groups."""
    console.print("\n[bold]🔍 Interactive Review[/bold] (k=keep, d=delete, s=skip, q=quit)\n")

    to_remove = []
    for i, group in enumerate(groups):
        console.print(f"[bold]Group {i+1}/{len(groups)}[/bold]")
        for j, photo in enumerate(group.photos):
            marker = "✅" if photo is group.best else "  "
            console.print(f"  {marker} [{j+1}] {photo.path.name} — {photo.human_size}, {photo.width}x{photo.height}, score={photo.quality_score:.1f}")

        choice = console.input("[dim](Enter=auto, s=skip, q=quit)[/dim] > ").strip().lower()
        if choice == "q":
            break
        elif choice == "s":
            continue
        else:
            to_remove.extend(group.duplicates)
            console.print(f"  [yellow]→ Marked {len(group.duplicates)} for removal[/yellow]\n")

    if to_remove:
        confirm = console.input(f"\n[bold]Move {len(to_remove)} files to trash? (y/N)[/bold] > ").strip().lower()
        if confirm == "y":
            for photo in to_remove:
                dedup.clean([DuplicateGroup(photos=[group.best, photo])], dry_run=False)
            console.print(f"[green]Done! Moved {len(to_remove)} files to trash.[/green]")


def _parse_size(size_str: str) -> int:
    """Parse human-readable size to bytes."""
    size_str = size_str.strip().upper()
    if not size_str or size_str == "0":
        return 0
    multipliers = {"B": 1, "KB": 1024, "MB": 1024**2, "GB": 1024**3}
    for suffix, mult in multipliers.items():
        if size_str.endswith(suffix):
            return int(float(size_str[:-len(suffix)].strip()) * mult)
    return int(size_str)


if __name__ == "__main__":
    main()
