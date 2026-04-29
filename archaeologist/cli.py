"""Command-line interface for Code Archaeologist."""

import sys
import click

from archaeologist.config import Config
from archaeologist.doc_generator import DocGenerator


@click.group()
@click.version_option(version="1.0.0", prog_name="archaeologist")
def main():
    """Code Archaeologist — automated code archaeology & documentation generation.

    Analyze git history, trace code evolution, and generate rich documentation.
    """


@main.command()
@click.argument("repo_path", default=".", type=click.Path(exists=True))
@click.option("-o", "--output", "output_dir", default="./archaeology-report",
              help="Output directory for generated reports.", show_default=True)
@click.option("-b", "--branch", default="main",
              help="Git branch to analyze.", show_default=True)
@click.option("--since", default=None,
              help="Analyze commits after this date (e.g. '2024-01-01').")
@click.option("--until", default=None,
              help="Analyze commits before this date.")
@click.option("--max-commits", default=500, type=int,
              help="Maximum number of commits to analyze.", show_default=True)
@click.option("-f", "--format", "fmt", type=click.Choice(["markdown", "html"]),
              default="markdown", help="Output format.", show_default=True)
@click.option("--no-api-docs", is_flag=True, help="Skip API documentation generation.")
@click.option("--no-changelog", is_flag=True, help="Skip changelog generation.")
@click.option("--no-contributors", is_flag=True, help="Skip contributor report.")
@click.option("--no-architecture", is_flag=True, help="Skip architecture report.")
@click.option("--no-dead-code", is_flag=True, help="Skip dead code detection.")
@click.option("-v", "--verbose", is_flag=True, help="Verbose output.")
def analyze(repo_path, output_dir, branch, since, until, max_commits,
            fmt, no_api_docs, no_changelog, no_contributors,
            no_architecture, no_dead_code, verbose):
    """Run full code archaeology analysis on REPO_PATH (default: current dir).

    Generates a comprehensive set of documentation files in the output directory.
    """
    config = Config(
        repo_path=repo_path,
        output_dir=output_dir,
        branch=branch,
        since=since,
        until=until,
        max_commits=max_commits,
        format=fmt,
        verbose=verbose,
        generate_api_docs=not no_api_docs,
        generate_changelog=not no_changelog,
        generate_contributor_report=not no_contributors,
        generate_architecture=not no_architecture,
        enable_dead_code_detection=not no_dead_code,
    )

    generator = DocGenerator(config)
    try:
        output_path = generator.run()
        if output_path:
            click.echo(f"\nReport generated: {output_path}")
            if fmt == "markdown":
                click.echo(f"Open: {output_path}/index.md")
            else:
                click.echo(f"Open: {output_path}/index.html")
    except NotADirectoryError:
        click.echo(f"Error: {repo_path} is not a git repository.", err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        if verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


@main.command()
@click.argument("repo_path", default=".", type=click.Path(exists=True))
@click.option("--max-commits", default=100, type=int, help="Commits to scan.")
@click.option("-v", "--verbose", is_flag=True)
def summary(repo_path, max_commits, verbose):
    """Print a quick CLI summary of the repository."""
    from archaeologist.git_analyzer import GitAnalyzer

    try:
        git = GitAnalyzer(repo_path=repo_path, verbose=verbose)
    except NotADirectoryError:
        click.echo("Not a git repository.", err=True)
        sys.exit(1)

    commits = git.iter_commits(max_count=max_commits)
    if not commits:
        click.echo("No commits found.")
        return

    click.echo(f"\nRepository: {git.get_repo_name()}")
    click.echo(f"Branch:     {git.branch}")
    click.echo(f"Commits:    {len(commits)}")
    click.echo(f"Time span:  {git.get_time_span(commits)}")
    click.echo(f"Lines:      {git.get_total_lines():,}")
    click.echo(f"Branches:   {len(git.get_branches())}")
    click.echo(f"Tags:       {len(git.get_tags())}")

    contributors = git.get_contributors(commits)
    click.echo(f"\nTop contributors:")
    for c in contributors[:5]:
        click.echo(f"  {c['name']:20s}  {c['commits']} commits")

    hotspots = git.get_hotspots(commits, top_n=5)
    if hotspots:
        click.echo(f"\nMost changed files:")
        for h in hotspots:
            click.echo(f"  {h['file']:40s}  {h['changes']} changes")


@main.command()
@click.argument("repo_path", default=".", type=click.Path(exists=True))
@click.argument("file_path", type=click.Path(exists=True))
@click.option("--max-commits", default=50, type=int)
@click.option("-v", "--verbose", is_flag=True)
def history(repo_path, file_path, max_commits, verbose):
    """Show evolution of a specific FILE_PATH."""
    from archaeologist.git_analyzer import GitAnalyzer

    try:
        git = GitAnalyzer(repo_path=repo_path, verbose=verbose)
    except NotADirectoryError:
        click.echo("Not a git repository.", err=True)
        sys.exit(1)

    try:
        fh = git.get_file_history(file_path, max_count=max_commits)
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)

    click.echo(f"\nFile: {fh['file']}")
    click.echo(f"Revisions:  {fh['total_revisions']}")
    click.echo(f"Contributors: {fh['contributors']}")
    click.echo(f"First: {fh['first_commit']}  →  Last: {fh['last_commit']}\n")

    for rev in fh["revisions"]:
        click.echo(f"  {rev['hash'][:8]}  {rev['date']}  {rev['author']:20s}  {rev['message']}")


if __name__ == "__main__":
    main()
