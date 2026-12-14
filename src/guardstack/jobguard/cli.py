import logging
from pathlib import Path

import httpx
import typer

from guardstack.db import get_conn, upsert_items, upsert_postings
from guardstack.jobguard.bank import load_bank as read_bank
from guardstack.jobguard.ingest import greenhouse, lever

app = typer.Typer(no_args_is_help=True)
ingest_app = typer.Typer(no_args_is_help=True)
app.add_typer(ingest_app, name="ingest")


@app.callback()
def main_callback() -> None:
    logging.basicConfig(
        level=logging.WARNING,
        format="%(levelname)s %(name)s: %(message)s",
    )


@ingest_app.command("greenhouse")
def ingest_greenhouse(board: str) -> None:
    try:
        raw = greenhouse.fetch_raw(board)
    except httpx.HTTPStatusError as exc:
        typer.echo(
            f"Could not fetch Greenhouse board '{board}': "
            f"HTTP {exc.response.status_code}",
            err=True,
        )
        raise typer.Exit(code=1) from exc
    postings = greenhouse.parse(raw, board)
    with get_conn() as conn:
        saved = upsert_postings(conn, postings)
    typer.echo(
        f"Saved {saved} of {len(raw['jobs'])} Greenhouse postings "
        f"for {board.lower()}."
    )


@ingest_app.command("lever")
def ingest_lever(board: str) -> None:
    try:
        raw = lever.fetch_raw(board)
    except httpx.HTTPStatusError as exc:
        typer.echo(
            f"Could not fetch Lever board '{board}': "
            f"HTTP {exc.response.status_code}",
            err=True,
        )
        raise typer.Exit(code=1) from exc
    postings = lever.parse(raw, board)
    with get_conn() as conn:
        saved = upsert_postings(conn, postings)
    typer.echo(
        f"Saved {saved} of {len(raw)} Lever postings for {board.lower()}."
    )


@app.command("load-bank")
def load_bank_command(
    path: Path = typer.Argument(Path("experience/bank.yaml")),
) -> None:
    try:
        items = read_bank(path)
    except (FileNotFoundError, ValueError) as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=1) from exc
    with get_conn() as conn:
        saved = upsert_items(conn, items)
    typer.echo(f"Loaded {saved} experience items.")


@app.command()
def stats() -> None:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT company, COUNT(*) "
                "FROM job_postings GROUP BY company ORDER BY company"
            )
            posting_counts = cur.fetchall()
            cur.execute("SELECT COUNT(*) FROM experience_items")
            item_counts = cur.fetchall()

    typer.echo("Postings per company:")
    for company, count in posting_counts:
        typer.echo(f"  {company}: {count}")
    item_count = item_counts[0][0] if item_counts else 0
    typer.echo(f"Experience items: {item_count}")